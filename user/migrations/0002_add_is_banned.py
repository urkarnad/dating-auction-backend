from django.db import migrations


def add_is_banned_if_missing(apps, schema_editor):
    """0001_initial already creates is_banned, but databases that applied an
    older version of 0001 may not have the column yet."""
    CustomUser = apps.get_model("user", "CustomUser")
    table = CustomUser._meta.db_table
    connection = schema_editor.connection

    with connection.cursor() as cursor:
        columns = {
            column.name
            for column in connection.introspection.get_table_description(cursor, table)
        }

    if "is_banned" not in columns:
        schema_editor.add_field(CustomUser, CustomUser._meta.get_field("is_banned"))


class Migration(migrations.Migration):

    dependencies = [
        ('user', '0001_initial'),
    ]

    operations = [
        # Reversing is a no-op: the column belongs to 0001_initial.
        migrations.RunPython(add_is_banned_if_missing, migrations.RunPython.noop),
    ]
