import re
from common.constants import LANGUAGES_CODES, LANGUAGE_BY_CODE
from io import BytesIO
from pathlib import Path


class WordImportService:
    """
    Множественное добавление слов из разных источников.
    
    Метод import_words - входная точка в фабрику импорта, он извлекает текст, читает файл, подготавливает сырой текст.
    Далее методы извлекают язык из текста (первая или последняя строка в формате "en-ru", "en_ru" или "en ru")
    если указан или - использует язык профиля.
    Вычисляется паттерн. Метод ищет закономерности присущие тому или иному источнику. Например, если слова скопированы
    из заметок Obsidian, то они будут записаны как 'слово = перевод (пример)', а если из словаря в Revesro, то слово,
    перевод и пример будут идти на каждой отдельной строке с переносом строки.
    
    Каждый тип паттерна обрабатывается своим парсером. Парсер перебирает строки подготовленного текста и проводит
    локальную валидацию присущую для каждого из паттернов, не опознанные строки отправляются в список с браком,
    а нормальные формируют основу для карточки - словарь с извлеченными данными.

    Парсер возвращает карты слов и список бракованных строк. Полученные карты слов используются для создания
    нормализованных карточек слов (язык слов устанавливается тот, который был определен см. выше).

    В итоге import_words возвращают карточки слов, бракованные строки и оповещение в случае ошибок при выборе языка,
    если паттерн кода в тексте есть, но сам код языка не существует в списке поддерживаемых языков.
    """
    DEFAULT_FILE_PATH = r"J:\Obsidian_notes\jaime\English\Vocab_Memolexi.md"
    
    def __init__(self, user_language: dict):
        self.user_language = user_language
        
    @staticmethod
    def _extract_language_code(initial_cards_list: list):
        """Извлекает языковую пару из текста или из профиля пользователя"""
        if not initial_cards_list:
            return None, initial_cards_list
        
        pattern = r'\b([a-zA-Z]{2})[\s_-]+([a-zA-Z]{2})\b'
        
        for i in (0, -1):
            if len(len_line := initial_cards_list[i].strip()) != 5:  # т.к. код "en ru" 5 символов
                continue
            potential_code = len_line
            match = re.search(pattern, potential_code)
            if match:
                language_code = f"{match.group(1).lower()}"
                initial_cards_list.pop(i)
                return language_code, initial_cards_list
            
        return None, initial_cards_list
        
    @staticmethod
    def _read_from_file(file: BytesIO):
        file_extension = Path(file.name).suffix.lower()
        file.seek(0)
        
        try:
            if file_extension in {".txt", ".md", ""}:
                return file.read().decode('utf-8')
            
            if file_extension == ".xlsx":
                # import openpyxl
                # from openpyxl.utils.exceptions import InvalidFileException
                # wb = openpyxl.load_workbook(file, data_only=True)
                # rows = []
                # for sheet in wb.worksheets:
                #     for row in sheet.iter_rows(values_only=True):
                #         line = "\t".join("" if v is None else str(v) for v in row)
                #         if line.strip():
                #             rows.append(line)
                # return "\n".join(rows)
                pass
    
            if file_extension == ".docx":
                import Docx
                # doc = docx.Document(file)
                # return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
                pass
            
            raise ValueError(f"Неподдерживаемый формат файла: {file_extension}")
        
        except UnicodeDecodeError as e:
            print(f"Ошибка декодирования UTF-8: {e}")
        # except (InvalidFileException, PackageNotFoundError, zipfile.BadZipFile) as e:
        #     print(f"Повреждённый или некорректный архив документа: {e}")
        except (ValueError, TypeError, OSError) as e:
            print(f"Ошибка чтения файла: {e}")
            raise ValueError(f"Ошибка чтения файла: {e}")
    
    @staticmethod
    def _read_by_link(file_path):
        try:
            with open(file=file_path, mode='r', encoding='utf-8') as file:
                return file.read()
        except FileNotFoundError:
            raise FileNotFoundError(f"Файл не найден: {file_path}")
    
    @staticmethod
    def _is_reverso_friendly(word):
        """Слово пригодно для поиска в Reverso: непустое, ≤3 слов, без '/'."""
        if not isinstance(word, str) or not word.strip():
            return False
        return '/' not in word and len(word.split()) <= 3
    
    def _build_reverso_url(self, word, language_name: str = None):
        if not language_name or not self._is_reverso_friendly(word):
            return None
        return fr'https://context.reverso.net/translation/{language_name.lower()}-russian/{'+'.join(word.split())}'
    
    def _build_card(self, word, translation, example, language):
        return {
            'word': word,
            'translation': translation,
            'example': example,
            'source': None,
            'reverso_url': self._build_reverso_url(word, language_name=language.get('name')),
            'language_code': language.get('code')
        }
    
    @staticmethod
    def _parse_obsidian(initial_cards_list: list[str]):
        raw_word_cards_list, broken_word_cards_list = [], []
        
        for card in initial_cards_list:
            if '=' not in card:
                broken_word_cards_list.append(card)
                continue
            
            word_raw, rest = card.split('=', 1)
            word = word_raw.strip() or None
            translation, example = None, None
            
            if '(' in rest:
                translation_raw, example_raw = rest.split('(', 1)
                translation = translation_raw.strip() or None
                example = example_raw.strip('( )') or None
            else:
                translation = rest.strip() or None

            raw_word_cards_list.append({'word': word, 'translation': translation, 'example': example})
            
        return raw_word_cards_list, broken_word_cards_list

    @staticmethod
    def _parse_reverso(initial_cards_list: list[str]):
        start_with_index = 0
        
        if (len_init_card_list := len(initial_cards_list)) > 2 and len_init_card_list % 3 != 0:
            # Частотный анализ количества символов основан на паттерне: слово \n перевод \n обычно длинный пример.
            # Вычисляется сумма символов каждой третьей строки, и определяется какая из "каждых третьих строк"
            # самая длинная - она будет считаться "примером слова".
            # Словарь row_lettres_counter будет выглядеть примерно так: {0: 1617, 1: 154, 2: 337}, где ключи - начальные
            # индексы строк, а значения - суммы символов всех "каждых третьих строк" начиная со строки с этим индексом.
            # Зная max_len_lettres_in_row_indx, далее вычисляется индекс предполагаемой строки "слова". С нее начнутся
            # строиться карточки слов. Таким образом, возможные небольшие ошибки при подаче исходных данных слов,
            # будут обработаны, массив текста сдвинут корректно, а остатки будут добавлены в broken_word_cards_list
            row_lettres_counter = {0: 0, 1: 0, 2: 0}
            row_indx = 0
            
            for i, card in enumerate(initial_cards_list):
                print(f'{i} {'*' * len(card)}')
                row_lettres_counter[row_indx] += len(card)
                row_indx = (row_indx + 1) % 3
            
            max_len_lettres_in_row_indx = max(row_lettres_counter, key=lambda x: row_lettres_counter.get(x))
            start_with_index = (max_len_lettres_in_row_indx + 1) % 3
            print(row_lettres_counter)
            print(f'Индекс строки с максимальным количеством букв = {max_len_lettres_in_row_indx}')
            print(f'Начинать надо со строки {start_with_index}')
            print(f'А именно {initial_cards_list[start_with_index]}')
        
        raw_word_cards_list = []
        broken_word_cards_list = initial_cards_list[:start_with_index]  # все строки до стартового индекса - в брак
        
        for i in range(start_with_index, max_indx_list := len(initial_cards_list), 3):
            if i + 3 <= max_indx_list:
                word, translation, example = initial_cards_list[i:i + 3]
                raw_word_cards_list.append({'word': word, 'translation': translation, 'example': example})
            else:
                broken_word_cards_list += initial_cards_list[i:max_indx_list]
        
        import pprint
        pprint.pprint(raw_word_cards_list, sort_dicts=False)
        print('--------------------------------')
        pprint.pprint(broken_word_cards_list, sort_dicts=False)
        return raw_word_cards_list, broken_word_cards_list
    
    @staticmethod
    def _pattern_definer(initial_cards_list: list[str]):
        """
        Паттерн определяется по количеству символов '=', который используется для разделения слова от значения
        при записи в заметках Obsidian. Причем карточки отделяются друг от друга переносом строки
        например так: `слово = значение (пример)\n`.
        Метод принимает список строк. Если суммарное количество символов '=' во всех строках больше 60% от
        общего количества элементов (строк) в списке, паттерн - 'OBSIDIAN', иначе 'REVERSO'.
        Остальные проценты с запасом отданы на вероятность пользовательской ошибки при создании файла.
        :param row_cards_list: Сырой текст из файла
        :return: 'OBSIDIAN' или 'REVERSO'
        """
        row_count = len(initial_cards_list)
        equal_count = sum(row.count('=') for row in initial_cards_list)
        
        if equal_count >= row_count * 0.6:
            return 'OBSIDIAN'
        return 'REVERSO'
    
    @staticmethod
    def _resolve_language(language_code, user_language):
        if not language_code:
            return user_language, None
        language = LANGUAGE_BY_CODE.get(language_code)
        if language is None:
            return user_language, (f'Код языка "{language_code}" не распознан. '
                                   f'Использую язык профиля - {user_language['name']}.')
        return language, None
        
    def text_to_card(self, text: str):
        initial_cards_list = [strip_row for row in text.splitlines() if (strip_row := row.strip())]
        language_code, initial_cards_list = self._extract_language_code(initial_cards_list)
        language, warning = self._resolve_language(language_code, self.user_language)
        print(f'>>>text_to_card {language} {warning}')
        
        pattern = self._pattern_definer(initial_cards_list)
        if pattern == 'OBSIDIAN':
            raw_word_cards_list, broken_word_cards_list = self._parse_obsidian(initial_cards_list)
        else:  # pattern == 'REVERSO'
            raw_word_cards_list, broken_word_cards_list = self._parse_reverso(initial_cards_list)
        print(f'{raw_word_cards_list=}')

        word_cards_list = [self._build_card(language=language, **row) for row in raw_word_cards_list]
        return word_cards_list, broken_word_cards_list, warning
    
    def import_words(self, text: str = None, file: BytesIO = None, file_path: str = None):
        if text:
            pass
        elif file:
            text = self._read_from_file(file)
        else:
            text = self._read_by_link(file_path or self.DEFAULT_FILE_PATH)
        return self.text_to_card(text)


# Старая версия парсинга
class WordTransfer:
    DEFAULT_FILE_PATH = r"J:\Obsidian_notes\jaime\English\Vocab_Memolexi.md"
    KEYS = ['word', 'translation', 'example', 'source', 'reverso_url']

    def __init__(self, link_source: str = None):
        self.link_source = link_source or self.DEFAULT_FILE_PATH

    def _read_file(self):
        """Читает файл и возвращает строки."""
        try:
            with open(self.link_source, mode='r', encoding='utf-8') as file:
                return [line.strip() for line in file if line.strip()]
        except FileNotFoundError:
            raise FileNotFoundError(f"Файл не найден: {self.link_source}")
        except Exception as e:
            raise RuntimeError(f"Ошибка при чтении файла: {e}")

    def _parse_snippet(self, snippet):
        """Парсит один блок слов."""
        word_data = dict.fromkeys(self.KEYS, None)

        for i, line in enumerate(snippet):
            if i == 0:  # Парсим слово и URL
                closed_figure_index = line.find(']')
                word_data['word'] = line[1:closed_figure_index]
                word_data['reverso_url'] = line[line.find('(') + 1:-1]
            elif i == 1:  # Парсим перевод
                word_data['translation'] = line
            elif i == 2:  # Парсим пример
                word_data['example'] = line
            elif i == 3:  # Парсим либо источник, либо перевод примера
                if line.startswith('['):  # Источник
                    word_data['source'] = line
                else:  # Перевод примера
                    word_data['example'] += f" ({line})"

        return word_data

    def parser(self) -> list:
        """Основной метод парсинга"""
        lines = self._read_file()
        print('Парсим 1', lines)
        result = []
        snippet = []

        for line in lines:
            print(line)
            if not (len(line) == 4 and any(line.startswith(language_code) for language_code in LANGUAGES_CODES)):
                snippet.append(line)  # это строка - не код языка
            else:  # код языка (последний в инфо о слове)
                if snippet:
                    snippet_data = self._parse_snippet(snippet)
                    snippet_data['language_code'] = line[:2]  # Добавляю код языка. Пример кода "enru"
                    result.append(snippet_data)
                    snippet = []
        print('WordTransfer/parser', type(result), result)
        return result
