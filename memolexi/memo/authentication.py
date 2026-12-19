import secrets

from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication
from django.conf import settings
from rest_framework import exceptions


class BotAuthentication(BaseAuthentication):
    
    def authenticate(self, request):
        api_key = request.headers.get('X-API-Key')
        telegram_id = request.headers.get('X-Telegram-ID')

        if not api_key:
            return None

        if not secrets.compare_digest(api_key, settings.BOT_API_KEY):
            raise exceptions.AuthenticationFailed('Не верный bot API key')

        if not telegram_id:
            raise exceptions.AuthenticationFailed('Telegram ID - обязательное поле')

        try:
            user = get_user_model().objects.get(telegram_id=telegram_id)
        except get_user_model().DoesNotExist:
            raise exceptions.AuthenticationFailed('Telegram user не найден')

        return user, 'bot'
    