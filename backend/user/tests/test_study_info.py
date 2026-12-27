from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from auction.models import Faculty, Lot, Role
from backend.user.models import Gender, Year

User = get_user_model()


class StudyInfoTests(TestCase):
    def setUp(self):
        self.faculty = Faculty.objects.first()
        self.student = Role.objects.get(name='Студент/ка')
        self.others = Role.objects.exclude(pk=self.student.pk)
        self.user = User.objects.create_user(
            email='u@ukma.edu.ua', password='x', role=self.student, gender=Gender.objects.first(),
            faculty=self.faculty, major=self.faculty.major_set.first(), year=Year.objects.first(),
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def form(self, role, **extra):
        # the site sends an empty string for an empty select
        return {'first_name': 'A', 'last_name': 'B', 'role': role.id, 'gender': self.user.gender_id,
                'faculty': '', 'major': '', 'year': '', **extra}

    def assertCleared(self):
        self.user.refresh_from_db()
        self.assertEqual((self.user.faculty, self.user.major, self.user.year), (None, None, None))

    def test_only_students_need_study_info(self):
        self.assertTrue(self.student.needs_study_info)
        self.assertEqual(self.others.count(), 3)
        self.assertFalse(self.others.filter(needs_study_info=True).exists())

    def test_others_can_clear_it_in_profile_and_lot(self):
        for role in self.others:
            with self.subTest(role=role.name):
                self.assertEqual(self.client.patch('/profile/', self.form(role), format='json').status_code, 200)
                self.assertCleared()

        User.objects.filter(pk=self.user.pk).update(faculty=self.faculty, year=Year.objects.first())
        self.user.refresh_from_db()
        self.assertEqual(self.client.post('/mylot/', self.form(role), format='json').status_code, 201)
        self.assertCleared()
        self.assertEqual(self.client.patch('/mylot/', self.form(role), format='json').status_code, 200)

        lot = Lot.objects.get(user=self.user)
        for path in ('/', '/mylot/', f'/lots/{lot.id}/'):
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_students_still_must_fill_it(self):
        r = self.client.patch('/profile/', self.form(self.student), format='json')
        self.assertEqual((r.status_code, list(r.data)), (400, ['faculty']))
        r = self.client.post('/mylot/', self.form(self.student), format='json')
        self.assertEqual((r.status_code, sorted(r.data)), (400, ['faculty', 'year']))

    def test_clearing_faculty_drops_major(self):
        r = self.client.patch('/profile/', {'role': self.others[0].id, 'faculty': None}, format='json')
        self.assertEqual(r.status_code, 200)
        self.user.refresh_from_db()
        self.assertIsNone(self.user.major)

    def test_becoming_a_student_requires_faculty(self):
        User.objects.filter(pk=self.user.pk).update(role=self.others[0], faculty=None, major=None)
        self.user.refresh_from_db()
        r = self.client.patch('/profile/', {'role': self.student.id}, format='json')
        self.assertEqual(r.status_code, 400)
