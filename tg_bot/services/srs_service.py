from aiogram.fsm.context import FSMContext

from tg_bot.constants import CONST_LANGUAGE_CODE, LanguageChangeSource
from tg_bot.keyboards.words_kb import get_srs_start_kb
from tg_bot.services.api_users import get_current_language
from tg_bot.services.api_words import get_srs_list
from tg_bot.flow.words_flow import get_words_paginated_and_filtered
from aiogram.types import Message, CallbackQuery


async def refresh_srs_words(state: FSMContext, token: str, language_code: str) -> tuple[bool, bool | None]:
    """Сервисная функция обновляет список слов для SRS с учётом актуального языка пользователя.
    Если слов для повторения нет, функция запрашивает данные с API - есть ли вообще слова на этом языке.
    
    :param token:
    :param state:
    :param language_code: - код языка добавляемый в параметры фильтрации для поиска слов по языку
    :return:
    (True, True) - если список подготовлен;
    (False, True) - списка нет т.к. слова изучены;
    (False, False) - списка нет т.к. нет ни одного слова на этом языке
    """
    # TODO: условия несколько запутанно прописаны - рефактор нужен
    
    print('\n+++++++ (SERVICE) refresh_srs_words ++++++++')
    # обращаюсь к API за списком SRS
    is_got, srs_words = await get_srs_list(token)
    
    # список srs_words получен и он не пуст
    if is_got and srs_words:
        print(f'{srs_words=}')
        await state.update_data(srs_words=srs_words)
        return True, True  # True, None исправил на True, True
    
    # список пуст: закончились слова из srs или слов вообще нет
    else:
        # ТУТ БЕРУ language_code и прописываю его в press_filter_button_info для добавления в FSM
        press_filter_button_info = {'filter_by_language': {language_code}}
        await state.update_data(press_filter_button_info=press_filter_button_info)
        # смотрим есть ли слова на этом языке в принципе languages
        
        is_got, words_map = await get_words_paginated_and_filtered(token, state)
        
        # если "все изучаемые слова были разобраны"
        if is_got and words_map:
            print('все изучаемые слова были разобраны')
            return False, True
        
        # нет слов на этом языке вообще
        else:
            print('нет слов на этом языке вообще')
            return False, False


async def send_or_edit_message(event: Message | CallbackQuery, text: str, reply_markup=None):
    """
    Функция, работающая с входящими event, изменяющая или отправляющая сообщения в зависимости от типа event. Вызывается
    в begin_srs_session и призвана не загромождать код лишними проверками.
    
    Если типа event: Message, значит это команда /srs, следовательно, надо написать новое сообщение.
    Иначе же event: CallbackQuery (случай когда пользователь сменил язык) и первоначальное сообщение было уже прислано,
    поэтому сообщение корректируется, а не присылается новое.
    """
    
    if isinstance(event, CallbackQuery):
        await event.message.edit_text(text=text, reply_markup=reply_markup)
    else:
        await event.answer(text=text, reply_markup=reply_markup)


async def begin_srs_session(event: Message | CallbackQuery, state: FSMContext, token: str):
    """
    Функция обрабатывающая event: Message | CallbackQuery, куда вынесена логика получения текущего языка
    (get_current_language), обновления списка слов по текущему языку (refresh_srs_words), и ряд условий для проверки:
    'список получен и он не пуст', 'все изучаемые слова были разобраны?', 'нет слов на этом языке вообще'.
    На каждый сценарий подготовлен свой текст.
    """
    
    print('\nVVVVVV (SRS) begin_srs_session VVVVVVV')
    await state.update_data(flow_source=LanguageChangeSource.SRS)
    # TODO: добавить проверку наличия в FSM
    is_got, language_code, language = await get_current_language(event.from_user.id)
    print(is_got, language_code, language)
    
    if not is_got:
        language_code = CONST_LANGUAGE_CODE
    
    # обновляю список слов для srs - хранится временно в FSM
    is_refresh, is_words_this_language = await refresh_srs_words(token=token, state=state, language_code=language_code)
    
    # список получен и он не пуст
    # TODO: текст вынести в prompts или prompt_generator func
    if is_refresh:
        prompt = ('🦉 Режим Интервального Повторения.\nОцените знание по пятибалльной шкале, где:\n1 -- '
                  '"не помню вообще"\n5 -- "запомнил очень хорошо"') + \
                 f'\n\n(текущий язык - {language if is_got else 'хм.. проверьте настройки профиля!'} )'
        await send_or_edit_message(event, text=prompt, reply_markup=await get_srs_start_kb())
    
    # если "все изучаемые слова были разобраны"
    elif is_words_this_language:
        prompt = 'Похоже вы очень усердно занимались - все изучаемые слова были разобраны, ' \
                 'не пора ли добавлять новые? ;)\n- для добавления слова нажмите на команду /add_word' \
                 '\n- для просмотра полного списка слов нажмите на команду /view_words'
        await send_or_edit_message(event, text=prompt, reply_markup=await get_srs_start_kb(show_start_button=False))
    
    # нет слов на этом языке вообще
    else:
        prompt = (f'На языке {language} у тебя пока нет ни одного слова. Может, пора добавить? 😉 '
                  f'Для добавления нового слова нажмите на команду /add_word')
        await send_or_edit_message(event, text=prompt, reply_markup=await get_srs_start_kb(show_start_button=False))
