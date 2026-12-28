"""Matches money that arrived in the monobank jar with the lots people won."""
import re
from datetime import datetime, timedelta, timezone as dt_timezone

import requests
from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from auction.models import AuctionState, Bid, Payment
from auction.results import winning_bids

API = 'https://api.monobank.ua'
MAX_ITEMS = 500  # the bank returns no more than this at once
UAH = 980

# LOT-17, lot 17, and the same typed on a Ukrainian keyboard: ЛОТ-17, or a Cyrillic О or Т
CODE = re.compile(r'(?<!\w)[LЛ][OО][TТ]\W{0,3}(\d{1,9})(?!\d)', re.IGNORECASE)


class PaymentCheckError(Exception):
    """Something the organisers can act on; the text is shown to them."""


def lot_id_in(comment):
    """The lot a comment names, or None if it names none or several."""
    found = {int(n) for n in CODE.findall(comment or '')}
    return found.pop() if len(found) == 1 else None


def _get(path):
    if not settings.MONOBANK_TOKEN:
        raise PaymentCheckError('MONOBANK_TOKEN не задано в .env.')
    try:
        response = requests.get(API + path, headers={'X-Token': settings.MONOBANK_TOKEN}, timeout=20)
    except requests.RequestException:
        raise PaymentCheckError('monobank не відповідає, спробуйте пізніше.') from None
    if response.status_code == 429:
        raise PaymentCheckError('monobank дозволяє один запит на хвилину, спробуйте за хвилину.')
    if response.status_code in (401, 403):
        raise PaymentCheckError('monobank не прийняв токен.')
    if response.status_code != 200:
        raise PaymentCheckError(f'monobank повернув помилку {response.status_code}.')
    return response.json()


def _jar_id(state):
    """The API's own id of the jar, looked up once by the end of its public link."""
    if not state.jar_url:
        raise PaymentCheckError('Спершу вкажіть посилання на банку в адмінці, розділ Auction.')
    if state.jar_id:
        return state.jar_id

    public_id = state.jar_url.rsplit('/', 1)[-1]
    for jar in _get('/personal/client-info').get('jars') or []:
        if jar.get('sendId', '').rsplit('/', 1)[-1] == public_id:
            if jar.get('currencyCode') != UAH:
                raise PaymentCheckError('Банка має бути в гривні.')
            AuctionState.objects.filter(pk=state.pk, jar_url=state.jar_url).update(jar_id=jar['id'])
            return jar['id']
    raise PaymentCheckError('Банки з цим посиланням немає у власника токена.')


def incoming(since):
    """Top-ups of the jar since that moment. Only the jar is read, never other accounts."""
    jar_id = _jar_id(AuctionState.load())
    since = max(since, timezone.now() - timedelta(days=31))
    items = _get(f'/personal/statement/{jar_id}/{int(since.timestamp())}/{int(timezone.now().timestamp())}')
    return [i for i in items if i['amount'] > 0], len(items) >= MAX_ITEMS


def _winning_bid_for(comment):
    lot_id = lot_id_in(comment)
    if lot_id is None:
        return None
    winner = winning_bids().filter(lot_id=lot_id).first()
    # the winner was replaced after a ban or unban, so the money may be from either: leave it to a person
    if winner and Bid.objects.filter(lot_id=lot_id, winner_notified_at__isnull=False).exclude(
        user_id=winner.user_id
    ).exists():
        return None
    return winner


def received(bid):
    """Hryvnias received for a bid; people may pay in several parts."""
    return (bid.payments.aggregate(total=Sum('amount'))['total'] or 0) / 100


def mark_if_paid(bid):
    """Paying more than the bid is fine, paying less is not."""
    if bid.paid_at is None and received(bid) >= bid.amount:
        bid.paid_at = timezone.now()
        bid.save(update_fields=['paid_at'])
        return True
    return False


def check_payments():
    """Store new payments and mark the lots they cover. Returns a summary for the organisers."""
    state = AuctionState.load()
    if not state.ended_at:
        raise PaymentCheckError('Аукціон ще не завершено.')

    since = state.ended_at
    latest = Payment.objects.order_by('-received_at').first()
    if latest:
        since = max(since, latest.received_at - timedelta(days=1))
    items, truncated = incoming(since)

    new = paid = unmatched = 0
    for item in items:
        with transaction.atomic():
            payment, created = Payment.objects.get_or_create(
                external_id=item['id'],
                defaults={
                    'amount': item['amount'],
                    'comment': item.get('comment') or '',
                    'description': item.get('description') or '',
                    'received_at': datetime.fromtimestamp(item['time'], dt_timezone.utc),
                    'bid': _winning_bid_for(item.get('comment')),
                },
            )
            # only new money can mark a lot, so a mark an admin removed stays removed
            if created:
                new += 1
                if payment.bid is None:
                    unmatched += 1
                elif mark_if_paid(payment.bid):
                    paid += 1

    summary = f'Нових платежів: {new}, лотів оплачено: {paid}, без лота: {unmatched}.'
    if truncated:
        summary += ' Платежів забагато для одного запиту, звірте решту вручну.'
    return summary
