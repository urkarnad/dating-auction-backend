from django.db import migrations, models


def mark_students(apps, schema_editor):
    Role = apps.get_model("auction", "Role")
    Role.objects.filter(name__istartswith="студент").update(needs_study_info=True)


class Migration(migrations.Migration):

    dependencies = [
        ("auction", "0006_complaint_lot_and_date"),
    ]

    operations = [
        migrations.AddField(
            model_name="role",
            name="needs_study_info",
            field=models.BooleanField(
                default=False,
                help_text="Faculty and year of study are required for this role (students).",
            ),
        ),
        migrations.RunPython(mark_students, migrations.RunPython.noop),
    ]
