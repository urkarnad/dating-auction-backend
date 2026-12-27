import json
import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase

SCRIPT = '''
import json, django
django.setup()
from django.conf import settings as s
from django.test import Client
s.SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"  # no database here
r = Client().get("/auth/login/azuread-tenant-oauth2/", headers={"host": s.API_URL.split("//")[1]})
print("OUT" + json.dumps({
    "hosts": sorted(s.ALLOWED_HOSTS), "cors": s.CORS_ALLOWED_ORIGINS, "csrf": s.CSRF_TRUSTED_ORIGINS,
    "secure": s.SESSION_COOKIE_SECURE, "status": r.status_code, "location": r.headers.get("Location", ""),
}))
'''


class DeploySettingsTests(SimpleTestCase):
    def load(self, **env):
        # settings are read once per process, so a fresh one is needed for other values
        out = subprocess.run(
            [sys.executable, '-c', SCRIPT], cwd=settings.BASE_DIR, capture_output=True, text=True,
            env={**os.environ, 'DJANGO_SETTINGS_MODULE': 'DatingAuction.settings',
                 'AZURE_CLIENT_ID': 'x', 'AZURE_TENANT_ID': 't', **env},
        )
        line = next((l for l in out.stdout.splitlines() if l.startswith('OUT')), None)
        self.assertIsNotNone(line, out.stderr[-1500:])
        return json.loads(line[3:])

    def test_deployed_addresses(self):
        s = self.load(SITE_URL='https://site.test/', API_URL='https://api.site.test/')
        self.assertIn('api.site.test', s['hosts'])
        self.assertEqual(s['cors'], ['https://site.test'])
        self.assertEqual(s['csrf'], ['https://site.test', 'https://api.site.test'])
        self.assertTrue(s['secure'])
        self.assertIn('redirect_uri=https://api.site.test/auth/complete/azuread-tenant-oauth2/', s['location'])

    def test_local_defaults(self):
        s = self.load(SITE_URL='', API_URL='')
        self.assertEqual(s['cors'], ['http://localhost:3000'])
        self.assertFalse(s['secure'])
        self.assertIn('redirect_uri=http://localhost:8000/auth/complete/azuread-tenant-oauth2/', s['location'])
