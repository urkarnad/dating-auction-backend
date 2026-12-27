from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from auction.models import Complaints, Lot, Themes

User = get_user_model()


class ComplaintTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='u@ukma.edu.ua', password='x')
        self.other = User.objects.create_user(email='v@ukma.edu.ua', password='x')
        self.lot = Lot.objects.create(user=self.other, display_first_name='Назва', display_last_name='Лота')
        self.theme = Themes.objects.get(name='Спам')
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def complain(self, **data):
        return self.client.post(f'/complaints/{self.theme.id}/', {'text': 'x', **data}, format='json')

    def test_complaint_records_lot_and_author(self):
        r = self.complain(lot=self.lot.id, user=self.other.id)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['theme'], {'id': self.theme.id, 'name': 'Спам'})
        self.assertEqual(r.data['lot_name'], 'Назва Лота')
        self.assertIsNotNone(r.data['created_at'])
        c = Complaints.objects.get()
        self.assertEqual((c.lot, c.user), (self.lot, self.user))

    def test_lot_is_optional_but_must_exist(self):
        self.assertEqual(self.complain().status_code, 201)
        self.assertEqual(self.complain(lot=999999).status_code, 400)

    def test_list_shows_only_own_complaints(self):
        self.complain(lot=self.lot.id)
        self.assertEqual(len(self.client.get('/complaints/').data), 1)
        self.client.force_authenticate(self.other)
        self.assertEqual(len(self.client.get('/complaints/').data), 0)

    def test_complaint_survives_lot_removal(self):
        self.complain(lot=self.lot.id)
        self.lot.delete()
        self.assertIsNone(self.client.get('/complaints/').data[0]['lot'])

    def test_admin_pages_open(self):
        self.complain(lot=self.lot.id)
        admin = User.objects.create_superuser(email='a@ukma.edu.ua', password='x')
        self.client.force_authenticate(None)
        self.client.force_login(admin)
        page = self.client.get('/admin/auction/complaints/')
        self.assertContains(page, f'/lots/{self.lot.id}')
        pk = Complaints.objects.get().pk
        self.assertEqual(self.client.get(f'/admin/auction/complaints/{pk}/change/').status_code, 200)
