"""Subscribing to outbid notifications by email."""
import logging

from django.conf import settings
from django.core.mail import send_mail
from rest_framework.exceptions import APIException
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.user.permissions import NotBanned

logger = logging.getLogger(__name__)


class EmailUnavailable(APIException):
    status_code = 503
    default_detail = 'Не вдалося надіслати лист. Спробуйте пізніше.'


class EmailNotificationsView(APIView):
    permission_classes = [IsAuthenticated, NotBanned]

    def post(self, request):
        """Subscribe. Only takes effect if a confirmation could really be sent."""
        user = request.user
        if not settings.EMAIL_HOST:
            raise EmailUnavailable('Сповіщення на пошту ще не налаштовані.')

        if not user.email_notifications:
            try:
                send_mail(
                    'Сповіщення аукціону увімкнено',
                    'Тепер ми писатимемо сюди, коли твою ставку переб’ють.\n\n'
                    f'Вимкнути сповіщення можна в профілі: {settings.FRONTEND_URL}/profile',
                    None,
                    [user.email],
                )
            except Exception as e:  # smtplib and socket errors share no useful base class
                logger.error('Confirmation email failed: %s', type(e).__name__)
                raise EmailUnavailable()

            user.email_notifications = True
            user.save(update_fields=['email_notifications', 'updated_at'])

        return Response({'email': user.email})

    def delete(self, request):
        request.user.email_notifications = False
        request.user.save(update_fields=['email_notifications', 'updated_at'])
        return Response(status=204)
