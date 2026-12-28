"""Lots with a bid at or above the limit are decided in person: who is invited and what they are told."""
from django.db import transaction
from django.utils import timezone

from auction.models import AuctionState, Bid, Invitation
from backend.notifications.services import notification_service


def offline_bids():
    return Bid.objects.filter(is_cancelled=False, amount__gte=AuctionState.load().offline_from)


def is_offline(lot):
    return offline_bids().filter(lot=lot).exists()


def invitees(user=None):
    """Owners of those lots and everyone who bid the limit or more, with the lots that got them invited."""
    people = {}

    def add(person, lot, amount, is_mine):
        if person.is_banned or not person.is_active or (user and person != user):
            return
        lots = people.setdefault(person.pk, {'user': person, 'lots': {}})['lots']
        lots[lot.pk] = {
            'id': lot.pk,
            'amount': amount,
            'is_mine': is_mine,
        }

    # ascending, so the highest amount is the one that stays
    for bid in offline_bids().select_related('user', 'lot__user').order_by('lot_id', 'amount'):
        add(bid.user, bid.lot, bid.amount, False)
        add(bid.lot.user, bid.lot, bid.amount, True)
    return {pk: {**p, 'lots': list(p['lots'].values())} for pk, p in people.items()}


def describe(lot):
    if lot['is_mine']:
        return f"ваш лот #{lot['id']}, найвища ставка {lot['amount']} грн"
    return f"лот #{lot['id']}, ваша ставка {lot['amount']} грн"


def offline_notice(user):
    """What the site shows this person about the offline part once the online one is over."""
    state = AuctionState.load()
    if not state.ended_at or user.is_banned:
        return {'kind': None}
    invited = invitees(user).get(user.pk)
    if invited:
        return {'kind': 'invitation', 'text': state.invitation_text.strip(), 'lots': invited['lots']}
    if state.afterparty_text.strip():
        return {'kind': 'afterparty', 'text': state.afterparty_text.strip(), 'lots': []}
    return {'kind': None}


def sync_invitations():
    """A row for everyone invited now. Returns their user ids."""
    ids = list(invitees())
    Invitation.objects.bulk_create([Invitation(user_id=pk) for pk in ids], ignore_conflicts=True)
    return ids


def send_invitations():
    """Email everyone invited who has not been told yet."""
    state = AuctionState.load()
    text = state.invitation_text.strip()
    if not state.ended_at or not text:
        return
    sync_invitations()
    for pk, person in invitees().items():
        with transaction.atomic():
            # locked while sending, so a second click can't send it twice
            invitation = Invitation.objects.select_for_update().get(user_id=pk)
            if invitation.sent_at:
                continue
            reasons = [describe(lot) for lot in person['lots']]
            if notification_service.notify_invitation_sync(person['user'], reasons, text):
                invitation.sent_at = timezone.now()
                invitation.save(update_fields=['sent_at'])
