from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from social_core.backends.azuread_tenant import AzureADTenantOAuth2
from social_django.models import UserSocialAuth

User = get_user_model()
PROVIDER = 'azuread-tenant-oauth2'


@override_settings(
    SOCIAL_AUTH_AZUREAD_TENANT_OAUTH2_KEY='k', SOCIAL_AUTH_AZUREAD_TENANT_OAUTH2_SECRET='s',
    SOCIAL_AUTH_AZUREAD_TENANT_OAUTH2_TENANT_ID='t',
)
class MicrosoftLoginTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(email='admin@ukma.edu.ua', password='x')
        self.client.force_login(self.admin)

    def microsoft_login(self, email):
        start = self.client.get(f'/auth/login/{PROVIDER}/')
        self.assertEqual(start.status_code, 302)
        state = parse_qs(urlsplit(start.url).query)['state'][0]
        claims = {'sub': f'sub-{email}', 'upn': email, 'email': email, 'name': 'A B', 'given_name': 'A', 'family_name': 'B'}
        with patch.object(AzureADTenantOAuth2, 'request_access_token', return_value={'access_token': 't'}), \
                patch.object(AzureADTenantOAuth2, 'user_data', return_value=claims):
            done = self.client.get(f'/auth/complete/{PROVIDER}/', {'code': 'c', 'state': state})
        self.assertEqual(done.status_code, 302)
        return int(self.client.session['_auth_user_id'])

    def test_linked_account_logs_in_while_admin_session_is_open(self):
        user = User.objects.create_user(email='me@ukma.edu.ua', password='x')
        UserSocialAuth.objects.create(user=user, provider=PROVIDER, uid='sub-me@ukma.edu.ua')
        self.assertEqual(self.microsoft_login('me@ukma.edu.ua'), user.pk)

    def test_new_account_is_not_attached_to_the_admin(self):
        pk = self.microsoft_login('new@ukma.edu.ua')
        self.assertNotEqual(pk, self.admin.pk)
        self.assertFalse(UserSocialAuth.objects.filter(user=self.admin).exists())
