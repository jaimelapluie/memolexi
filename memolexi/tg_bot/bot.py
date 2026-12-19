from aiogram import Bot
from aiogram.client.default import DefaultBotProperties

from tg_bot.config import BOT_TOKEN

bot_instance = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties()
)
