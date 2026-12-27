from unittest.mock import patch

from cloudinary_storage.storage import MediaCloudinaryStorage
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from auction.models import Lot

User = get_user_model()


class LotBackgroundStorageTests(TestCase):
    def test_background_goes_to_cloudinary(self):
        user = User.objects.create_user(email='u@ukma.edu.ua', password='x')
        lot = Lot.objects.create(user=user)
        client = APIClient()
        client.force_authenticate(user)

        with patch.object(MediaCloudinaryStorage, '_save', return_value='lot_backgrounds/bg') as save, \
                patch.object(MediaCloudinaryStorage, 'url', return_value='https://res.cloudinary.com/x/bg'):
            r = client.post('/mylot/background/', {'background': SimpleUploadedFile('bg.png', b'x')})

        self.assertEqual((r.status_code, r.data['background_image']), (201, 'https://res.cloudinary.com/x/bg'))
        save.assert_called_once()
        lot.refresh_from_db()
        self.assertEqual(lot.background_image.name, 'lot_backgrounds/bg')
