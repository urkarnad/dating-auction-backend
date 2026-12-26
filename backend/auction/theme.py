"""Validation for lot page themes.

The theme is rendered into CSS custom properties on the client, so anything that
reaches the database here ends up inside a style attribute. Every value is therefore
checked against an allowlist: colours must be plain hex, everything else must be one
of a fixed set of choices. Unknown keys are dropped rather than rejected, so old
clients keep working when new options are added.
"""

import re

from rest_framework import serializers

HEX_COLOR = re.compile(r'^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$')

PATTERNS = ('none', 'dots', 'grid', 'hearts')
CARD_STYLES = ('solid', 'glass', 'outline')
BG_FITS = ('cover', 'contain', 'tile')

COLOR_KEYS = ('bg_color', 'accent', 'text')

# a single emoji, or nothing
STICKER_MAX_LEN = 4

DEFAULTS = {
    'bg_color': None,
    'accent': None,
    'text': None,
    'pattern': 'none',
    'card_style': 'solid',
    'bg_fit': 'cover',
    'bg_dim': 0,
    'sticker': '',
}


def validate_theme(value):
    """Return a cleaned theme dict, or raise ValidationError."""
    if value in (None, ''):
        return {}

    if not isinstance(value, dict):
        raise serializers.ValidationError('Тема має бути об’єктом.')

    cleaned = {}

    for key in COLOR_KEYS:
        color = value.get(key)
        if color in (None, ''):
            continue
        if not isinstance(color, str) or not HEX_COLOR.match(color):
            raise serializers.ValidationError(
                {key: 'Колір має бути у форматі #rrggbb.'}
            )
        cleaned[key] = color.lower()

    for key, allowed in (
        ('pattern', PATTERNS),
        ('card_style', CARD_STYLES),
        ('bg_fit', BG_FITS),
    ):
        choice = value.get(key)
        if choice in (None, ''):
            continue
        if choice not in allowed:
            raise serializers.ValidationError(
                {key: f'Дозволені значення: {", ".join(allowed)}.'}
            )
        cleaned[key] = choice

    dim = value.get('bg_dim')
    if dim not in (None, ''):
        try:
            dim = int(dim)
        except (TypeError, ValueError):
            raise serializers.ValidationError({'bg_dim': 'Має бути число 0-80.'})
        if not 0 <= dim <= 80:
            raise serializers.ValidationError({'bg_dim': 'Має бути число 0-80.'})
        cleaned['bg_dim'] = dim

    sticker = value.get('sticker')
    if sticker:
        if not isinstance(sticker, str) or len(sticker) > STICKER_MAX_LEN:
            raise serializers.ValidationError(
                {'sticker': 'Стікер — один емодзі.'}
            )
        # no letters, digits or punctuation: emoji only, so it cannot smuggle text
        if re.search(r'[\w<>&"\'/\\;:{}()]', sticker):
            raise serializers.ValidationError({'sticker': 'Стікер — один емодзі.'})
        cleaned['sticker'] = sticker

    return cleaned
