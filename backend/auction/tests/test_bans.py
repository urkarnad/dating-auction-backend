from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from auction.models import Bid, Lot

User = get_user_model()


class BanCancelsBidsTests(TestCase):
    def setUp(self):
        self.a, self.b, self.c, owner = [
            User.objects.create_user(email=f'{n}@ukma.edu.ua', password='x') for n in 'abco'
        ]
        self.lot = Lot.objects.create(user=owner)
        patcher = patch('auction.views.notification_service.notify_bid_overbid_sync')
        self.notify = patcher.start()
        self.addCleanup(patcher.stop)

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def bid(self, user, amount):
        return self.api(user).post(f'/lots/{self.lot.id}/', {'amount': amount}, format='json').status_code

    def ban(self, user, banned=True):
        user.is_banned = banned
        user.save()

    def assertLeader(self, user, amount):
        self.lot.refresh_from_db()
        self.assertEqual(self.lot.last_bet, amount)
        leading = Bid.objects.filter(lot=self.lot, is_overbid=False)
        self.assertEqual([(b.user, b.amount) for b in leading], [(user, amount)] if user else [])

    def test_leading_bid_falls_back_to_previous_bidder(self):
        self.bid(self.a, 10), self.bid(self.b, 50), self.bid(self.c, 100)
        self.ban(self.c)
        self.assertLeader(self.b, 50)

        # the next bid is measured from, and outbids, the restored leader
        self.assertEqual(self.bid(self.a, 59), 400)
        self.assertEqual(self.bid(self.a, 60), 201)
        self.assertEqual(self.notify.call_args.kwargs['previous_bid'].user, self.b)
        self.assertLeader(self.a, 60)

    def test_skips_every_bid_of_the_banned_user(self):
        self.bid(self.a, 10), self.bid(self.c, 50), self.bid(self.c, 100)
        self.ban(self.c)
        self.assertLeader(self.a, 10)

    def test_banning_a_lower_bidder_keeps_the_leader(self):
        self.bid(self.a, 10), self.bid(self.b, 50)
        self.ban(self.a)
        self.assertLeader(self.b, 50)
        self.ban(self.b)
        self.assertLeader(None, 0)

    def test_unban_does_not_restore_bids(self):
        self.bid(self.a, 10), self.bid(self.b, 50)
        self.ban(self.b)
        self.ban(self.b, False)
        self.assertLeader(self.a, 10)
        mine = self.api(self.b).get('/mybids/').data[0]
        self.assertTrue(mine['is_cancelled'])
        self.assertEqual(self.bid(self.b, 20), 201)
        self.assertLeader(self.b, 20)

    def test_lot_page_marks_cancelled_bid(self):
        self.bid(self.a, 10), self.bid(self.b, 50)
        self.ban(self.b)
        comments = self.api(self.a).get(f'/lots/{self.lot.id}/').data['comments']
        self.assertEqual([(c['bid'], c['bid_cancelled']) for c in comments], [(10, False), (50, True)])
