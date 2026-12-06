from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from tg_bot.constants import CONST_LISTING_LIMIT, CONST_LISTING_OFFSET, LanguageChangeSource
from tg_bot.flow.word_edit_config import EDIT_WORD_FIELDS
from tg_bot.flow.common_flow import start_language_selection
from tg_bot.keyboards.words_kb import edit_word_kb, choose_edit_words_kb, get_edit_word_field_kb
from tg_bot.prompts.common import SUCCESS_UPDATED, EDIT_WORD_NEXT_ACTION, EDIT_WORD_SELECT_PROMPT, \
    EDIT_WORD_MODE_PROMPT, EDIT_WORD_FIELD_PROMPT
from tg_bot.prompts.word_card import build_word_card_caption
from tg_bot.services.api_words import get_word_by_id
from tg_bot.states.words import EditWord
from tg_bot.flow.words_flow import get_words_paginated_and_filtered, update_word_and_sync_state

edit_word_router = Router()

    
@edit_word_router.callback_query(F.data == 'choose_edit_words')
async def handle_choose_edit_words(call: CallbackQuery, state: FSMContext, token):
    """
    Хэндлер начинающий процесс редактирования слов — выбираем конкретное слово или выражение.
    Возвращает сообщение с просьбой выбрать слово для редактирования, и Inline Keyboard с перечнем
    слов для редактирования + кнопку "Назад" — для выхода из режима редактирования для возврата к списку слов.
    """
    
    print(f'\nVVVVVVV handle_choose_edit_words VVVVVVV')
    print(f'{call.message.message_id=}')
    
    data = await state.get_data()
    pagination_data = data.get('pagination_data')
    to_current_words = {'limit': CONST_LISTING_LIMIT, 'offset': CONST_LISTING_OFFSET}
    
    if pagination_data:
        to_current_words = pagination_data.get('to_current_words')
    
    # если данные о пагинации есть, пробуем получить соответствующие слова, иначе дефолтная пагинация
    limit, offset = to_current_words.get('limit'), to_current_words.get('offset')
    is_got, words_map = await get_words_paginated_and_filtered(token=token, state=state,
                                                               limit=limit, offset=offset)
    
    if is_got:
        buttons_data = []
        
        # собираем список кортежей: (слово, его id) для создания по этим данным клавиатуры с кнопками из слов
        for word_raw in words_map:
            buttons_data.append((word_raw['word'], word_raw['id']))
        
        await call.message.edit_text(text=EDIT_WORD_SELECT_PROMPT,
                                     reply_markup=await choose_edit_words_kb(buttons_data))
    else:
        await call.message.edit_text(f'handle_choose_edit_words: произошла ошибка')
    
    await call.answer()


@edit_word_router.callback_query(lambda new_callback: str(new_callback.data).startswith('edit_word_id='))
async def handle_edit_word(call: CallbackQuery, state: FSMContext, token: str):
    """
    Хэндлер продолжающий процесс редактирования выбранного слова или выражения,
    а именно отрабатывает callback в формате: 'edit_word_id=' + "id" слова, который отправляется после нажатия
    на выбранное слово из handle_choose_edit_words.
    Возвращает сообщение с просьбой выбрать поле для редактирования (слово, перевод, пример и т.д.),
    а так же соответствующие кнопки с названием полей, + кнопку "Назад" — к выбору слова для редактирования.
    """
    
    # Обнуляю состояние, т.к. если после редактирования ПОЛЯ нажата отмена, то ввод текста
    # на последующих сценариях будет обновлять то ПОЛЕ, откуда вышли кнопкой отмены
    await state.set_state(None)
    
    print(f'\nVVVVVVVVV Зашел в handle_edit_word call.data="{call.data}"  VVVVVVVVV')
    word_data = call.data.split('word_id=')[-1]
    print(f'{word_data=}')
    word_id = word_data.split('|word=')[0]
    word = word_data.split('|word=')[-1]
    
    print(f'{word_id=}')
    await state.update_data(word_id=word_id, word=word, flow_source=None)
    is_got, word_card = await get_word_by_id(word_id=word_id, token=token)
    
    if is_got:
        print('!')
        await state.update_data(word_card=word_card)
        await call.message.edit_text(EDIT_WORD_MODE_PROMPT.format(word_card=build_word_card_caption(word_card)),
                                     reply_markup=await edit_word_kb())
    
    else:
        error_msg = 'Ошибка handle_edit_word -> get_word_by_id: ' + word_card
        await call.message.edit_text(text=error_msg, reply_markup=await edit_word_kb())


@edit_word_router.callback_query(lambda new_callback: new_callback.data in (
    "edit_word", "edit_translation", "edit_example", "edit_source", "edit_part_of_speech", "edit_language"))
async def handle_word_field(call: CallbackQuery, state: FSMContext):
    """
    Хэндлер ловит callback от кнопок в разделе редактирования слова:
    Просмотр слов -> Редактировать -> "edit_word", "edit_translation", "edit_example", "edit_source",
    "edit_part_of_speech" или "edit_language".
    
    Включает соответствующее FSM, передает в state.update_data название текущего поля для работы с ним
    в обработчике process_field_input, а так же присылает сообщение с prompt в зависимости от поля
    и кнопку возврата к перечню полей, доступных для редактирования.
    """
    
    print(f'\n VVVVVVVV Зашел в edit --> handle_word_field VVVVVVVV Вызов "{call.data}" ')
    state_data = await state.get_data()
    word_id = state_data.get('word_id')
    word = state_data.get('word')
    print(f'{state_data=}')
    field_info = EDIT_WORD_FIELDS.get(call.data)

    if field_info:
        field = field_info.field
        print(f'test 1007 -- сохраняю в statedata {call.message.message_id=} '
              f'\nтекст сообщения от-> {call.message.text} <- и до')
        await state.update_data(field=field, msg_id=call.message.message_id)
        await state.set_state(field_info.state)
        
        if field == 'language':
            await state.update_data(flow_source=LanguageChangeSource.EDIT_WORD)
            await start_language_selection(call, state)
            return
        
        # получаю данные карточки слова из FSM
        word_card = state_data.get('word_card')
        await call.message.edit_text(
            text=EDIT_WORD_FIELD_PROMPT.format(
                field=field,
                word_card=build_word_card_caption(word_card, field) if word_card else "",
                field_prompt=field_info.prompt
            ),
            reply_markup=await get_edit_word_field_kb(word_id=word_id, word=word)
        )


async def is_edit_word_state(message: Message, state: FSMContext) -> bool:
    """Кастомный фильтр для хэндлера process_field_input
    определяет, соответствует ли текущее FSM состояниям,
    в которые переходит бот после нажатия на кнопку редактирования слова
    если да, то возвращает True, и хэндлер отрабатывает
    """
    
    print("|||| (фильтр) edit --> is_edit_word_state |||")
    return await state.get_state() in {
        EditWord.waiting_edit_word,
        EditWord.waiting_edit_translation,
        EditWord.waiting_edit_example,
        EditWord.waiting_edit_source,
        EditWord.waiting_edit_part_of_speech,
        EditWord.waiting_edit_language,  # убрал т.к. фильтр используется в process_field_input,
        # который ожидает текст, а EditWord.waiting_edit_language связан с callback
    }


@edit_word_router.message(is_edit_word_state, ~F.text.startswith('/'))
async def process_field_input(message: Message, state: FSMContext, token: str):
    """
    Обработчик полученных от пользователя данных, ранее запрошенных из handle_word_field для редактирования полей слова.
    Ожидает информацию для обновления данных в запрошенном поле, получает её, формирует словарь word_data в
    формате {"word_id": word_id, field_name: field_value}, и передает в функцию update_word из сервисного слоя,
    которая работает с API приложения MemoLexi, и делает запрос на изменение.
    Возвращает сообщение об успешном обновлении, либо инфо с текстом ошибки.
    """
    print(f"\n⚪VVVVVVVVVVVV (СОХРАНЕНИЕ ПОЛЯ СЛОВА) в process_field_input - message VVVVVVVVVVVV ")
    print(f'{message.message_id=}')
    
    state_data = await state.get_data()
    flow_source = state_data.get('flow_source')
    
    if flow_source == LanguageChangeSource.EDIT_WORD:
        print('> Ветка ввода текста вместо языка 2')
        print(1, message.text)
        await message.delete()
        print('удалил msg_id', message.message_id)
        await start_language_selection(message, state)
        return
    
    field_name = state_data.get('field')
    word_id = state_data.get('word_id')
    user_input = message.text
    word_data = {"word_id": word_id, field_name: user_input}
    print(f"данные для обновления: {word_data}\n")
    
    is_updated, service_msg, word_card = await update_word_and_sync_state(word_data=word_data, state=state, token=token)
    
    if is_updated:
        msg_id = state_data.get('msg_id')
        
        print(word_card)
        
        # блок редактирования старого сообщения (берется из заранее сохраненного id в FSM)
        await message.bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=msg_id,
            text=f'{SUCCESS_UPDATED}\n\n'
                 f'{build_word_card_caption(word_card)}\n\n'
                 f'{EDIT_WORD_NEXT_ACTION}',
            reply_markup=await edit_word_kb())
        await message.delete()
        
    else:
        await message.answer(service_msg)
    await state.set_state(None)
    