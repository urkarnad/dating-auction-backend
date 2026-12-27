from asgiref.sync import async_to_sync
from django.contrib.auth import get_user_model
from django.test import TestCase

from auction.models import Bid, Comment, Faculty, Lot, Major
from auction.serializers import LotSerializer
from backend.notifications.services import NotificationService
from backend.user.models import Year

User = get_user_model()


class BidderInfoTests(TestCase):
    def setUp(self):
        faculty = Faculty.objects.create(name="ФІ")
        owner = User.objects.create_user(email="o@ukma.edu.ua", password="x", first_name="Профіль", last_name="Власника")
        self.bidder = User.objects.create_user(
            email="b@ukma.edu.ua", password="x", first_name="Іван", last_name="Петров",
            faculty=faculty, major=Major.objects.create(name="ІПЗ", faculty=faculty),
            year=Year.objects.create(year="2"),
        )
        self.lot = Lot.objects.create(user=owner, display_first_name="Назва", display_last_name="Лота")
        self.old = Bid.objects.create(user=owner, lot=self.lot, amount=10)
        self.new = Bid.objects.create(user=self.bidder, lot=self.lot, amount=20)
        Comment.objects.create(user=self.bidder, lot=self.lot, bid=self.new)

    def message(self):
        return async_to_sync(NotificationService()._format_overbid_message)(self.old, self.new, self.lot)

    def info(self):
        return LotSerializer(self.lot).data["comments"][0]["user_info"]

    def test_message_uses_lot_name(self):
        self.assertIn("на лот Назва Лота", self.message())
        self.assertNotIn("Профіль", self.message())

    def test_info_shown_only_for_people_without_a_lot(self):
        self.assertEqual(self.info(), "ФІ > ІПЗ > курс: 2")
        self.assertIn("Іван Петров (ФІ > ІПЗ > курс: 2)", self.message())

        self.assertIsNone(LotSerializer(self.lot).data["comments"][0]["user_lot"])

        own_lot = Lot.objects.create(user=self.bidder)
        self.assertIsNone(self.info())
        self.assertEqual(LotSerializer(self.lot).data["comments"][0]["user_lot"], own_lot.id)
        self.assertNotIn("ФІ", self.message())

    def test_empty_profile(self):
        User.objects.filter(pk=self.bidder.pk).update(faculty=None, major=None, year=None)
        self.new.refresh_from_db()
        self.assertIsNone(self.info())
        self.assertTrue(self.message().endswith("Іван Петров"))
