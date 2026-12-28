from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TransactionTestCase, override_settings
from rest_framework.test import APIClient

from auction.models import AuctionState, Bid, Lot
from auction.results import end_auction, resume_auction

User = get_user_model()
JAR = 'https://send.monobank.ua/jar/abc123'


class NowThread:
    """Runs the background job in place."""
    def __init__(self, target):
        self.start = target


@override_settings(EMAIL_HOST='smtp.test', FRONTEND_URL='https://site.test')
@patch('auction.results.connection.close', lambda: None)
@patch('auction.results.threading', SimpleNamespace(Thread=NowThread))
class AuctionResultTests(TransactionTestCase):
    def setUp(self):
        self.a, self.b, self.owner = [
            User.objects.create_user(email=f'{n}@ukma.edu.ua', password='x', first_name=n) for n in 'abo'
        ]
        self.admin = User.objects.create_superuser(email='admin@ukma.edu.ua', password='x')
        self.lot = Lot.objects.create(user=self.owner, last_bet=50, display_first_name='Назва')
        self.low = Bid.objects.create(user=self.a, lot=self.lot, amount=10, is_overbid=True)
        self.top = Bid.objects.create(user=self.b, lot=self.lot, amount=50)

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def lot_for(self, user):
        return self.api(user).get(f'/lots/{self.lot.id}/').data

    def bid(self, amount):
        return self.api(self.a).post(f'/lots/{self.lot.id}/', {'amount': amount}, format='json')

    def test_ending_stops_bids_but_not_comments(self):
        self.assertFalse(self.lot_for(self.a)['auction_ended'])
        self.assertTrue(end_auction())
        r = self.bid(100)
        self.assertEqual((r.status_code, r.data['detail']), (400, 'аукціон завершено, ставки більше не приймаються.'))
        r = self.api(self.a).post(f'/lots/{self.lot.id}/', {'text': 'вітаю'}, format='json')
        self.assertEqual(r.status_code, 201)
        resume_auction()
        self.assertEqual(self.bid(100).status_code, 201)

    def test_winner_is_told_once_even_without_subscription(self):
        end_auction()
        self.assertFalse(end_auction())
        resume_auction()
        end_auction()
        self.assertEqual([m.to for m in mail.outbox], [['b@ukma.edu.ua']])
        self.assertIn('50 грн', mail.outbox[0].body)
        self.assertIn(f'LOT-{self.lot.id}', mail.outbox[0].body)
        self.top.refresh_from_db()
        self.assertIsNotNone(self.top.winner_notified_at)

    def test_only_the_winner_sees_payment_details(self):
        AuctionState.load()
        AuctionState.objects.update(jar_url=JAR)
        self.assertIsNone(self.lot_for(self.b)['payment'])
        end_auction()
        self.assertEqual(self.lot_for(self.b)['payment'], {
            'amount': 50, 'code': f'LOT-{self.lot.id}', 'url': JAR, 'is_paid': False,
        })
        for user in (self.a, self.admin):
            self.assertEqual((self.lot_for(user)['winner_name'], self.lot_for(user)['payment']), ('b', None))
        self.assertEqual(self.api(self.owner).get('/mylot/').data['winner_name'], 'b')

    def test_banning_the_winner_passes_the_lot_on(self):
        end_auction()
        mail.outbox.clear()
        self.b.is_banned = True
        self.b.save()
        self.assertEqual(self.lot_for(self.a)['payment']['amount'], 10)
        self.assertIn(('a@ukma.edu.ua', 'Ви виграли лот на аукціоні'), [(m.to[0], m.subject) for m in mail.outbox])

    def test_unbanning_the_winner_gives_the_lot_back(self):
        end_auction()
        for banned in (True, False):
            mail.outbox.clear()
            self.b.is_banned = banned
            self.b.save()
        self.assertEqual(self.lot_for(self.b)['payment']['amount'], 50)
        self.assertIsNone(self.lot_for(self.a)['payment'])
        self.assertEqual(sorted((m.to[0], m.subject) for m in mail.outbox), [
            ('a@ukma.edu.ua', 'Лот перейшов до іншого учасника'), ('b@ukma.edu.ua', 'Ви виграли лот на аукціоні'),
        ])

    def test_admin_buttons_and_payment_marks(self):
        self.client.force_login(self.admin)
        page = '/admin/auction/auctionstate/1/change/'
        winners = '/admin/auction/winningbid/'
        self.assertRedirects(self.client.get('/admin/auction/auctionstate/'), page)
        self.assertContains(self.client.get(page), 'Завершити аукціон')
        self.assertNotContains(self.client.get(winners), 'b@ukma.edu.ua')

        self.assertContains(self.client.post(page, {'jar_url': 'https://evil.com/jar/x', 'offline_from': 1000, '_end': '1'}), 'send.monobank.ua')
        self.assertIsNone(AuctionState.load().ended_at)

        self.client.post(page, {'jar_url': JAR, 'offline_from': 1000, '_end': '1'})
        self.assertIsNotNone(AuctionState.load().ended_at)
        self.assertContains(self.client.get(winners), 'b@ukma.edu.ua')
        self.assertNotContains(self.client.get(winners), 'a@ukma.edu.ua</td>')

        def act(action):
            self.client.post(winners, {'action': action, '_selected_action': [self.top.pk]})
            return self.lot_for(self.b)['payment']['is_paid'], self.api(self.b).get('/mybids/').data[0]['is_paid']

        self.assertEqual(act('mark_paid'), (True, True))
        self.assertContains(self.client.get(winners), 'Оплачено 50 з 50 грн')
        self.assertContains(self.client.get(winners + '?paid=no'), '0 winning')
        self.assertEqual(act('mark_unpaid'), (False, False))

        self.client.post(page, {'jar_url': JAR, '_resume': '1'})
        self.assertIsNone(AuctionState.load().ended_at)
