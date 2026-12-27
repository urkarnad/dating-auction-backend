from django.db import migrations

THEMES = [
    "Спам",
    "Образи або цькування",
    "Погрози",
    "Неприйнятна музика",
    "Неприйнятні фото або оформлення",
    "Чужі фото або фейковий лот",
    "Інше",
]


def seed(apps, schema_editor):
    """Only fill an empty table, so themes added through the admin are left alone."""
    Themes = apps.get_model("auction", "Themes")
    if not Themes.objects.exists():
        Themes.objects.bulk_create(Themes(name=name) for name in THEMES)


class Migration(migrations.Migration):

    dependencies = [
        ("auction", "0004_seed_reference_data"),
    ]

    operations = [
        # Reversing is a no-op: complaints may already reference these rows.
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
