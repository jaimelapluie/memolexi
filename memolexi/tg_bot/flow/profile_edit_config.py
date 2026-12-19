from dataclasses import dataclass
from aiogram.fsm.state import State

from tg_bot.states.profile import EditProfile
from tg_bot.states.words import EditWord


@dataclass(frozen=True)
class EditProfileField:
    field: str
    state: State
    prompt: str


# метаданные сценария редактирования слова
EDIT_PROFILE_FIELDS = {
    'edit_username': EditProfileField(
        field='username',
        state=EditProfile.username,
        prompt='Введи новый username:'
    ),
    'edit_password': EditProfileField(
        field='password',
        state=EditProfile.password,
        prompt='Введи новый password:'
    ),
    'edit_first_name': EditProfileField(
        field='first_name',
        state=EditProfile.first_name,
        prompt='Введите новое first_name (имя):'
    ),
    'edit_email': EditProfileField(
        field='email',
        state=EditProfile.email,
        prompt='Введите новый email:'
    ),
    'edit_main_language': EditProfileField(
        field='main_language',
        state=EditProfile.main_language,
        prompt='Выберите желаемый язык:'
    ),
}
