from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from tg_bot.constants import LanguageChangeSource
from tg_bot.flow.profile_edit_config import EDIT_PROFILE_FIELDS
from tg_bot.flow.common_flow import start_language_selection, edit_message_safe
from tg_bot.flow.profile_flow import update_user_data_and_sync_state
from tg_bot.keyboards.profile_kb import get_edit_profile_kb, get_back_to_edit_profile_kb
from tg_bot.prompts.common import EDIT_PROFILE_MODE_PROMPT, EDIT_PROFILE_FIELD_PROMPT, SUCCESS_UPDATED
from tg_bot.prompts.profile_card import build_profile_card_caption
from tg_bot.states.profile import EditProfile
from tg_bot.flow.common_flow import get_msg_id


edit_profile_router = Router()


@edit_profile_router.callback_query(F.data == "edit_profile")
async def handle_edit_profile(call: CallbackQuery, state: FSMContext):
    """Профиль -> Отработка кнопки Редактировать"""
    
    state_data = await state.get_data()
    profile_data = state_data.get('profile_data')
    print(f'\n⚪VVVVVVVVVVV edit_profile VVVVVVVVVV{state_data=}')
    
    await state.set_data({'profile_data': profile_data})
    print('profile_data --', profile_data)
    await state.set_state(None)
    await call.message.edit_text(
        text=EDIT_PROFILE_MODE_PROMPT.format(
            profile_card=build_profile_card_caption(profile_data)),
        reply_markup=await get_edit_profile_kb())


# универсальный хэндлер
@edit_profile_router.callback_query(
    lambda new_callback: new_callback.data in ('edit_username', 'edit_password',
                                               'edit_first_name', 'edit_email',
                                               'edit_main_language'))
async def edit_profile_field(call: CallbackQuery, state: FSMContext):
    """Основной хэндлер, ловит callback от кнопок в разделе редактирования профиля
    Профиль -> Редактирование -> 'edit_username', 'edit_password', 'edit_first_name', 'edit_email', 'edit_main_language'
    Включает соответствующее FSM, передает в state.update_data текущее поле для работы с ним в хэндлере-обработчике
    """
    print('⚪> edit_profile_field')
    field_info = EDIT_PROFILE_FIELDS.get(call.data)
    
    if field_info:
        field = field_info.field
        
        await state.update_data(field=field, msg_id=call.message.message_id)
        await state.set_state(field_info.state)
        
        if field == 'main_language':
            await state.update_data(flow_source=LanguageChangeSource.PROFILE)
            await start_language_selection(call, state)
            return
        
        state_data = await state.get_data()
        print(f"..{state_data=}\nУстановил {field_info.state}")
        
        await call.message.edit_text(
            text=EDIT_PROFILE_FIELD_PROMPT.format(
                field=field,
                profile_card=build_profile_card_caption(
                    profile_data=state_data.get('profile_data'),
                    highlight_field=field),
                field_prompt=f'{field_info.prompt}'),
            reply_markup=await get_back_to_edit_profile_kb())


async def is_edit_profile_state(message: Message, state: FSMContext) -> bool:
    """Кастомный фильтр для хэндлера process_field_input определяет, соответствует ли текущее FSM состояниям,
    в которые переходит бот после нажатия на кнопку редактирования если да, то возвращает True, и хэндлер отрабатывает.
    """
    
    print("\n||| (фильтр)  is_edit_profile_state |||", end='')
    print(await state.get_state() in {
        EditProfile.username.state,
        EditProfile.password.state,
        EditProfile.first_name.state,
        EditProfile.email.state,
        EditProfile.main_language.state,
    })
    return await state.get_state() in {
        EditProfile.username.state,
        EditProfile.password.state,
        EditProfile.first_name.state,
        EditProfile.email.state,
        EditProfile.main_language.state,
    }


@edit_profile_router.message(F.text, is_edit_profile_state, ~F.text.startswith('/'))
# Дописать фильтр обработчик состояний
async def process_field_input(message: Message, state: FSMContext):
    """Обработка полученных от пользователя данных по редактированию профиля"""
    
    # Возможно стоит добавить кнопку юзернейм из телеграма если он != текущему
    # Так же надо добавить нормальное добавление пароля, не как текст
    
    print(f"\n⚪VVVVVVVVVVVV process_field_input VVVVVVVVVVVVV ")
    state_data = await state.get_data()
    field_name = state_data.get('field')
    flow_source = state_data.get('flow_source')
    field_value = message.text
    
    if flow_source == LanguageChangeSource.PROFILE:
        print('> Ветка ввода текста вместо языка 3')
        print(1, message.text)
        await message.delete()
        print('удалил msg_id', message.message_id)
        await start_language_selection(message, state)
        return
    
    user_data = {"telegram_id": message.from_user.id, field_name: field_value}
    print(f"данные для обновления: {user_data}\n")
    
    is_updated, profile_data_or_error = await update_user_data_and_sync_state(user_data, field_name, state)
    
    if is_updated:
        profile_data = profile_data_or_error
        # TODO: в handle_save_language есть похожий блок
        await edit_message_safe(bot=message.bot, chat_id=message.chat.id,
                                message_id=get_msg_id(message, state_data),
                                text=f'{SUCCESS_UPDATED}\n\n'
                                     f'{EDIT_PROFILE_MODE_PROMPT.format(
                                         profile_card=build_profile_card_caption(profile_data))}',
                                reply_markup=await get_edit_profile_kb())
        await message.delete()
    else:
        error_message = profile_data_or_error
        await message.answer(error_message)
    await state.set_state(None)
