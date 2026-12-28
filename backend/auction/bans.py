from functools import partial

from django.db import transaction

from auction.models import AuctionState, Bid, Lot
from auction.results import notify_winners_later, send_invitations_later
from backend.notifications.services import notification_service


def cancel_bids_of(user):
    """Withdraw a banned user's bids and hand each lot back to the best remaining one."""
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


def _still_valid(bids):
    """Ids of one person's bids on a lot, without those they later replaced with a lower one.

    Bids only go up, so a lower one means the earlier bid was already cancelled when it was made.
    """
    valid, lowest_since = [], None
    for bid in bids.order_by('-pk'):
        if lowest_since is None or bid.amount < lowest_since:
            valid.append(bid.pk)
            lowest_since = bid.amount
    return valid


def restore_bids_of(user):
    """Undo cancel_bids_of after an unban: the highest bid on each lot leads again."""
    with transaction.atomic():
        lot_ids = Bid.objects.filter(user=user, is_cancelled=True).values('lot_id')
        for lot in Lot.objects.select_for_update().filter(pk__in=lot_ids).order_by('pk'):
            bids = Bid.objects.filter(lot=lot)
            previous = bids.filter(is_cancelled=False, is_overbid=False).first()
            # someone else has already paid for this lot, so it stays theirs
            if previous and previous.paid_at:
                continue

            bids.filter(pk__in=_still_valid(bids.filter(user=user))).update(is_cancelled=False)
            leader = bids.filter(is_cancelled=False).order_by('-amount').first()
            if leader == previous:
                continue
            bids.filter(is_cancelled=False).exclude(pk=leader.pk).update(is_overbid=True)
            bids.filter(pk=leader.pk).update(is_overbid=False)
            lot.last_bet = leader.amount
            lot.save(update_fields=['last_bet'])

            state = AuctionState.load()
            ended = state.ended_at is not None
            if ended and not leader.paid_at:
                notify_winners_later([leader.pk])
            # an offline lot had no winner yet, so nobody lost it
            if previous and not (ended and previous.amount >= state.offline_from):
                notify = (notification_service.notify_win_withdrawn_sync if ended
                          else notification_service.notify_bid_overbid_sync)
                transaction.on_commit(partial(notify, previous, leader, lot))

        # a returning bid may take a lot offline and add people to invite
        if AuctionState.load().ended_at:
            send_invitations_later()
