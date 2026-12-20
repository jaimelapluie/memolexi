from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.chat_action import ChatActionSender
import asyncio

from tg_bot.bot import bot_instance
from tg_bot.keyboards.profile_kb import get_edit_delete_profile_kb
from tg_bot.services.api_users import get_token, get_profile_by_telegram_id, api_delete_profile, get_existing_token
from tg_bot.states.profile import AuthStates, DeleteProfile

delete_profile_router = Router()


@delete_profile_router.callback_query(F.data == "delete_profile")
async def delete_profile(call: CallbackQuery, state: FSMContext):
    """Профиль -> Отработка кнопки Удалить"""
    
    print('\nОтрабатывает delete_profile')
    await state.clear()
    await state.set_state(DeleteProfile.delete_mode)
    await call.message.edit_text(
        text='Вы действительно хотите удалить профиль?\n\nОСТОРОЖНО! Профиль будет удалён со всеми сохраненными '
             'словами!! Рекомендую сохранить все накопленные слова в файл: воспользуйтесь командой /download_words\n\n'
             'Если вы действительно хотите удалить профиль со всеми словами, введите текст '
             '"Удалить профиль и все слова".')
    

@delete_profile_router.message(DeleteProfile.delete_mode, F.text.lower() == 'удалить профиль и все слова')
async def handler_confirm_delete(message: Message, state: FSMContext):
    
    print('\nhandler_confirm_delete')
    print(F.data.lower())
    print(F.data)
    
    async with ChatActionSender.typing(bot=bot_instance, chat_id=message.chat.id):
        await asyncio.sleep(2.5)
        await message.answer('Минуточку, проверяю данные...')
        await asyncio.sleep(1.5)
        
    telegram_id = message.from_user.id

    # запрос токена из локальной БД
    is_token_exists, access_token = await get_existing_token(telegram_id)
    print("получил от get_existing_token(telegram_id) token=", access_token)

    # TODO: добавить подтверждение удаления
    if is_token_exists:
        is_deleted, response = await api_delete_profile(access_token)
        if is_deleted:
            await message.answer(f"Профиль успешно удалён.", reply_markup=None)
        else:
            await message.answer(f"Что-то пошло не так. {response}", reply_markup=None)

    else:
        # токена нету, запрашиваю пароль
        await message.answer('Пожалуйста, введите пароль для подтверждения удаления профиля')
        await state.set_state(AuthStates.waiting_for_password)
