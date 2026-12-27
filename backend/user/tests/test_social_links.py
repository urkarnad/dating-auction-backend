from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from auction.models import Themes

User = get_user_model()

GOOD = {
    'soundcloud': ['https://soundcloud.com/a/b', 'https://on.soundcloud.com/xyz', ''],
    'instagram': ['https://www.instagram.com/a', ''],
    'facebook': ['https://facebook.com/a', ''],
}
BAD = [
    'https://evil.com/', 'http://{0}.com/a', 'https://{0}.com.evil.com/', 'https://{0}.com@evil.com/',
    'https://evil.com/?https://{0}.com/', 'https://evil{0}.com/', 'javascript:alert(1)', 'https://{0}.com:8443/a',
]


class SocialLinkTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(User.objects.create_user(email='u@ukma.edu.ua', password='x'))
        self.client.post('/mylot/', {}, format='json')

    def test_only_links_to_the_right_service(self):
        for name, links in GOOD.items():
            cases = [(u, 200) for u in links] + [(u.format(name), 400) for u in BAD]
            for path, field in (('/profile/', name), ('/mylot/', f'{name}_url')):
                for link, expected in cases:
                    with self.subTest(path=path, field=field, link=link):
                        r = self.client.patch(path, {field: link}, format='json')
                        self.assertEqual(r.status_code, expected)

    def test_regular_user_can_pick_a_theme_and_complain(self):
        themes = self.client.get('/complaint-themes/').data
        self.assertIn('Спам', [t['name'] for t in themes])
        r = self.client.post(f"/complaints/{themes[0]['id']}/", {'text': 'x'}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Themes.objects.count(), 7)
