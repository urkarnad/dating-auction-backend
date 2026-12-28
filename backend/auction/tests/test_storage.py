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

    def test_iphone_photos_are_stored_as_jpeg(self):
        user = User.objects.create_user(email='u@ukma.edu.ua', password='x')
        Lot.objects.create(user=user)
        client = APIClient()
        client.force_authenticate(user)

        for url, field in (('/mylot/background/', 'background'), ('/mylot/upload-photo/', 'photo'),
                           ('/profile/upload-photo/', 'photo')):
            for name, converted in (('IMG_1.HEIC', 'jpg'), ('a.png', None)):
                with patch('cloudinary.uploader.upload', return_value={'public_id': 'x/y'}) as upload, \
                        patch('cloudinary.uploader.destroy', return_value={'result': 'ok'}):
                    r = client.post(url, {field: SimpleUploadedFile(name, b'x')})
                self.assertIn(r.status_code, (200, 201), url)
                self.assertEqual(upload.call_args.kwargs.get('format'), converted, (url, name))
