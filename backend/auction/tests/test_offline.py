from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TransactionTestCase, override_settings
from rest_framework.test import APIClient

from auction.models import AuctionState, Bid, Invitation, Lot
from auction.payments import _winning_bid_for
from auction.results import end_auction
from auction.tests.test_results import NowThread

User = get_user_model()
INVITE, WIN = 'Запрошення на офлайн-аукціон', 'Ви виграли лот на аукціоні'


@override_settings(EMAIL_HOST='smtp.test', FRONTEND_URL='https://site.test')
@patch('auction.results.connection.close', lambda: None)
@patch('auction.results.threading', SimpleNamespace(Thread=NowThread))
class OfflineTests(TransactionTestCase):
    def setUp(self):
        # top and high (at exactly 1000) reach the limit on the dear lot; low stays under it and wins the cheap one
        self.top, self.high, self.low, self.dear_owner, self.cheap_owner = [
            User.objects.create_user(email=f'{n}@ukma.edu.ua', password='x', first_name=n)
            for n in ('top', 'high', 'low', 'dear', 'cheap')
        ]
        self.dear = Lot.objects.create(user=self.dear_owner, last_bet=1500)
        self.cheap = Lot.objects.create(user=self.cheap_owner, last_bet=999)
        for user, lot, amount, overbid in (
            (self.low, self.dear, 999, True), (self.high, self.dear, 1000, True),
            (self.top, self.dear, 1500, False), (self.low, self.cheap, 999, False),
        ):
            Bid.objects.create(user=user, lot=lot, amount=amount, is_overbid=overbid)
        AuctionState.load()
        AuctionState.objects.update(invitation_text='Клуб, 19:00', afterparty_text='Приходьте на афтепаті')

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def notice(self, user):
        return self.api(user).get('/offline/').data

    def sent(self):
        return sorted((m.to[0].split('@')[0], m.subject) for m in mail.outbox)

    def ban(self, user, banned=True):
        user.is_banned = banned
        user.save()

    def test_right_people_get_the_right_email(self):
        end_auction()
        self.assertEqual(self.sent(), [('dear', INVITE), ('high', INVITE), ('low', WIN), ('top', INVITE)])
        body = {m.to[0].split('@')[0]: m.body for m in mail.outbox}
        self.assertIn('Клуб, 19:00', body['high'])
        self.assertIn(f'лот #{self.dear.id}, ваша ставка 1000 грн', body['high'])
        self.assertIn(f'ваш лот #{self.dear.id}, найвища ставка 1500 грн', body['dear'])
        self.assertNotIn('LOT-', body['top'])
        self.assertIn('Приходьте на афтепаті', body['low'])
        self.assertIn(f'LOT-{self.cheap.id}', body['low'])

    def test_site_shows_invitation_or_afterparty(self):
        self.assertEqual(self.notice(self.top), {'kind': None})
        end_auction()
        self.assertEqual(self.notice(self.top), {'kind': 'invitation', 'text': 'Клуб, 19:00', 'lots': [
            {'id': self.dear.id, 'amount': 1500, 'is_mine': False},
        ]})
        self.assertTrue(self.notice(self.dear_owner)['lots'][0]['is_mine'])
        for user in (self.low, self.cheap_owner):
            self.assertEqual((self.notice(user)['kind'], self.notice(user)['text']), ('afterparty', 'Приходьте на афтепаті'))
        self.assertEqual(APIClient().get('/offline/').status_code, 401)

    def test_offline_lot_cannot_be_paid_online(self):
        end_auction()
        data = self.api(self.top).get(f'/lots/{self.dear.id}/').data
        self.assertEqual((data['offline'], data['winner_name'], data['payment']), (True, None, None))
        self.assertTrue(self.api(self.top).get('/mybids/').data[0]['is_offline'])
        self.assertIsNone(_winning_bid_for(f'LOT-{self.dear.id}'))
        self.assertFalse(self.api(self.low).get(f'/lots/{self.cheap.id}/').data['offline'])
        self.assertEqual(_winning_bid_for(f'LOT-{self.cheap.id}').user, self.low)

    def test_without_a_text_invitations_wait_for_the_button(self):
        AuctionState.objects.update(invitation_text='')
        admin = User.objects.create_superuser(email='admin@ukma.edu.ua', password='x')
        self.client.force_login(admin)
        page = '/admin/auction/auctionstate/1/change/'
        form = {'jar_url': '', 'offline_from': 1000, 'invitation_text': '', 'afterparty_text': ''}

        r = self.client.post(page, {**form, '_end': '1'}, follow=True)
        self.assertContains(r, 'Текст запрошення порожній')
        self.assertEqual(self.sent(), [('low', WIN)])
        self.assertEqual(self.notice(self.top)['kind'], 'invitation')
        self.assertContains(self.client.get('/admin/auction/invitation/'), 'high@ukma.edu.ua')

        del form['offline_from']  # fixed once the auction is over
        for _ in range(2):
            self.client.post(page, {**form, 'invitation_text': 'Нове місце', '_invite': '1'})
        self.assertEqual(self.sent(), [('dear', INVITE), ('high', INVITE), ('low', WIN), ('top', INVITE)])
        self.assertEqual(AuctionState.load().offline_from, 1000)

        one = Invitation.objects.get(user=self.high)
        self.client.post('/admin/auction/invitation/', {'action': 'send_again', '_selected_action': [one.pk]})
        self.assertEqual(self.sent().count(('high', INVITE)), 2)
        self.assertEqual(len(mail.outbox), 5)

    def test_failed_email_is_tried_again(self):
        with patch('backend.notifications.services.send_mail', side_effect=OSError):
            end_auction()
        self.assertFalse(Invitation.objects.filter(sent_at__isnull=False).exists())

    def test_ban_can_bring_a_lot_back_online_and_unban_offline(self):
        end_auction()
        mail.outbox.clear()
        self.ban(self.high)
        self.assertEqual(self.notice(self.high), {'kind': None})
        self.ban(self.top)
        # nobody reaches the limit any more, so the 999 bid wins online
        self.assertFalse(self.api(self.low).get(f'/lots/{self.dear.id}/').data['offline'])
        self.assertIn(('low', WIN), self.sent())
        self.assertEqual(self.notice(self.dear_owner)['kind'], 'afterparty')

        mail.outbox.clear()
        self.ban(self.top, False)
        self.assertEqual(self.notice(self.dear_owner)['kind'], 'invitation')
        self.assertEqual(self.sent(), [('low', 'Лот перейшов до іншого учасника')])

    def test_replaced_offline_leader_is_not_told_the_lot_is_lost(self):
        end_auction()
        self.ban(self.top)
        mail.outbox.clear()
        self.ban(self.top, False)
        self.assertEqual(self.sent(), [])
