from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

User = get_user_model()


class UserAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser(email='a@ukma.edu.ua', password='x'))
        # two of them: saving must not turn both usernames into the same ''
        self.users = [User.objects.create_user(email=f'u{i}@ukma.edu.ua', password='x') for i in range(2)]

    def save(self, user, **changes):
        url = f'/admin/user/customuser/{user.pk}/change/'
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        joined = user.date_joined.astimezone()
        data = {
            'email': user.email, 'first_name': '', 'last_name': '', 'is_active': 'on',
            'date_joined_0': joined.strftime('%Y-%m-%d'), 'date_joined_1': joined.strftime('%H:%M:%S'),
            **changes,
        }
        r = self.client.post(url, data)
        self.assertEqual(r.status_code, 302, r.context and r.context['errors'])
        user.refresh_from_db()

    def test_ban_and_unban_users_without_username(self):
        for user in self.users:
            self.save(user, is_banned='on')
            self.assertTrue(user.is_banned)
            self.assertIsNone(user.username)
            self.assertTrue(user.check_password('x'))

        api = APIClient()
        api.force_authenticate(self.users[0])
        self.assertEqual(api.post('/mylot/', {}, format='json').status_code, 403)

        self.save(self.users[0])
        self.assertFalse(self.users[0].is_banned)

    def test_site_shows_staff_status_but_cannot_change_it(self):
        api = APIClient()
        api.force_authenticate(self.users[0])
        r = api.patch('/profile/', {'is_staff': True}, format='json')
        self.assertEqual((r.status_code, r.data['is_staff']), (200, False))
        self.users[0].refresh_from_db()
        self.assertFalse(self.users[0].is_staff)

        api.force_authenticate(User.objects.get(email='a@ukma.edu.ua'))
        self.assertTrue(api.get('/profile/').data['is_staff'])

    def test_list_and_add_pages(self):
        self.assertContains(self.client.get('/admin/user/customuser/'), 'u0@ukma.edu.ua')
        self.assertEqual(self.client.get('/admin/user/customuser/add/').status_code, 200)
        r = self.client.post('/admin/user/customuser/add/', {
            'email': 'new@ukma.edu.ua', 'usable_password': 'true',
            'password1': 'Str0ng-pass-1', 'password2': 'Str0ng-pass-1',
        })
        self.assertEqual(r.status_code, 302)
        self.assertTrue(User.objects.get(email='new@ukma.edu.ua').check_password('Str0ng-pass-1'))
