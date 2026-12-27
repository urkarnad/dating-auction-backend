import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from auction.models import Bid, Lot
from auction.serializers import BidSerializer, CommentSerializer

User = get_user_model()


class BidTransactionTests(TransactionTestCase):
    def setUp(self):
        self.owner = User.objects.create_user(email="o@ukma.edu.ua", password="x")
        self.bidders = [
            User.objects.create_user(email=f"b{i}@ukma.edu.ua", password="x") for i in range(2)
        ]
        self.lot = Lot.objects.create(user=self.owner, last_bet=0)
        self.url = reverse("lot_detail", kwargs={"pk": self.lot.id})

        patcher = patch("auction.views.notification_service.notify_bid_overbid_sync")
        self.notify = patcher.start()
        self.addCleanup(patcher.stop)

    def bid(self, user, amount):
        try:
            client = APIClient()
            client.force_authenticate(user=user)
            return client.post(self.url, data={"amount": amount}, format="json").status_code
        finally:
            connection.close()

    @skipUnlessDBFeature("has_select_for_update")
    def test_simultaneous_equal_bids_only_one_wins(self):
        validate = BidSerializer.validate

        def slow_validate(serializer, attrs):
            result = validate(serializer, attrs)
            time.sleep(0.5)  # hold the gap between the check and the save open
            return result

        with patch.object(BidSerializer, "validate", slow_validate):
            with ThreadPoolExecutor(2) as pool:
                codes = list(pool.map(lambda u: self.bid(u, 10), self.bidders))

        self.assertEqual(sorted(codes), [201, 400])
        self.assertEqual(Bid.objects.filter(lot=self.lot).count(), 1)

    def test_bid_is_rolled_back_when_its_comment_is_rejected(self):
        with patch.object(CommentSerializer, "validate", side_effect=ValidationError("spam")):
            self.assertEqual(self.bid(self.bidders[0], 10), 400)

        self.lot.refresh_from_db()
        self.assertEqual(self.lot.last_bet, 0)
        self.assertFalse(Bid.objects.filter(lot=self.lot).exists())
        self.notify.assert_not_called()
