"""Модуль для извлечения текста из RTF файлов."""

from pathlib import Path
from typing import Optional
import io
import re


def extract_text_from_rtf(file_path: str) -> str:
    """
    Извлекает текст из RTF файла.

    Пытается использовать разные библиотеки в порядке приоритета:
    1. striprtf - простой и надёжный
    2. Встроенный парсер - базовый fallback

    Args:
        file_path: Путь к RTF файлу

    Returns:
        Извлечённый текст

    Raises:
        FileNotFoundError: Если файл не найден
        ValueError: Если не удалось извлечь текст
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {file_path}")

    if not path.suffix.lower() == '.rtf':
        raise ValueError(f"Файл не является RTF: {file_path}")

    # Читаем содержимое файла
    with open(file_path, 'rb') as f:
        data = f.read()

    # Пробуем striprtf
    text = _try_striprtf(data)
    if text:
        return text

    # Пробуем встроенный парсер
    text = _try_builtin_parser(data)
    if text:
        return text

    raise ValueError(
        f"Не удалось извлечь текст из RTF: {file_path}. "
        "Убедитесь, что установлена библиотека: striprtf"
    )


def _try_striprtf(data: bytes) -> Optional[str]:
    """Пытается извлечь текст с помощью striprtf."""
    try:
        from striprtf.striprtf import rtf_to_text

        # Пробуем разные кодировки
        for encoding in ['utf-8', 'cp1251', 'cp1252', 'latin-1']:
            try:
                rtf_content = data.decode(encoding)
                text = rtf_to_text(rtf_content)
                if text and text.strip():
                    return text
            except (UnicodeDecodeError, Exception):
                continue

        return None
    except ImportError:
        return None
    except Exception:
        return None


def _try_builtin_parser(data: bytes) -> Optional[str]:
    """
    Встроенный парсер RTF как fallback.

    Простой парсер, который извлекает текст из RTF,
    удаляя управляющие последовательности.
    """
    try:
        # Пробуем разные кодировки
        rtf_content = None
        for encoding in ['utf-8', 'cp1251', 'cp1252', 'latin-1']:
            try:
                rtf_content = data.decode(encoding)
                break
            except UnicodeDecodeError:
                continue

        if not rtf_content:
            return None

        # Простой парсер RTF
        text = _simple_rtf_parser(rtf_content)
        if text and text.strip():
            return text

        return None
    except Exception:
        return None


def _simple_rtf_parser(rtf_content: str) -> str:
    """
    Простой парсер RTF для извлечения текста.

    Удаляет RTF управляющие последовательности и возвращает чистый текст.
    """
    # Удаляем RTF заголовок и метаданные
    text = rtf_content

    # Заменяем специальные символы RTF
    replacements = {
        r'\par': '\n',
        r'\line': '\n',
        r'\tab': '\t',
        r'\\': '\\',
        r'\{': '{',
        r'\}': '}',
        r'\'a0': ' ',  # неразрывный пробел
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    # Обрабатываем escape-последовательности для кириллицы (\'XX)
    def decode_hex_char(match):
        try:
            hex_val = match.group(1)
            byte_val = int(hex_val, 16)
            # Пробуем cp1251 для русского текста
            return bytes([byte_val]).decode('cp1251')
        except Exception:
            return ''

    text = re.sub(r"\\'([0-9a-fA-F]{2})", decode_hex_char, text)

    # Удаляем управляющие слова RTF (\\word или \\word123)
    text = re.sub(r'\\[a-z]+\d*\s?', '', text)

    # Удаляем группы с фигурными скобками (рекурсивно упрощённо)
    # Удаляем вложенные группы типа {\*\...}
    text = re.sub(r'\{\\\*[^}]*\}', '', text)

    # Удаляем оставшиеся фигурные скобки
    text = re.sub(r'[{}]', '', text)

    # Убираем лишние пробелы и пустые строки
    text = re.sub(r' +', ' ', text)
    text = re.sub(r'\n\s*\n', '\n\n', text)

    return text.strip()


def extract_text_from_rtf_bytes(data: bytes) -> str:
    """
    Извлекает текст из RTF, переданного как байты.

    Args:
        data: Байты RTF файла

    Returns:
        Извлечённый текст
    """
    # Пробуем striprtf
    text = _try_striprtf(data)
    if text:
        return text

    # Пробуем встроенный парсер
    text = _try_builtin_parser(data)
    if text:
        return text

    raise ValueError("Не удалось извлечь текст из RTF байтов")
