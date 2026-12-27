from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

User = get_user_model()
DISCORD_ID = '123456789012345678'


def reply(ok=True, **data):
    return MagicMock(ok=ok, status_code=200 if ok else 400, json=lambda: data)


@override_settings(
    DISCORD_CLIENT_ID='cid', DISCORD_CLIENT_SECRET='secret', DISCORD_GUILD_ID='42',
    DISCORD_BOT_TOKEN='bot', DISCORD_BOT_URL='http://bot', FRONTEND_URL='https://site.test',
)
class DiscordConnectTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='u@ukma.edu.ua', password='x')
        self.other = User.objects.create_user(email='v@ukma.edu.ua', password='x')
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.url = reverse('discord_connect')

        patcher = patch('backend.user.discord.requests', wraps=None)
        self.http = patcher.start()
        self.addCleanup(patcher.stop)
        import requests
        self.http.RequestException = requests.RequestException
        self.http.post.side_effect = lambda url, **kw: (
            reply(access_token='tok') if 'oauth2/token' in url else reply(status='ok')
        )
        self.http.get.return_value = reply(id=DISCORD_ID)
        self.http.put.return_value = reply()

    def query(self):
        return parse_qs(urlsplit(self.client.get(self.url).data['url']).query)

    def test_authorize_url_uses_site_address(self):
        q = self.query()
        self.assertEqual(q['redirect_uri'], ['https://site.test/discord/callback'])
        self.assertEqual(q['scope'], ['identify guilds.join'])

    def test_connect_saves_id_joins_server_and_sends_message(self):
        r = self.client.post(self.url, {'code': 'c', 'state': self.query()['state'][0]}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data['message_sent'])
        self.user.refresh_from_db()
        self.assertEqual(self.user.discord_id, DISCORD_ID)
        self.assertIn(f'/guilds/42/members/{DISCORD_ID}', self.http.put.call_args.args[0])

    def test_state_of_another_user_is_rejected(self):
        state = self.query()['state'][0]
        self.client.force_authenticate(self.other)
        for bad in (state, 'garbage', ''):
            r = self.client.post(self.url, {'code': 'c', 'state': bad}, format='json')
            self.assertEqual(r.status_code, 400)
        self.http.post.assert_not_called()

    def test_rejected_code_leaves_profile_unchanged(self):
        state = self.query()['state'][0]
        self.http.post.side_effect = lambda url, **kw: reply(ok=False)
        r = self.client.post(self.url, {'code': 'bad', 'state': state}, format='json')
        self.assertEqual(r.status_code, 400)
        self.user.refresh_from_db()
        self.assertIsNone(self.user.discord_id)

    def test_disconnect(self):
        User.objects.filter(pk=self.user.pk).update(discord_id=DISCORD_ID)
        self.user.refresh_from_db()
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.user.refresh_from_db()
        self.assertIsNone(self.user.discord_id)

    @override_settings(DISCORD_CLIENT_ID=None)
    def test_not_configured(self):
        self.assertEqual(self.client.get(self.url).status_code, 503)

    def test_discord_id_cannot_be_typed_in_profile(self):
        self.client.patch('/profile/', {'discord_id': '999'}, format='json')
        self.user.refresh_from_db()
        self.assertIsNone(self.user.discord_id)

    def test_register_ignores_privileged_fields(self):
        r = APIClient().post(reverse('register'), {
            'email': 'n@ukma.edu.ua', 'first_name': 'A', 'last_name': 'B',
            'password': 'p', 'confirm_password': 'p',
            'is_staff': True, 'is_superuser': True, 'discord_id': '999',
        }, format='json')
        self.assertEqual(r.status_code, 201)
        u = User.objects.get(email='n@ukma.edu.ua')
        self.assertFalse(u.is_staff or u.is_superuser)
        self.assertIsNone(u.discord_id)
