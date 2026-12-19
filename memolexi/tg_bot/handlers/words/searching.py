from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from aiogram.filters import Command, StateFilter
from tg_bot.handlers.words.listing import make_listing_caption
from tg_bot.flow.words_flow import get_words_paginated_and_filtered
from tg_bot.keyboards.words_kb import get_filter_word_kb, listing_words_kb

search_word_router = Router()


@search_word_router.message(Command('search'))
async def handle_start_search_words(message: Message, state: FSMContext):
    """Хэндлер начинающий сценарий поиска слова"""
    print('\n..VVVVV handle_search_words VVVVVV')
    await state.set_state(None)
    await message.answer(
        text='🔎 Поиск: пришлите фрагмент слова/выражения.\n\n Например, чтобы найти в словаре слово '
             '"Incomprehensibilities", пришлите его предполагаемое начало - "incompr", середину - "prehens", или конец '
             '- "bilities".\n\nТак же, для более точного поиска слов, можно (но не обязательно) воспользоваться '
             'фильтрами по кнопкам ниже.',
        reply_markup=await get_filter_word_kb(state))


@search_word_router.message(StateFilter(None), ~F.text.startswith('/'))
async def handle_process_search_words(message: Message, state: FSMContext, token: str):
    """Перехватывает сообщения и отвечает тут же, но только если state=None или
    это не команда начинающаяся на /"""
    print(f"! search_echo: {message.text}")
    await message.answer(text=f'Ищу...')
    
    state_data = await state.get_data()
    
    press_filter_button_info = state_data.get('press_filter_button_info') or {}
    press_filter_button_info['filter_by_word_contains'] = message.text
    
    await state.update_data(press_filter_button_info=press_filter_button_info)
    
    state_data = await state.get_data()
    print(f'{state_data=}')
    is_got, words_map = await get_words_paginated_and_filtered(token=token, state=state)
    if is_got:
        await message.answer(text=await make_listing_caption(words_map),
                             disable_web_page_preview=True,
                             reply_markup=await listing_words_kb(state))
    else:
        error_data = words_map
        await message.answer(text=f'handle_view_words получить слова не удалось: {error_data}')
    await state.set_state(None)
