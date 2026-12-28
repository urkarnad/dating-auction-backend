from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

from backend.user.models import CustomUser


class Role(models.Model):
    name = models.CharField(max_length=100)
    needs_study_info = models.BooleanField(
        default=False, help_text='Faculty and year of study are required for this role (students).'
    )

    def __str__(self):
        return self.name


class Faculty(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Major(models.Model):
    name = models.CharField(max_length=100)
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE)

    def __str__(self):
        return self.name


class Lot(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    description = models.TextField(null=True, blank=True)
    last_bet = models.IntegerField(default=0)
    display_first_name = models.CharField(max_length=150, blank=True)
    display_last_name = models.CharField(max_length=150, blank=True)

    # Look of the lot page. Only ever holds values the serializer has validated
    # against an allowlist — never user-authored CSS or markup.
    theme = models.JSONField(default=dict, blank=True)
    background_image = models.ImageField(upload_to='lot_backgrounds/', null=True, blank=True)

    @property
    def first_name(self):
        return self.display_first_name or self.user.first_name

    @property
    def last_name(self):
        return self.display_last_name or self.user.last_name


class Bid(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    lot = models.ForeignKey(Lot, on_delete=models.CASCADE)
    amount = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    is_overbid = models.BooleanField(default=False)
    is_cancelled = models.BooleanField(default=False)  # the bidder was banned, see bans.py

    # used once the auction is over and this is the winning bid, see results.py
    paid_at = models.DateTimeField(null=True, blank=True)
    winner_notified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']


class WinningBid(Bid):
    """The same bids, as a separate payments list in the admin panel."""
    class Meta:
        proxy = True
        ordering = ['lot_id']
        verbose_name = 'winning bid'


class AuctionState(models.Model):
    """A single row describing the auction as a whole."""
    ended_at = models.DateTimeField(null=True, blank=True, editable=False)
    jar_url = models.URLField(
        'посилання на банку', blank=True,
        validators=[RegexValidator(
            r'^https://send\.monobank\.ua/jar/\w+$',
            'Посилання має виглядати як https://send.monobank.ua/jar/...',
            code='jar_url',  # the default code would swap in Django's own message
        )],
    )

    # the offline part, see offline.py
    offline_from = models.PositiveIntegerField(
        'поріг офлайн-аукціону, грн', default=1000,
        help_text='Лоти зі ставкою від цієї суми включно розігрують офлайн. Після завершення аукціону не змінюється.',
    )
    invitation_text = models.TextField(
        'текст запрошення на офлайн-аукціон', blank=True,
        help_text='Для власників дорогих лотів і всіх, хто ставив на них від цієї суми: місце, час, деталі. '
                  'Буде в листі та на сайті.',
    )
    afterparty_text = models.TextField(
        'текст про офлайн-частину та афтепаті', blank=True,
        help_text='Для всіх інших. Буде на сайті та в листі про оплату.',
    )

    # the bank's internal id of that jar, see payments.py
    jar_id = models.CharField(max_length=64, blank=True, editable=False)

    class Meta:
        verbose_name = verbose_name_plural = 'auction'

    def __str__(self):
        return 'Аукціон'

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]


class Invitation(models.Model):
    """Whether someone was told about the offline auction, see offline.py."""
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'offline invitation'

    def __str__(self):
        return str(self.user)


class Payment(models.Model):
    """Money that arrived in the jar, see payments.py."""
    external_id = models.CharField(max_length=64, unique=True)
    amount = models.PositiveBigIntegerField()  # kopecks
    comment = models.TextField(blank=True)
    description = models.TextField(blank=True)
    received_at = models.DateTimeField()
    bid = models.ForeignKey(Bid, on_delete=models.SET_NULL, null=True, blank=True, related_name='payments')

    class Meta:
        ordering = ['-received_at']

    def __str__(self):
        return f'{self.amount / 100:.2f} грн'


class Comment(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    text = models.TextField(null=True, blank=True)
    bid = models.ForeignKey(Bid, on_delete=models.CASCADE, null=True, blank=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True)
    lot = models.ForeignKey(Lot, on_delete=models.CASCADE)
    # removed by its author: shown as a placeholder so the replies keep their place
    is_deleted = models.BooleanField(default=False)

    class Meta:
        ordering = ['created_at']


class Themes(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Complaints(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    theme = models.ForeignKey(Themes, on_delete=models.CASCADE)
    # kept when the lot is removed, so the complaint itself stays on record
    lot = models.ForeignKey(Lot, on_delete=models.SET_NULL, null=True, blank=True)
    text = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'complaints'

    def __str__(self):
        return f"{self.theme} #{self.pk}"
