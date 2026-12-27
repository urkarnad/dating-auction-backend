import time
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from django.utils import timezone

from auction.models import AuctionState
from auction.payments import PaymentCheckError, check_payments, incoming, lot_id_in

EVERY = 120  # seconds; the bank allows one request a minute


class Command(BaseCommand):
    help = 'Finds payments for won lots in the monobank jar.'

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument('--test', action='store_true', help='show the last 24 hours, change nothing')
        mode.add_argument('--watch', action='store_true', help='keep checking')

    def handle(self, *args, **options):
        if options['watch']:
            return self.watch()
        try:
            if options['test']:
                self.show_recent()
            else:
                self.stdout.write(check_payments())
        except PaymentCheckError as e:
            raise CommandError(str(e))

    def show_recent(self):
        items, _ = incoming(timezone.now() - timedelta(days=1))
        self.stdout.write(f'Поповнень за добу: {len(items)}')
        for item in items:
            lot = lot_id_in(item.get('comment'))
            self.stdout.write(
                f"{item['amount'] / 100:.2f} грн | коментар: {item.get('comment') or 'немає'} | "
                + (f'лот {lot}' if lot else 'код не розпізнано')
            )

    def watch(self):
        while True:
            try:
                close_old_connections()
                state = AuctionState.load()
                if settings.MONOBANK_TOKEN and state.jar_url and state.ended_at:
                    self.stdout.write(check_payments())
            except Exception as e:
                # keep going: the bank or the database may be back next time
                self.stderr.write(str(e) if isinstance(e, PaymentCheckError) else type(e).__name__)
            time.sleep(EVERY)
