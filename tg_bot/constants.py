from enum import Enum
from dataclasses import dataclass


CONST_LISTING_LIMIT = 8
CONST_LISTING_OFFSET = 0

CONST_LANGUAGE_CODE = 'en'


class LanguageChangeSource(str, Enum):
    ADD_WORD = 'add_word'
    EDIT_WORD = 'edit_word'
    FILTER_WORD = 'filter_words'
    SRS = 'srs'
    PROFILE = 'profile'
    
    
@dataclass(frozen=True)
class LanguageUI:
    code: str
    name: str
    name_native: str
    flag_emoji: str


# TODO: пересмотреть функцию get_languages_list -- нужно ли получать список по API
# TODO: Скопировал в memolexi/common/constants.py -- подумать как сделать один источник истины
LANGUAGES = [
    LanguageUI(code="en", name='English', name_native="English", flag_emoji="🇺🇸"),
    LanguageUI(code="es", name='Spanish', name_native="Español", flag_emoji="🇪🇸"),
    LanguageUI(code="fr", name='French', name_native="Français", flag_emoji="🇫🇷"),
    LanguageUI(code="de", name='German', name_native="Deutsch", flag_emoji="🇩🇪"),
    LanguageUI(code="it", name='Italian', name_native="Italiano", flag_emoji="🇮🇹"),
]

LANGUAGE_BY_CODE = {
    lang.code: {
        "code": lang.code,
        "name": lang.name,
        "name_native": lang.name_native,
        "flag_emoji": lang.flag_emoji,
    }
    for lang in LANGUAGES
}
