from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TransactionTestCase, override_settings
from rest_framework.test import APIClient

from auction.models import Bid, Lot

User = get_user_model()


@override_settings(EMAIL_HOST='smtp.test', FRONTEND_URL='https://site.test')
class BanNotificationTests(TransactionTestCase):
    def setUp(self):
        self.a, self.b, owner = [
            User.objects.create_user(email=f'{n}@ukma.edu.ua', password='x', email_notifications=n == 'a')
            for n in 'abo'
        ]
        self.lot = Lot.objects.create(user=owner, last_bet=50, display_first_name='Назва')
        Bid.objects.create(user=self.a, lot=self.lot, amount=10, is_overbid=True)
        Bid.objects.create(user=self.b, lot=self.lot, amount=50)

    def ban(self, user, banned=True):
        user.is_banned = banned
        user.save()

    def sent(self):
        return sorted((m.to[0], m.subject) for m in mail.outbox)

    def test_banned_user_and_new_leader_get_one_email_each(self):
        self.ban(self.b)
        expected = [
            ('a@ukma.edu.ua', 'Твоя ставка знову лідирує'),
            ('b@ukma.edu.ua', 'Ваш акаунт на аукціоні забанено'),
        ]
        self.assertEqual(self.sent(), expected)
        body = next(m.body for m in mail.outbox if m.to == ['a@ukma.edu.ua'])
        self.assertIn('10 грн на лот Назва', body)
        self.assertIn(f'https://site.test/lots/{self.lot.id}', body)

        # saving an already banned user again sends nothing more
        self.b.save()
        self.assertEqual(self.sent(), expected)

        # after an unban the other bidder hears they are outbid again
        self.ban(self.b, False)
        self.assertEqual(self.sent(), sorted(expected + [('a@ukma.edu.ua', 'Твою ставку перебили')]))
        self.b.save()
        self.assertEqual(len(mail.outbox), 3)

    def test_leader_who_was_never_outbid_is_not_notified(self):
        self.ban(self.a)
        self.assertEqual(self.sent(), [('a@ukma.edu.ua', 'Ваш акаунт на аукціоні забанено')])

    def test_mail_failure_does_not_stop_the_ban(self):
        with patch('backend.notifications.services.send_mail', side_effect=OSError):
            self.ban(self.b)
        self.b.refresh_from_db()
        self.assertTrue(self.b.is_banned)

    def test_site_knows_about_the_ban(self):
        client = APIClient()
        client.force_authenticate(self.b)
        self.assertFalse(client.get('/profile/').data['is_banned'])
        self.ban(self.b)
        self.assertTrue(client.get('/profile/').data['is_banned'])
        r = client.patch('/profile/', {'is_banned': False}, format='json')
        self.assertEqual((r.status_code, r.data['detail']), (403, 'Вас забанено, тому ця дія недоступна.'))
