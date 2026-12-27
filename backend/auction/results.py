"""What happens once the auction is over: who won each lot and who has paid."""
import threading
from functools import partial

from django.db import connection, transaction
from django.utils import timezone

from auction.models import AuctionState, Bid
from backend.notifications.services import notification_service


def winning_bids():
    return Bid.objects.filter(is_overbid=False, is_cancelled=False)


def payment_code(lot_id):
    return f'LOT-{lot_id}'


def end_auction():
    """Stop bidding and tell the winners. Returns False if it was already over."""
    AuctionState.load()
    with transaction.atomic():
        # bids take the same lock, so none can slip in while the auction is closing
        state = AuctionState.objects.select_for_update().get(pk=1)
        if state.ended_at:
            return False
        state.ended_at = timezone.now()
        state.save(update_fields=['ended_at'])
        ids = winning_bids().filter(winner_notified_at=None, paid_at=None).values_list('pk', flat=True)
        notify_winners_later(list(ids))
    return True


def resume_auction():
    AuctionState.load()
    AuctionState.objects.filter(pk=1).update(ended_at=None)


def notify_winners(bid_ids):
    for bid in winning_bids().filter(pk__in=bid_ids).select_related('user', 'lot__user'):
        if notification_service.notify_winner_sync(bid, bid.lot, payment_code(bid.lot_id)):
            Bid.objects.filter(pk=bid.pk).update(winner_notified_at=timezone.now())


def _notify_and_disconnect(bid_ids):
    try:
        notify_winners(bid_ids)
    finally:
        connection.close()


def notify_winners_later(bid_ids):
    """In the background: dozens of emails would outlast the web request."""
    if bid_ids:
        thread = threading.Thread(target=partial(_notify_and_disconnect, bid_ids))
        transaction.on_commit(thread.start)


def lot_result(lot, viewer):
    """Fields a lot page needs to show the outcome; payment details go to the winner only."""
    state = AuctionState.load()
    result = {'auction_ended': state.ended_at is not None, 'winner_name': None, 'payment': None}
    if not state.ended_at:
        return result

    bid = winning_bids().filter(lot=lot).select_related('user').first()
    if bid:
        result['winner_name'] = str(bid.user).strip()
        if bid.user_id == viewer.id:
            result['payment'] = {
                'amount': bid.amount,
                'code': payment_code(lot.id),
                'url': state.jar_url,
                'is_paid': bid.paid_at is not None,
            }
    return result
