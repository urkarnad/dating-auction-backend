"""Social links are shown to everyone behind a trusted icon or player, so each
one may only point at the service it claims to be."""
from urllib.parse import urlsplit

from rest_framework import serializers

HOSTS = {
    'SoundCloud': {'soundcloud.com', 'www.soundcloud.com', 'm.soundcloud.com', 'on.soundcloud.com'},
    'Instagram': {'instagram.com', 'www.instagram.com'},
    'Facebook': {'facebook.com', 'www.facebook.com', 'm.facebook.com', 'web.facebook.com'},
}


def validate_social_link(service, value):
    if not value:
        return value
    try:
        url = urlsplit(value)
        ok = url.scheme == 'https' and url.netloc.lower() in HOSTS[service]
    except ValueError:
        ok = False
    if not ok:
        raise serializers.ValidationError(
            f'Вставте посилання на {service}, яке починається з https://{service.lower()}.com/'
        )
    return value
