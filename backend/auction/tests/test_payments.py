from datetime import timedelta
from io import StringIO
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from auction.models import AuctionState, Bid, Lot, Payment
from auction.payments import PaymentCheckError, check_payments, lot_id_in

User = get_user_model()


@override_settings(MONOBANK_TOKEN='secret-token')
class PaymentTests(TestCase):
    def setUp(self):
        self.winner, self.other, self.owner = [
            User.objects.create_user(email=f'{n}@ukma.edu.ua', password='x', first_name=n) for n in 'wxo'
        ]
        self.lot = Lot.objects.create(user=self.owner, last_bet=50)
        self.bid = Bid.objects.create(user=self.winner, lot=self.lot, amount=50)
        AuctionState.objects.create(
            pk=1, jar_url='https://send.monobank.ua/jar/abc', ended_at=timezone.now() - timedelta(hours=1)
        )
        self.items = []
        self.urls = []
        patcher = patch('auction.payments.requests.get', side_effect=self.bank)
        patcher.start()
        self.addCleanup(patcher.stop)

    def bank(self, url, headers, timeout):
        self.urls.append(url)
        self.assertEqual(headers, {'X-Token': 'secret-token'})
        data = self.items
        if url.endswith('client-info'):
            data = {'jars': [
                {'id': 'wrong', 'sendId': 'zzz', 'currencyCode': 980},
                {'id': 'JAR', 'sendId': 'abc', 'currencyCode': 980},
            ]}
        return Mock(status_code=200, json=lambda: data)

    def pay(self, amount, comment=None):
        item = {'id': f'p{len(self.items)}', 'time': int(timezone.now().timestamp()), 'amount': amount,
                'description': 'Від: Хтось'}
        if comment is not None:
            item['comment'] = comment
        self.items.append(item)

    def is_paid(self):
        self.bid.refresh_from_db()
        return self.bid.paid_at is not None

    def code(self):
        return f'LOT-{self.lot.id}'

    def test_reads_codes_people_really_type(self):
        for text in ('LOT-17', 'lot 17', 'за ЛОТ-17, дякую', 'LОТ17', 'Lot - 17', 'LOT-17 lot17'):
            self.assertEqual(lot_id_in(text), 17, text)
        for text in (None, '', '17', 'слот 17', 'pilot-17', 'LOT-17 LOT-18'):
            self.assertIsNone(lot_id_in(text), text)

    def test_exact_and_larger_sums_pay_but_smaller_do_not(self):
        for amount, expected in ((4999, False), (5000, True), (9900, True)):
            Payment.objects.all().delete()
            Bid.objects.update(paid_at=None)
            self.items.clear()
            self.pay(amount, self.code())
            check_payments()
            self.assertEqual(self.is_paid(), expected, amount)

    def test_parts_add_up_and_nothing_is_counted_twice(self):
        self.pay(3000, self.code())
        check_payments()
        check_payments()
        self.assertFalse(self.is_paid())
        self.pay(2000, self.code())
        check_payments()
        self.assertTrue(self.is_paid())
        self.assertEqual(Payment.objects.count(), 2)

    def test_payment_without_a_code_waits_for_an_admin(self):
        self.pay(5000)
        self.pay(-5000, self.code())
        self.assertIn('без лота: 1', check_payments())
        self.assertFalse(self.is_paid())
        payment = Payment.objects.get()

        admin = User.objects.create_superuser(email='admin@ukma.edu.ua', password='x')
        self.client.force_login(admin)
        self.assertContains(self.client.get('/admin/auction/payment/?matched=no'), '50.00')
        r = self.client.post(f'/admin/auction/payment/{payment.pk}/change/', {'bid': self.bid.pk})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(self.is_paid())
        self.assertContains(self.client.get('/admin/auction/winningbid/'), 'Перевірити оплати зараз')

    def test_removed_mark_is_not_put_back(self):
        self.pay(5000, self.code())
        check_payments()
        Bid.objects.update(paid_at=None)
        check_payments()
        self.assertFalse(self.is_paid())

    def test_replaced_winner_needs_a_person(self):
        Bid.objects.create(
            user=self.other, lot=self.lot, amount=90, is_cancelled=True, is_overbid=True,
            winner_notified_at=timezone.now(),
        )
        self.pay(9000, self.code())
        check_payments()
        self.assertFalse(self.is_paid())
        self.assertIsNone(Payment.objects.get().bid)

    def test_reads_only_the_jar_and_looks_it_up_once(self):
        check_payments()
        check_payments()
        self.assertEqual(sum('client-info' in u for u in self.urls), 1)
        self.assertTrue(all('/statement/JAR/' in u for u in self.urls if 'client-info' not in u))

    def test_trial_run_changes_nothing_and_works_before_the_end(self):
        AuctionState.objects.update(ended_at=None)
        with self.assertRaises(PaymentCheckError):
            check_payments()
        self.pay(5000, self.code())
        out = StringIO()
        call_command('check_payments', '--test', stdout=out)
        self.assertIn(f'50.00 грн | коментар: {self.code()} | лот {self.lot.id}', out.getvalue())
        self.assertEqual((Payment.objects.count(), self.is_paid()), (0, False))

    def test_admin_button_reports_bank_errors_without_the_token(self):
        self.client.force_login(User.objects.create_superuser(email='admin@ukma.edu.ua', password='x'))
        with patch('auction.payments.requests.get', return_value=Mock(status_code=403)):
            r = self.client.post('/admin/auction/winningbid/check/', follow=True)
        self.assertContains(r, 'onobank не прийняв токен')
        self.assertNotContains(r, 'secret-token')
        self.assertEqual(self.client.get('/admin/auction/winningbid/check/').status_code, 405)
        self.client.logout()
        self.assertEqual(self.client.post('/admin/auction/winningbid/check/').status_code, 302)
