from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Q, Sum
from django.http import HttpResponseNotAllowed
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from backend.user.models import Gender, Year
from .models import Role, Faculty, Major, Lot, Themes, Complaints, AuctionState, Invitation, Payment, WinningBid
from .offline import describe, invitees, sync_invitations
from .payments import PaymentCheckError, check_payments, mark_if_paid, received
from .results import end_auction, notify_winners_later, payment_code, resume_auction, send_invitations_later, \
    winning_bids

admin.site.register(Gender)
admin.site.register(Year)
admin.site.register(Faculty)
admin.site.register(Major)
admin.site.register(Role)
admin.site.register(Lot)
admin.site.register(Themes)


@admin.register(Complaints)
class ComplaintsAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'theme', 'lot_link', 'lot_owner', 'user', 'text')
    list_filter = ('theme', 'created_at')
    search_fields = ('text', 'user__email', 'lot__user__email')
    list_select_related = ('theme', 'user', 'lot__user')
    readonly_fields = ('created_at', 'user', 'theme', 'lot_link', 'lot_owner', 'text')
    fields = readonly_fields

    def has_add_permission(self, request):
        return False

    @admin.display(description='lot')
    def lot_link(self, obj):
        if not obj.lot:
            return '—'
        return format_html(
            '<a href="{}/lots/{}" target="_blank">#{} {} {}</a>',
            settings.FRONTEND_URL, obj.lot_id, obj.lot_id, obj.lot.first_name, obj.lot.last_name,
        )

    @admin.display(description='lot owner')
    def lot_owner(self, obj):
        return obj.lot.user.email if obj.lot else '—'


@admin.register(AuctionState)
class AuctionStateAdmin(admin.ModelAdmin):
    fields = ('ended_at', 'jar_url', 'offline_from', 'invitation_text', 'afterparty_text')

    def get_readonly_fields(self, request, obj=None):
        # moving the limit later would change who won after everyone has been told
        return ('ended_at', 'offline_from') if obj and obj.ended_at else ('ended_at',)

    def _warn_if_no_text(self, request, obj):
        if invitees() and not obj.invitation_text.strip():
            self.message_user(
                request, 'Текст запрошення порожній, тому запрошення на офлайн-аукціон не надіслано. '
                         'Заповніть його в розділі Auction і натисніть «Надіслати запрошення».', messages.WARNING)
            return True
        return False

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        # there is only one auction, so skip the list
        return redirect(reverse('admin:auction_auctionstate_change', args=[AuctionState.load().pk]))

    def save_model(self, request, obj, form, change):
        if 'jar_url' in form.changed_data:
            obj.jar_id = ''  # looked up again for the new jar
        super().save_model(request, obj, form, change)

    def response_change(self, request, obj):
        if '_end' in request.POST:
            if end_auction():
                self.message_user(request, 'Аукціон завершено, переможцям надсилаються повідомлення.')
                self._warn_if_no_text(request, obj)
            return redirect(reverse('admin:auction_winningbid_changelist'))
        if '_invite' in request.POST and obj.ended_at:
            if self._warn_if_no_text(request, obj):
                return redirect(request.path)
            send_invitations_later()
            self.message_user(request, 'Запрошення надсилаються тим, хто їх ще не отримав.')
            return redirect(reverse('admin:auction_invitation_changelist'))
        if '_resume' in request.POST:
            resume_auction()
            self.message_user(request, 'Ставки знову приймаються.')
            return redirect(request.path)
        return super().response_change(request, obj)


class PaidFilter(admin.SimpleListFilter):
    title = 'оплата'
    parameter_name = 'paid'

    def lookups(self, request, model_admin):
        return [('yes', 'оплачено'), ('no', 'не оплачено')]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(paid_at__isnull=self.value() == 'no')
        return queryset


@admin.register(WinningBid)
class WinningBidAdmin(admin.ModelAdmin):
    """Who won and who has paid. Empty until the auction is over."""
    list_display = ('code', 'lot_link', 'winner', 'email', 'amount', 'received_sum', 'is_paid', 'paid_at', 'winner_notified_at')
    list_display_links = None
    list_filter = (PaidFilter,)
    search_fields = ('user__email', 'user__first_name', 'user__last_name')
    list_select_related = ('user', 'lot__user')
    actions = ('mark_paid', 'mark_unpaid', 'send_again')

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if not AuctionState.load().ended_at:
            return queryset.none()
        return queryset.filter(pk__in=winning_bids())

    def changelist_view(self, request, extra_context=None):
        sums = self.get_queryset(request).aggregate(
            total=Sum('amount'), paid=Sum('amount', filter=Q(paid_at__isnull=False))
        )
        subtitle = (
            f"Оплачено {sums['paid'] or 0} з {sums['total'] or 0} грн"
            if AuctionState.load().ended_at else 'Список з’явиться після завершення аукціону'
        )
        return super().changelist_view(request, {'subtitle': subtitle, **(extra_context or {})})

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description='код')
    def code(self, obj):
        return payment_code(obj.lot_id)

    @admin.display(description='лот')
    def lot_link(self, obj):
        return format_html(
            '<a href="{}/lots/{}" target="_blank">{} {}</a>',
            settings.FRONTEND_URL, obj.lot_id, obj.lot.first_name, obj.lot.last_name,
        )

    @admin.display(description='переможець')
    def winner(self, obj):
        return str(obj.user)

    @admin.display(description='пошта')
    def email(self, obj):
        return obj.user.email

    @admin.display(description='оплачено', boolean=True)
    def is_paid(self, obj):
        return obj.paid_at is not None

    @admin.display(description='надійшло')
    def received_sum(self, obj):
        return f'{received(obj):.2f}'

    def get_urls(self):
        return [
            path('check/', self.admin_site.admin_view(self.check_now), name='auction_check_payments'),
            *super().get_urls(),
        ]

    def check_now(self, request):
        if request.method != 'POST':
            return HttpResponseNotAllowed(['POST'])
        if not self.has_change_permission(request):
            raise PermissionDenied
        try:
            self.message_user(request, check_payments())
        except PaymentCheckError as e:
            self.message_user(request, str(e), messages.ERROR)
        return redirect(reverse('admin:auction_winningbid_changelist'))

    def _set_paid(self, request, queryset, paid_at, note):
        # one by one, so the history shows who marked what
        for bid in queryset.filter(paid_at__isnull=paid_at is not None):
            bid.paid_at = paid_at
            bid.save(update_fields=['paid_at'])
            self.log_change(request, bid, note)
        self.message_user(request, 'Готово.')

    @admin.action(description='Позначити оплаченими', permissions=['change'])
    def mark_paid(self, request, queryset):
        self._set_paid(request, queryset, timezone.now(), 'Оплачено')

    @admin.action(description='Зняти позначку оплати', permissions=['change'])
    def mark_unpaid(self, request, queryset):
        self._set_paid(request, queryset, None, 'Позначку оплати знято')

    @admin.action(description='Надіслати повідомлення про перемогу ще раз', permissions=['change'])
    def send_again(self, request, queryset):
        notify_winners_later(list(queryset.filter(paid_at=None).values_list('pk', flat=True)))
        self.message_user(request, 'Повідомлення надсилаються тим, хто ще не оплатив.', messages.INFO)


class MatchedFilter(admin.SimpleListFilter):
    title = 'лот'
    parameter_name = 'matched'

    def lookups(self, request, model_admin):
        return [('no', 'лот не визначено'), ('yes', 'лот визначено')]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(bid__isnull=self.value() == 'no')
        return queryset


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """Everything the check found; pick a lot by hand when the comment had no code."""
    list_display = ('__str__', 'received_at', 'comment', 'description', 'lot')
    list_filter = (MatchedFilter,)
    list_select_related = ('bid',)
    fields = ('amount_uah', 'received_at', 'comment', 'description', 'bid')
    readonly_fields = ('amount_uah', 'received_at', 'comment', 'description')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description='сума')
    def amount_uah(self, obj):
        return str(obj)

    @admin.display(description='лот')
    def lot(self, obj):
        return payment_code(obj.bid.lot_id) if obj.bid else 'не визначено'

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        field = super().formfield_for_foreignkey(
            db_field, request, queryset=winning_bids().select_related('user').order_by('lot_id'), **kwargs
        )
        field.label = 'лот'
        field.label_from_instance = lambda b: f'{payment_code(b.lot_id)}: {b.user}, {b.amount} грн'
        return field

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.bid and mark_if_paid(obj.bid):
            self.message_user(request, f'{payment_code(obj.bid.lot_id)} оплачено.')


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    """Everyone invited to the offline auction, and whether they have been told."""
    list_display = ('user', 'email', 'reasons', 'sent_at')
    list_display_links = None
    list_select_related = ('user',)
    search_fields = ('user__email', 'user__first_name', 'user__last_name')
    actions = ('send_again',)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(user_id__in=sync_invitations())

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description='пошта')
    def email(self, obj):
        return obj.user.email

    @admin.display(description='чому запрошено')
    def reasons(self, obj):
        person = invitees(obj.user).get(obj.user_id)
        return '; '.join(describe(lot) for lot in person['lots']) if person else ''

    @admin.action(description='Надіслати запрошення ще раз', permissions=['change'])
    def send_again(self, request, queryset):
        state = AuctionState.load()
        if not state.ended_at or not state.invitation_text.strip():
            self.message_user(request, 'Спершу завершіть аукціон і заповніть текст запрошення.', messages.ERROR)
            return
        Invitation.objects.filter(pk__in=list(queryset.values_list('pk', flat=True))).update(sent_at=None)
        send_invitations_later()
        self.message_user(request, 'Запрошення надсилаються.')
