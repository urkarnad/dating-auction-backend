from cloudinary import uploader
from cloudinary_storage.storage import MediaCloudinaryStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class MediaStorage(MediaCloudinaryStorage):
    """Cloudinary, with iPhone and Mac photos (HEIC) stored as JPEG: most browsers can't show HEIC."""

    def _upload(self, name, content):
        if not name.lower().endswith(('.heic', '.heif')):
            return super()._upload(name, content)
        # Cloudinary converts it, so our server never has to decode an untrusted file
        return uploader.upload(
            content, use_filename=True, resource_type='image', tags=self.TAG,
            folder=name.rpartition('/')[0], format='jpg',
        )
