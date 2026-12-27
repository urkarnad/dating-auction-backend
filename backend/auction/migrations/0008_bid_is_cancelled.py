from django.db import migrations, models


def cancel_bids_of_banned(apps, schema_editor):
    """People banned before this existed: same rule as auction/bans.py."""
    Bid = apps.get_model("auction", "Bid")
    Lot = apps.get_model("auction", "Lot")

    banned = Bid.objects.filter(user__is_banned=True)
    lot_ids = list(banned.values_list("lot_id", flat=True).distinct())
    banned.update(is_cancelled=True, is_overbid=True)

    for lot_id in lot_ids:
        bids = Bid.objects.filter(lot_id=lot_id)
        leader = bids.filter(is_cancelled=False).order_by("-amount").first()
        if leader:
            bids.filter(pk=leader.pk).update(is_overbid=False)
        Lot.objects.filter(pk=lot_id).update(last_bet=leader.amount if leader else 0)


class Migration(migrations.Migration):

    dependencies = [
        ("auction", "0007_role_needs_study_info"),
        ("user", "0005_customuser_email_notifications"),
    ]

    operations = [
        migrations.AddField(
            model_name="bid",
            name="is_cancelled",
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(cancel_bids_of_banned, migrations.RunPython.noop),
    ]
