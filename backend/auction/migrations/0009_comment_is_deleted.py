from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("auction", "0008_bid_is_cancelled"),
    ]

    operations = [
        migrations.AddField(
            model_name="comment",
            name="is_deleted",
            field=models.BooleanField(default=False),
        ),
    ]
