from dataclasses import dataclass
from aiogram.fsm.state import State

from tg_bot.states.words import EditWord


@dataclass(frozen=True)
class EditWordField:
    field: str
    state: State
    prompt: str


# метаданные сценария редактирования слова
EDIT_WORD_FIELDS: dict[str, EditWordField] = {
    'edit_word': EditWordField(
        field='word',
        state=EditWord.waiting_edit_word,
        prompt='Откорректируйте значение слова или выражения:'
    ),
    'edit_translation': EditWordField(
        field='translation',
        state=EditWord.waiting_edit_translation,
        prompt='Укажите новый перевод:'
    ),
    'edit_example': EditWordField(
        field='example',
        state=EditWord.waiting_edit_example,
        prompt='Укажите пример использования:'
    ),
    'edit_source': EditWordField(
        field='source',
        state=EditWord.waiting_edit_source,
        prompt='Укажите источник:'
    ),
    'edit_part_of_speech': EditWordField(
        field='part_of_speech',
        state=EditWord.waiting_edit_part_of_speech,
        prompt='Откорректируйте часть речи:'
    ),
    'edit_language': EditWordField(
        field='language',
        state=EditWord.waiting_edit_language,
        prompt='Укажите корректный язык слова:'
    ),
}
