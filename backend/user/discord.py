"""Linking a Discord account through OAuth, so nobody has to copy an ID by hand."""
import logging
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.core import signing
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.user.permissions import NotBanned

logger = logging.getLogger(__name__)

API = 'https://discord.com/api/v10'
STATE_SALT = 'discord-connect'
STATE_MAX_AGE = 600  # seconds the user has to approve the request
TIMEOUT = 10

WELCOME = 'Discord підключено! Сюди надходитимуть сповіщення, коли твою ставку переб’ють.'


class DiscordUnavailable(APIException):
    status_code = 503
    default_detail = 'Discord зараз недоступний. Спробуйте пізніше.'


def redirect_uri():
    # must match a redirect in the Discord Developer Portal exactly
    return f'{settings.FRONTEND_URL}/discord/callback'


def fetch_discord_account(code):
    """Trade the one-time code for (discord_id, access_token)."""
    try:
        token = requests.post(f'{API}/oauth2/token', timeout=TIMEOUT, data={
            'client_id': settings.DISCORD_CLIENT_ID,
            'client_secret': settings.DISCORD_CLIENT_SECRET,
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': redirect_uri(),
        })
        if not token.ok:
            logger.warning('Discord token exchange failed: %s', token.status_code)
            raise ValidationError({'detail': 'Discord не підтвердив підключення. Спробуйте ще раз.'})
        access_token = token.json()['access_token']

        me = requests.get(
            f'{API}/users/@me', timeout=TIMEOUT,
            headers={'Authorization': f'Bearer {access_token}'},
        )
        me.raise_for_status()
        return me.json()['id'], access_token
    except (requests.RequestException, KeyError) as e:
        logger.error('Discord account lookup failed: %s', type(e).__name__)
        raise DiscordUnavailable()


def join_server(discord_id, access_token):
    """A bot can normally only message people it shares a server with."""
    if not settings.DISCORD_GUILD_ID:
        return
    try:
        r = requests.put(
            f'{API}/guilds/{settings.DISCORD_GUILD_ID}/members/{discord_id}', timeout=TIMEOUT,
            headers={'Authorization': f'Bot {settings.DISCORD_BOT_TOKEN}'},
            json={'access_token': access_token},
        )
        if not r.ok:
            logger.warning('Could not add user to the Discord server: %s', r.status_code)
    except requests.RequestException as e:
        logger.error('Could not add user to the Discord server: %s', type(e).__name__)


def send_welcome(discord_id):
    try:
        r = requests.post(
            f'{settings.DISCORD_BOT_URL}/notify', timeout=TIMEOUT,
            json={'discord_id': discord_id, 'message': WELCOME},
        )
        return r.ok and r.json().get('status') == 'ok'
    except (requests.RequestException, ValueError) as e:
        logger.error('Discord welcome message failed: %s', type(e).__name__)
        return False


class DiscordConnectView(APIView):
    permission_classes = [IsAuthenticated, NotBanned]

    def get(self, request):
        """Address of the Discord approval page."""
        if not (settings.DISCORD_CLIENT_ID and settings.DISCORD_CLIENT_SECRET):
            raise DiscordUnavailable('Підключення Discord ще не налаштоване.')

        query = urlencode({
            'client_id': settings.DISCORD_CLIENT_ID,
            'response_type': 'code',
            'redirect_uri': redirect_uri(),
            'scope': 'identify guilds.join' if settings.DISCORD_GUILD_ID else 'identify',
            'state': signing.dumps(request.user.id, salt=STATE_SALT),
        })
        return Response({'url': f'https://discord.com/oauth2/authorize?{query}'})

    def post(self, request):
        """Finish linking with the code Discord sent back."""
        # state ties the approval to the person who started it, so a link crafted
        # by someone else can't attach the wrong Discord account
        try:
            user_id = signing.loads(
                str(request.data.get('state', '')), salt=STATE_SALT, max_age=STATE_MAX_AGE
            )
        except signing.BadSignature:
            user_id = None
        code = request.data.get('code')
        if user_id != request.user.id or not isinstance(code, str) or not code:
            raise ValidationError({'detail': 'Посилання застаріло. Спробуйте підключити Discord ще раз.'})

        discord_id, access_token = fetch_discord_account(code)
        join_server(discord_id, access_token)

        request.user.discord_id = discord_id
        request.user.save(update_fields=['discord_id', 'updated_at'])

        return Response({'discord_id': discord_id, 'message_sent': send_welcome(discord_id)})

    def delete(self, request):
        request.user.discord_id = None
        request.user.save(update_fields=['discord_id', 'updated_at'])
        return Response(status=204)
