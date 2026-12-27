from unittest.mock import AsyncMock, patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TransactionTestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from auction.models import Bid, Lot
from backend.notifications.services import DiscordChannel, NotificationService

User = get_user_model()


@override_settings(EMAIL_HOST='smtp.test', FRONTEND_URL='https://site.test')
class EmailNotificationTests(TransactionTestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='u@ukma.edu.ua', password='x', first_name='A', last_name='B')
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.url = reverse('email_notifications')

    def subscribed(self):
        self.user.refresh_from_db()
        return self.user.email_notifications

    def test_off_by_default_then_subscribe_and_unsubscribe(self):
        self.assertFalse(self.subscribed())
        self.assertEqual(self.client.post(self.url).status_code, 200)
        self.assertTrue(self.subscribed())
        self.assertEqual(mail.outbox[0].to, ['u@ukma.edu.ua'])
        self.client.post(self.url)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertFalse(self.subscribed())

    def test_failed_confirmation_does_not_subscribe(self):
        with patch('backend.user.email_notifications.send_mail', side_effect=OSError):
            self.assertEqual(self.client.post(self.url).status_code, 503)
        self.assertFalse(self.subscribed())

    @override_settings(EMAIL_HOST='')
    def test_not_configured(self):
        self.assertEqual(self.client.post(self.url).status_code, 503)
        self.assertFalse(self.subscribed())

    def outbid(self):
        lot = Lot.objects.create(user=User.objects.create_user(email='o@ukma.edu.ua', password='x'))
        old = Bid.objects.create(user=self.user, lot=lot, amount=10)
        new = Bid.objects.create(user=lot.user, lot=lot, amount=20)
        return lot, NotificationService().notify_bid_overbid_sync(old, new, lot)

    def test_outbid_email_links_to_lot(self):
        User.objects.filter(pk=self.user.pk).update(email_notifications=True)
        self.user.refresh_from_db()
        lot, sent = self.outbid()
        self.assertTrue(sent)
        self.assertEqual(mail.outbox[0].to, ['u@ukma.edu.ua'])
        self.assertIn(f'https://site.test/lots/{lot.id}', mail.outbox[0].body)

    def test_no_email_without_subscription(self):
        self.assertFalse(self.outbid()[1])
        self.assertEqual(mail.outbox, [])

    def test_both_channels_and_one_failing_does_not_stop_the_other(self):
        User.objects.filter(pk=self.user.pk).update(email_notifications=True, discord_id='1' * 18)
        self.user.refresh_from_db()
        with patch.object(DiscordChannel, 'send', AsyncMock(return_value=False)) as discord:
            self.assertTrue(self.outbid()[1])
        discord.assert_awaited_once()
        self.assertEqual(len(mail.outbox), 1)
