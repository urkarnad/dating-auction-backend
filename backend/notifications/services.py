from abc import ABC, abstractmethod
from typing import Optional
import aiohttp
import asyncio
from django.conf import settings
from django.core.mail import send_mail
from asgiref.sync import async_to_sync, sync_to_async
import logging

logger = logging.getLogger(__name__)


class NotificationChannel(ABC):
    @abstractmethod
    async def send(self, recipient: str, message: str, **kwargs) -> bool:
        pass

    @abstractmethod
    def is_enabled_for_user(self, user) -> bool:
        pass

    @abstractmethod
    def get_recipient_id(self, user) -> Optional[str]:
        pass


class DiscordChannel(NotificationChannel):
    def __init__(self):
        self.bot_url = getattr(settings, 'DISCORD_BOT_URL', 'http://localhost:5005')

    async def send(self, recipient: str, message: str, **kwargs) -> bool:
        try:
            timeout = aiohttp.ClientTimeout(total=30)

            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                        f'{self.bot_url}/notify',
                        json={
                            'discord_id': recipient,
                            'message': message,
                            **kwargs
                        }
                ) as response:
                    if response.status == 200:
                        logger.info(f"Discord notification sent to {recipient}")
                        return True
                    else:
                        logger.warning(f"Discord notification failed with status {response.status}")
                        return False

        except aiohttp.ClientConnectorError:
            logger.error(f"Discord bot server unavailable for {recipient}")
            return False
        except asyncio.TimeoutError:
            logger.error(f"Discord notification timeout for {recipient}")
            return False
        except Exception as e:
            logger.error(f"Discord notification error: {e}")
            return False

    def is_enabled_for_user(self, user) -> bool:
        return bool(getattr(user, 'discord_id', None))

    def get_recipient_id(self, user) -> Optional[str]:
        return getattr(user, 'discord_id', None)


class EmailChannel(NotificationChannel):
    async def send(self, recipient: str, message: str, **kwargs) -> bool:
        lot_id = kwargs.get('lot_id')
        link = (f"Переглянути лот: {settings.FRONTEND_URL}/lots/{lot_id}" if lot_id
                else f"Сайт аукціону: {settings.FRONTEND_URL}")
        body = (
            f"{message}\n\n"
            f"{link}\n\n"
            f"Вимкнути сповіщення можна в профілі: {settings.FRONTEND_URL}/profile"
        )
        try:
            await sync_to_async(send_mail)(kwargs['subject'], body, None, [recipient])
            return True
        except Exception as e:
            logger.error(f"Email notification error: {type(e).__name__}")
            return False

    def is_enabled_for_user(self, user) -> bool:
        return bool(settings.EMAIL_HOST and user.email_notifications and user.email)

    def get_recipient_id(self, user) -> Optional[str]:
        return user.email


def send_ban_email(user) -> bool:
    """Sent to everyone who gets banned, whether or not they subscribed to bid emails."""
    if not settings.EMAIL_HOST:
        logger.warning(f"Ban email not sent to user {user.id}: email is not configured")
        return False
    try:
        send_mail(
            'Ваш акаунт на аукціоні забанено',
            'Організатори забанили ваш акаунт на Аукціоні побачень.\n\n'
            'Ви можете переглядати сайт, але не можете робити ставки, коментувати '
            'чи змінювати лот і профіль. Усі ваші ставки скасовано.\n\n'
            f'Якщо це помилка, напишіть нам: {settings.FRONTEND_URL}/contacts',
            None,
            [user.email],
        )
        return True
    except Exception as e:
        logger.error(f"Ban email failed for user {user.id}: {type(e).__name__}")
        return False


class NotificationService:
    def __init__(self):
        self.channels = {'discord': DiscordChannel(), 'email': EmailChannel()}

    def get_enabled_channels(self, user):
        return [
            name for name, channel in self.channels.items()
            if channel.is_enabled_for_user(user)
        ]

    async def notify_bid_overbid(self, previous_bid, new_bid, lot) -> bool:
        # wrap django ORM access in sync_to_async
        previous_bidder = await sync_to_async(lambda: previous_bid.user)()
        message = await self._format_overbid_message(previous_bid, new_bid, lot)
        return await self._deliver(previous_bidder, message, lot, 'Твою ставку перебили')

    async def notify_leading_again(self, bid, lot) -> bool:
        def build():
            lot_name = f"{lot.first_name} {lot.last_name}".strip()
            return bid.user, (
                f"Твоя ставка в {bid.amount} грн на лот {lot_name} знову лідирує!\n\n"
                "Вищу ставку скасовано, бо її автора забанено."
            )

        user, message = await sync_to_async(build)()
        return await self._deliver(user, message, lot, 'Твоя ставка знову лідирує')

    async def notify_winner(self, bid, lot, code, note='') -> bool:
        def build():
            lot_name = f"{lot.first_name} {lot.last_name}".strip()
            return bid.user, (
                f"Вітаємо! Ви виграли лот {lot_name} зі ставкою {bid.amount} грн.\n\n"
                f"До сплати не менше {bid.amount} грн, більше можна. Посилання на оплату є на сторінці лота.\n\n"
                f"ДУЖЕ ВАЖЛИВО: у коментарі до платежу напишіть код {code}. "
                "Без нього нам буде важко зрозуміти, що платили саме ви."
                + (f"\n\n{note}" if note else "")
            )

        user, message = await sync_to_async(build)()
        return await self._deliver(user, message, lot, 'Ви виграли лот на аукціоні', always_email=True)

    async def notify_win_withdrawn(self, bid, new_bid, lot) -> bool:
        def build():
            lot_name = f"{lot.first_name} {lot.last_name}".strip()
            return bid.user, (
                f"Лот {lot_name} переходить до іншого учасника: його акаунт розбанили, "
                f"і його ставка в {new_bid.amount} грн вища за твою.\n\n"
                "Оплачувати цей лот не потрібно. Якщо ти вже надіслав/ла гроші, напиши організаторам."
            )

        user, message = await sync_to_async(build)()
        return await self._deliver(user, message, lot, 'Лот перейшов до іншого учасника', always_email=True)

    async def _deliver(self, user, message, lot, subject, always_email=False) -> bool:
        enabled_channels = self.get_enabled_channels(user)
        # winners owe money, so they get the email even without a subscription
        if always_email and settings.EMAIL_HOST and 'email' not in enabled_channels:
            enabled_channels.append('email')
        if not enabled_channels:
            logger.info(f"No notification channels enabled for user {user.id}")
            return False

        # every channel the user turned on; each handles its own errors
        results = await asyncio.gather(*(
            self.channels[name].send(
                recipient=self.channels[name].get_recipient_id(user),
                message=message,
                lot_id=lot.id if lot else None,
                subject=subject
            )
            for name in enabled_channels
        ))

        return any(results)

    async def _format_overbid_message(self, previous_bid, new_bid, lot) -> str:
        # wrap all django ORM access
        prev_amount = await sync_to_async(lambda: previous_bid.amount)()
        new_amount = await sync_to_async(lambda: new_bid.amount)()
        new_bidder_first_name = await sync_to_async(lambda: new_bid.user.first_name)()
        new_bidder_last_name = await sync_to_async(lambda: new_bid.user.last_name)()
        new_bidder = f'{new_bidder_first_name} {new_bidder_last_name}'.strip()

        def bidder_info():
            bidder = new_bid.user
            return '' if bidder.lot_set.exists() else bidder.study_info

        info = await sync_to_async(bidder_info)()
        if info:
            new_bidder = f'{new_bidder} ({info})'

        # the name shown on the lot, which can differ from the owner's profile
        first_name = await sync_to_async(lambda: lot.first_name)()
        last_name = await sync_to_async(lambda: lot.last_name)()
        lot_name = f"{first_name} {last_name}".strip()

        if not lot_name:
            lot_name = ""

        message = (
            f"Твоя ставка в {prev_amount} грн на лот {lot_name} була перебита!\n\n"
            f"Нова ставка: {new_amount} грн\n"
            f"Поставлена: {new_bidder}"
        )

        return message

    def notify_bid_overbid_sync(self, previous_bid, new_bid, lot) -> bool:

        try:
            # async_to_sync runs the ORM calls on this thread's own DB connection;
            # a hand-made event loop opened a second one that was never closed
            return async_to_sync(self.notify_bid_overbid)(previous_bid, new_bid, lot)
        except Exception as e:
            logger.error(f"Error in notify_bid_overbid_sync: {e}")
            return False

    def notify_winner_sync(self, bid, lot, code, note='') -> bool:
        try:
            return async_to_sync(self.notify_winner)(bid, lot, code, note)
        except Exception as e:
            logger.error(f"Error in notify_winner_sync: {e}")
            return False

    def notify_invitation_sync(self, user, reasons, text) -> bool:
        message = (
            "Запрошуємо вас на офлайн-частину аукціону!\n\n"
            "Там розіграють:\n" + "\n".join(f"- {reason}" for reason in reasons) + f"\n\n{text}"
        )
        try:
            return async_to_sync(self._deliver)(
                user, message, None, 'Запрошення на офлайн-аукціон', always_email=True
            )
        except Exception as e:
            logger.error(f"Error in notify_invitation_sync: {e}")
            return False

    def notify_win_withdrawn_sync(self, bid, new_bid, lot) -> bool:
        try:
            return async_to_sync(self.notify_win_withdrawn)(bid, new_bid, lot)
        except Exception as e:
            logger.error(f"Error in notify_win_withdrawn_sync: {e}")
            return False

    def notify_leading_again_sync(self, bid, lot) -> bool:
        try:
            return async_to_sync(self.notify_leading_again)(bid, lot)
        except Exception as e:
            logger.error(f"Error in notify_leading_again_sync: {e}")
            return False


notification_service = NotificationService()