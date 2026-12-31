from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command

from tg_bot.flow.profile_flow import get_profile_and_sync_state
from tg_bot.keyboards.profile_kb import get_edit_delete_profile_kb
from tg_bot.prompts.common import PROFILE_CHECKING
from tg_bot.prompts.profile_card import build_profile_card_caption
import logging


info_profile_router = Router()
logger = logging.getLogger(__name__)


# TODO: есть функция send_or_edit_message /tg_bot/services/srs_service.py - унифицировать
async def message_sender(
    event: Message | CallbackQuery,
    text='profile_checking -> message_sender: нет текста',
    reply_markup=None
):
    print(f"\nРаботает message_sender {event}")
    
    if isinstance(event, Message):
        print('A')
        await event.answer(text=text, reply_markup=reply_markup)
    elif isinstance(event, CallbackQuery):
        print('B')
        await event.message.edit_text(text=text, reply_markup=reply_markup)


@info_profile_router.callback_query(F.data == "back_to_profile")
async def start_profile_checking(event: Message | CallbackQuery, state: FSMContext):
    """Функция показывает профиль пользователя, может вызываться из мест"""
    print("\n⚪Работает start_profile_checking")
    
    is_exists, profile_data = await get_profile_and_sync_state(event.from_user.id, state)
    if is_exists:
        caption = (f'{PROFILE_CHECKING}\n\n'
                   f'{build_profile_card_caption(profile_data)}')
        keyboard = await get_edit_delete_profile_kb()
    else:
        error_msg = profile_data['error_msg']
        caption = (f"Ошибка: {error_msg}. "
                   f"Чтобы посмотреть профиль, сначала его надо зарегистрировать. "
                   f"Введи команду: \n/start_questionnaire")
        keyboard = None
    
    await message_sender(event=event, text=caption, reply_markup=keyboard)


@info_profile_router.message(Command("profile"))
async def profile_checking(message: Message, state: FSMContext):
    """Информация о профиле + 2 кнопки: редактировать и удалить"""
    
    print("\n⚪Работает profile_checking")
    logger.info(msg="⚪profile_checking")
    await state.clear()
    await start_profile_checking(message, state)
    