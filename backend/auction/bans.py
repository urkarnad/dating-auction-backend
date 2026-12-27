from functools import partial

from django.db import transaction

from auction.models import AuctionState, Bid, Lot
from auction.results import notify_winners_later
from backend.notifications.services import notification_service


def cancel_bids_of(user):
    """Withdraw a banned user's bids and hand each lot back to the best remaining one.

    Cancelled bids stay cancelled after an unban: others may have bid since then.
    """
    with transaction.atomic():
        lot_ids = Bid.objects.filter(user=user, is_cancelled=False).values('lot_id')
        # same lock as placing a bid, so the two can't interleave
        for lot in Lot.objects.select_for_update().filter(pk__in=lot_ids).order_by('pk'):
            bids = Bid.objects.filter(lot=lot)
            bids.filter(user=user).update(is_cancelled=True, is_overbid=True)

            leader = bids.filter(is_cancelled=False).order_by('-amount').first()
            if leader:
                bids.filter(pk=leader.pk).update(is_overbid=False)
            lot.last_bet = leader.amount if leader else 0
            lot.save(update_fields=['last_bet'])

            # they were told they had been outbid, so tell them they are back in the lead
            if leader and leader.is_overbid and AuctionState.load().ended_at:
                notify_winners_later([leader.pk])
            elif leader and leader.is_overbid:
                transaction.on_commit(partial(notification_service.notify_leading_again_sync, leader, lot))
