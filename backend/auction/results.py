"""What happens once the auction is over: who won each lot and who has paid."""
import threading
from functools import partial

from django.db import connection, transaction
from django.utils import timezone

from auction.models import AuctionState, Bid
from auction.offline import invitees, is_offline, send_invitations
from backend.notifications.services import notification_service


def winning_bids():
    """Bids that won online. Dearer lots are still to be decided in person, see offline.py."""
    return Bid.objects.filter(
        is_overbid=False, is_cancelled=False, amount__lt=AuctionState.load().offline_from
    )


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
        send_invitations_later()
    return True


def resume_auction():
    AuctionState.load()
    AuctionState.objects.filter(pk=1).update(ended_at=None)


def notify_winners(bid_ids):
    afterparty = AuctionState.load().afterparty_text.strip()
    invited = invitees()
    for bid in winning_bids().filter(pk__in=bid_ids).select_related('user', 'lot__user'):
        # people invited to the offline auction get a separate, fuller message about it
        note = '' if bid.user_id in invited else afterparty
        if notification_service.notify_winner_sync(bid, bid.lot, payment_code(bid.lot_id), note):
            Bid.objects.filter(pk=bid.pk).update(winner_notified_at=timezone.now())


def _run_and_disconnect(job):
    try:
        job()
    finally:
        connection.close()


def _later(job):
    """In the background: dozens of emails would outlast the web request."""
    thread = threading.Thread(target=partial(_run_and_disconnect, job))
    transaction.on_commit(thread.start)


def notify_winners_later(bid_ids):
    if bid_ids:
        _later(partial(notify_winners, bid_ids))


def send_invitations_later():
    _later(send_invitations)


def lot_result(lot, viewer):
    """Fields a lot page needs to show the outcome; payment details go to the winner only."""
    state = AuctionState.load()
    result = {'auction_ended': state.ended_at is not None, 'offline': False, 'winner_name': None, 'payment': None}
    if not state.ended_at:
        return result

    result['offline'] = is_offline(lot)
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
