import httpx
import re
import json


async def get_word_by_id(word_id: str, token: str) -> tuple[bool, dict | str | None]:
    """Направляет запрос к API MemoLexi для получения слов пользователя"""
    print('\n> зашел в bot get_word_by_id')
    print(f'{word_id=}')
    print(f'{token=}')

    async with httpx.AsyncClient() as client:
        try:
            url = f"http://127.0.0.1:8000/words/{word_id}/"
            headers = {"Authorization": f"Bearer {token}"}
            print(f'url={url}')
            response = await client.get(url=url, headers=headers)
            print(response.status_code)
            response.raise_for_status()
            print('получил слово')
            print(response.json())
            return True, response.json()
        
        except httpx.HTTPStatusError as err:
            print(f"Error response {err.response.status_code} while requesting {err.request.url!r}.")
            error_msg = err.response.reason_phrase
            print('ошибка получения слова')
            return False, error_msg
        except Exception as err:
            print(err)
            print(err.__doc__)
            print(err.__dict__)
            return False, str(err) + ". API MemoLexi не отвечает."


async def get_users_words(
    token: str, limit: int = None, offset: int = None, filter_param=None
) -> tuple[bool, dict | str | None]:
    """Направляет запрос к API MemoLexi для получения слов пользователя"""
    print(f'\n> (API) bot get_users_words {filter_param=}', end=' ')
    
    params = {}
    if limit:
        params["limit"] = limit
    if offset is not None:  # offset=None - это валидно (сброс на начало)
        params["offset"] = offset
    if filter_param:
        params.update(filter_param)

    async with httpx.AsyncClient() as client:
        try:
            url = "http://127.0.0.1:8000/words/"
            headers = {"Authorization": f"Bearer {token}"}
            print(f'url={url}, params={params}')
            response = await client.get(url=url, headers=headers, params=params)
            response.raise_for_status()
            print('получил слова---', end='')
            print(response.json(), end='\n')
            return True, response.json()
            # if response.json().get('count'):
            #     return True, response.json()
            # return False, "Нет слов."
        
        except httpx.HTTPStatusError as err:
            error_data = err.response.json()
            print(f"{type(error_data)}{error_data=}")
            error_msg = error_data.get("detail", "Неизвестная ошибка")
            print(f"{type(error_msg)}{error_msg=}")
            print('ошибка получения слов')
            return False, error_msg
        except Exception as err:
            print(err)
            print(err.__doc__)
            print(err.__dict__)
            return False, str(err) + ". API MemoLexi не отвечает."


# TODO: посмотреть какой тип (token)
async def create_word(word_data: dict, token: str) -> tuple[bool, str | None]:
    """Направляет запрос к API MemoLexi для создания карточки слова для пользователя"""
    
    print('\n> Зашел в bot create_word')
    
    # отправка данных на API и получение ответа
    async with httpx.AsyncClient() as client:
        print('service -> create_word', word_data)
        print(token, type(token))
        url = "http://127.0.0.1:8000/words/"
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            response = await client.post(url=url, json=word_data, headers=headers)
            status_code = response.status_code
            print(status_code)
            print(response)
            response.raise_for_status()
            return True, None
        
        except httpx.HTTPStatusError as err:
            try:
                print('.....')
                error_data = err.response.json()
                error_msg = error_data.get("detail", "Неизвестная ошибка")
                if not isinstance(error_msg, str):
                    error_msg = str(error_msg)
            except httpx.HTTPError:
                error_msg = "Иная ошибка обработки ответа API"
            return False, error_msg
        
        except httpx.HTTPError as err:
            return False, f"Ошибка соединения с API: {str(err)}"


async def update_word(word_data: dict, token: str) -> tuple[bool, str | None]:
    """Направляет запрос к API MemoLexi для обновления некоторых данных из карточки слова"""
    
    print('\n> Зашел в bot update_word')
    async with httpx.AsyncClient() as client:
        word_id = word_data.get('word_id')
        url = f"http://127.0.0.1:8000/words/{word_id}/"
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            response = await client.put(url=url, json=word_data, headers=headers)
            status_code = response.status_code
            print(status_code)
            print(response)
            response.raise_for_status()
            return True, None
        
        except httpx.HTTPStatusError as err:
            try:
                error_data = err.response.json()
                print(f"error_data = {error_data}")
                error_msg = str(error_data)
            except httpx.HTTPError:
                error_msg = "Иная ошибка обработки ответа API"
            return False, error_msg
            
        except httpx.HTTPError as err:
            return False, f"Ошибка соединения с API: {str(err)}"


async def delete_word(word_data: dict, token: str) -> tuple[bool, str | None]:
    """Направляет запрос к API MemoLexi для удаления карточки слова"""
    
    print('\n> Зашел в bot delete_word')
    async with httpx.AsyncClient() as client:
        word_id = word_data.get('word_id')
        url = f"http://127.0.0.1:8000/words/{word_id}/"
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            response = await client.delete(url=url, headers=headers)
            status_code = response.status_code
            print(f'{status_code=} {response=}')
            response.raise_for_status()
            return True, None
        
        except httpx.HTTPStatusError as err:
            try:
                error_data = err.response.json()
                print(f"error_data = {error_data}")
                error_msg = str(error_data)
            except httpx.HTTPError:
                error_msg = "Иная ошибка обработки ответа API"
            return False, error_msg
        
        except httpx.HTTPError as err:
            return False, f"Ошибка соединения с API: {str(err)}"


async def get_srs_list(token: str) -> tuple[bool, list[dict] | str | None]:
    """Направляет GET запрос к API MemoLexi для получения списка карточек слов для интервального повторения"""
    
    async with httpx.AsyncClient() as client:
        url = f"http://127.0.0.1:8000/srs/"
        headers = {"Authorization": f"Bearer {token}"}
    
        try:
            response = await client.get(url=url, headers=headers)
            status_code = response.status_code
            print(f'{status_code=} {response=}')
            response.raise_for_status()
            return True, response.json()
        
        except httpx.HTTPStatusError as err:
            try:
                error_data = err.response.json()
                print(f"error_data = {error_data}")
                error_msg = str(error_data)
            except httpx.HTTPError:
                error_msg = "Иная ошибка обработки ответа API"
            return False, error_msg
        
        except httpx.HTTPError as err:
            return False, f"Ошибка соединения с API: {str(err)}"


async def post_srs_revision(revision_list: dict, token: str) -> tuple[bool, list[dict] | str | None]:
    """Направляет POST запрос к API MemoLexi для сохранения результата ревизии слов интервального повторения"""
    print('\npost_srs_revision')
    async with httpx.AsyncClient() as client:
        url = f"http://127.0.0.1:8000/srs/"
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            response = await client.post(url=url, json=revision_list, headers=headers)
            status_code = response.status_code
            print(f'{status_code=} {response=}')
            response.raise_for_status()
            return True, response.json()
        
        except httpx.HTTPStatusError as err:
            try:
                error_data = err.response.json()
                print(f"post_srs_revision error_data = {error_data}")
                error_msg = str(error_data)
            except httpx.HTTPError:
                error_msg = "Иная ошибка обработки ответа API"
            return False, error_msg
        
        except httpx.HTTPError as err:
            return False, f"Ошибка соединения с API: {str(err)}"


async def send_file_to_api(file_data: dict, token: str):
    """Направляет POST запрос к API MemoLexi с файлом со словами. Ожидает готовые слова для сохранения """
    print('\nsend_file_to_api')
    async with httpx.AsyncClient() as client:
        url = f"http://127.0.0.1:8000/words/upload/"
        headers = {"Authorization": f"Bearer {token}"}
        file_name = file_data.get('file_name')
        buffer = file_data.get('buffer')
        mime_type = file_data.get('mime_type')
        
        file = {
            "file": (
                file_name,
                buffer,
                mime_type or "application/octet-stream"
            )
        }
        
        try:
            response = await client.post(url=url, files=file, headers=headers)
            status_code = response.status_code
            print(f'{status_code=} {response=}')
            response.raise_for_status()
            return True, response.json()
        
        except httpx.HTTPStatusError as err:
            try:
                error_data = err.response.json()
                print(f"api_import_file error_data = {error_data}")
                error_msg = str(error_data)
            except httpx.HTTPError:
                error_msg = "Иная ошибка обработки ответа API"
            return False, error_msg
        
        except httpx.HTTPError as err:
            return False, f"Ошибка соединения с API: {str(err)}"


async def send_text_to_api(text: str, token: str):
    """Направляет POST запрос к API MemoLexi с текстом со словами. Ожидает готовые слова для сохранения."""
    print('\nsend_text_to_api')
    async with httpx.AsyncClient() as client:
        url = f"http://127.0.0.1:8000/words/upload/"
        headers = {"Authorization": f"Bearer {token}"}
        text = {'text': text}
        
        try:
            response = await client.post(url=url, json=text, headers=headers)
            status_code = response.status_code
            print(f'{status_code=} {response=}')
            response.raise_for_status()
            return True, response.json()
        
        except httpx.HTTPStatusError as err:
            try:
                error_data = err.response.json()
                print(f"send_text_to_api error_data = {error_data}")
                error_msg = str(error_data)
            except httpx.HTTPError:
                error_msg = "Иная ошибка обработки ответа API"
            return False, error_msg
        
        except httpx.HTTPError as err:
            return False, f"Ошибка соединения с API: {str(err)}"


async def get_download_words_file(file_extension: str, token: str):
    """Направляет GET запрос к API MemoLexi с требуемым file_extantion. Ожидает файл с сохраненными словами."""
    print('(API) get_download_words_file')
    async with httpx.AsyncClient() as client:
        try:
            url = f"http://127.0.0.1:8000/words/download/"
            params = {'file_extension': file_extension}
            headers = {"Authorization": f"Bearer {token}"}
            print(f'url={url}, params={params}')
            response = await client.get(url=url, headers=headers, params=params)
            response.raise_for_status()
            file_content = response.content
            
            # Получаем имя файла из Content-Disposition
            content_disposition = response.headers.get("Content-Disposition", "")
            match = re.search(r'filename="?([^";\n]+)"?', content_disposition)
            filename = match.group(1) if match else None
            return True, file_content, filename
        
        except httpx.HTTPStatusError as err:
            try:
                error_data = err.response.json()
                error_msg = str(error_data)
            except json.JSONDecodeError:
                error_msg = f"Ошибка API (статус {err.response.status_code}): не удалось прочитать ответ"
            return False, None, error_msg
        
        except httpx.HTTPError as err:
            error_msg = f"Ошибка соединения с API: {err}"
            return False, None, error_msg
