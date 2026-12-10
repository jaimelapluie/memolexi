from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from tg_bot.constants import LanguageChangeSource
from tg_bot.flow.common_flow import start_language_selection
from tg_bot.keyboards.words_kb import get_srs_process_kb
from tg_bot.services.srs_service import begin_srs_session
from tg_bot.flow.words_flow import SRSService
from tg_bot.states.words import SrsProcess

srs_router = Router()


@srs_router.message(Command('srs'))
@srs_router.callback_query(F.data == 'back_to_srs')
async def handle_srs_command(event: Message | CallbackQuery, state: FSMContext, token: str):
    """Точка входа #1 в сценарий интервального повторения слов по команде /srs.
    Ключевую роль на подготовку списка слов играет сервисная функция begin_srs_session"""
    
    print('\nVVVVVVVV (/SRS) handle_srs_command VVVVVVV')
    await state.clear()
    await state.set_state(SrsProcess.srs_process)
    msg_id = event.message.message_id - 1 if isinstance(event, CallbackQuery) else event.message_id
    await state.update_data(msg_id=msg_id, flow_source=LanguageChangeSource.SRS)
    await begin_srs_session(event, state, token)
    

# TODO: обрабатывает отмену из разных сценариев - вынести в общий уровень
@srs_router.callback_query(F.data == 'cancel_all')
async def handle_srs_stop(call: CallbackQuery, state: FSMContext):
    """Хэндлер обработки сброса режима Интервального повторения: удаляет предыдущее сообщение и сбрасывает состояние."""
    print('\nЗашел в handle_srs_stop. Сбросил состояние и удалил сообщение')
    await call.message.delete()
    await state.clear()
    

@srs_router.message(F.text, ~F.text.startswith('/'), StateFilter(SrsProcess.srs_process))
async def handle_srs_lang_text(message: Message, state: FSMContext):
    print('\n>> handle_srs_lang_text Перехватывает текст в сценарии SRS')
    await message.delete()
    await start_language_selection(message, state)


@srs_router.callback_query(lambda new_callback:
                           (new_callback.data == 'srs_start') or str(new_callback.data).startswith('srs_grade='))
async def handle_srs_process(call: CallbackQuery, state: FSMContext, token: str):
    """Хэндлер обработки непосредственного показа слов, отобранных по текущему языку и полученному через API.
    
    Попадаем сюда после нажатия кнопки "Начать!" (кнопка появится только если реально есть слова, иначе сообщение,
    что слов нет без кнопки) или нажатия на оценку (1-5) легкости запоминания демонстрируемого слова.
    Сопровождается сообщением о работе режима интервального повторения, в качестве интерактива прогресс выполнения слов
    отмечается эмодзи: 🌕 - для отвеченных и 🌚 - для ожидающих в очереди.
    
    Хэндлер при первом нажатии формирует два списка:
    srs_words - со словами для повторения полученными через state FSM и srs_revision - пустой, заполняемый словарями
    {id слов и quality}. По ходу повторения из srs_words извлекаются слова, а в srs_revision добавляются ответы.
    
    По опустошению srs_words, хэндлер обращается к сервисному методу commit_revision класса SRSService.
    Которая принимает revision_list=srs_revision, направляет через API и возвращает ответ об успешной или неуспешной
    записи результатов повторения в БД.
    
    После получения ответа, формируется ответ пользователю: статистика с результатами либо сообщение об ошибке.
    
    # TODO: ответ пользователю вынести в отдельную функцию?
    """
    
    print(f'\nVVVVVVV handle_srs_process VVVVVVV {call.data}')
    # в этом блоке в структуру данных last_revision в составе srs_revision добавляется оценка от пользователя
    if str(call.data).startswith('srs_grade='):
        state_data = await state.get_data()
        quality = call.data.split('=')[-1]  # достаю оценку слова из callback
        
        # извлекаю структуру хранящую оценки пользователей srs_revision
        srs_revision: list = state_data.get('srs_revision')
        last_revision: dict = srs_revision[-1]  # беру последний элемент (там 'quality': None)
        print(f'{srs_revision=}')
        print(f'{last_revision=}')
        
        # извлекаю одно слово
        last_revision['quality'] = int(quality)  # присваиваю оценку от юзера (изменяю элемент в общ srs_revision)
        print(f'{srs_revision=}')
        
        # обновляю словарь FSM новым списком слов (за вычетом извлеченного)
        await state.update_data(srs_revision=srs_revision)
    
    # в этом блоке извлекается очередное слово из списка srs_words, создается элемент со словом и 'quality': None
    state_data = await state.get_data()
    srs_words: list = state_data.get('srs_words')
    srs_revision: list = state_data.get('srs_revision', list())
    print(f"{srs_words=}")
    
    # если в списке слов есть хоть одно слово
    if srs_words:
        word: dict = srs_words.pop()  # извлекаю одно слово
        srs_revision.append({
            'id': word.get('id'),
            'quality': None
        })  # создаю запись с id словом и оценкой
        
        # обновляю словарь FSM новым списком слов (за вычетом извлеченного)
        await state.update_data(srs_words=srs_words, srs_revision=srs_revision)

        # await call.message.edit_text(text=f'{word}', reply_markup=await get_srs_process_kb())
        title = '🦉 Режим Интервального Повторения:\n'
        progress = '🌕' * (len(srs_revision)-1) + '🌚' * (len(srs_words)+1) + '\n'
        
        await call.message.delete()  # TODO: эксперимент с блюром сообщений
        await call.message.answer(text=f'{title}{format_srs_word(word)}\n\n{progress}',
                                  parse_mode='MarkdownV2', reply_markup=await get_srs_process_kb())

    else:
        print(type(srs_revision), srs_revision)
        if srs_revision:
            is_got, response = await SRSService.commit_revision(revision_list=srs_revision, token=token)
            if is_got:
                grades = [int(item['quality']) for item in srs_revision]
                print(f'{grades}')
                prompt_5 = (f"Отлично, {grades.count(5)} слов{'о' if grades.count(5) == 1 else 'а'} "
                            f"запомнилось надолго!") if 5 in grades else ''
                prompt_4 = '' if prompt_5 else \
                    (f"Хорошо, как минимум {grades.count(4)} слов{'о' if grades.count(4) == 1 else 'а'} "
                     f"запомнилось уверенно!") if 4 in grades else ''
                prompt_3 = '' if any((prompt_4, prompt_5)) else \
                    (f"Ну что ж, {grades.count(3)} слов{'о' if grades.count(3) == 1 else 'а'} запомнилось нормально, "
                     f"ещё несколько повторений, и будет гораздо увереннее!") if 3 in grades else ''
                prompt_2 = '' if any((prompt_3, prompt_4, prompt_5)) else \
                    (f'Есть над чем поработать, воспринимай это как мотивацию для более усердных '
                     f'занятий!') if 2 in grades else ''
                prompt_1 = '' if (
                    any((prompt_2, prompt_3, prompt_4, prompt_5))) else 'Хмм, назовём это точкой начала роста.'
                prompt = (prompt_5 + prompt_4 + prompt_3 + prompt_2 + prompt_1 +
                          f'\n\nНебольшая статистика:')
                print(f'{prompt=}')
                
                for i in range(5, 0, -1):
                    prompt += f'\nоценок "{i}" — {grades.count(i)}' if grades.count(i) else ''
                prompt += f'\n\nВсего слов было повторено: {len(grades)}.'

            else:
                prompt = 'Ошибка сохранения оценок в базе данных.'
        else:
            prompt = 'handle_srs_process. Ошибка.'
        await call.message.edit_text(text=f'{prompt or 'Нет текста'}')  # завершение повторения
        await state.clear()


def format_srs_word(word: dict) -> str:
    """
    Формирует сообщение для SRS с использованием spoiler
    """
    word_title = escape_md_v2(word.get("word", ""))
    # word_title = word.get("word", "")

    translation = escape_md_v2(word.get("translation"))
    example = escape_md_v2(word.get("example"))
    source = escape_md_v2(word.get("source"))

    hidden_parts = []

    if translation:
        hidden_parts.append(translation)

    if example:
        hidden_parts.append(example)

    if source:
        hidden_parts.append(f"Источник: {source}")

    hidden_text = "\n".join(hidden_parts)
    
    res = (
        f"{word_title}\n\n"
        f"||{hidden_text}||"
    )
    print(res)
    return res


def escape_md_v2(text: str) -> str:
    """
    Экранирует текст для Telegram MarkdownV2
    """
    escape_chars = r'\_*[]()~`>#+-=|.{}!'
    if text:
        return ''.join(
            f'{char}' if char not in escape_chars else ''
            for char in text
        )
    