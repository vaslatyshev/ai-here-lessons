"""Модуль для извлечения текста из PDF файлов."""

from pathlib import Path
from typing import Optional
import io


def extract_text_from_pdf(file_path: str) -> str:
    """
    Извлекает текст из PDF файла.

    Пытается использовать разные библиотеки в порядке приоритета:
    1. PyMuPDF (fitz) - быстрый и надёжный
    2. pdfplumber - хорошо работает с таблицами
    3. PyPDF2 - базовый fallback

    Args:
        file_path: Путь к PDF файлу

    Returns:
        Извлечённый текст

    Raises:
        FileNotFoundError: Если файл не найден
        ValueError: Если не удалось извлечь текст
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {file_path}")

    if not path.suffix.lower() == '.pdf':
        raise ValueError(f"Файл не является PDF: {file_path}")

    # Пробуем PyMuPDF
    text = _try_pymupdf(file_path)
    if text:
        return text

    # Пробуем pdfplumber
    text = _try_pdfplumber(file_path)
    if text:
        return text

    # Пробуем PyPDF2
    text = _try_pypdf2(file_path)
    if text:
        return text

    raise ValueError(
        f"Не удалось извлечь текст из PDF: {file_path}. "
        "Убедитесь, что установлена одна из библиотек: PyMuPDF, pdfplumber, PyPDF2"
    )


def _try_pymupdf(file_path: str) -> Optional[str]:
    """Пытается извлечь текст с помощью PyMuPDF."""
    try:
        import fitz  # PyMuPDF

        text_parts = []
        with fitz.open(file_path) as doc:
            for page in doc:
                text_parts.append(page.get_text())

        return "\n".join(text_parts)
    except ImportError:
        return None
    except Exception:
        return None


def _try_pdfplumber(file_path: str) -> Optional[str]:
    """Пытается извлечь текст с помощью pdfplumber."""
    try:
        import pdfplumber

        text_parts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

        return "\n".join(text_parts)
    except ImportError:
        return None
    except Exception:
        return None


def _try_pypdf2(file_path: str) -> Optional[str]:
    """Пытается извлечь текст с помощью PyPDF2."""
    try:
        from PyPDF2 import PdfReader

        text_parts = []
        reader = PdfReader(file_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

        return "\n".join(text_parts)
    except ImportError:
        return None
    except Exception:
        return None


def extract_text_from_pdf_bytes(data: bytes) -> str:
    """
    Извлекает текст из PDF, переданного как байты.

    Args:
        data: Байты PDF файла

    Returns:
        Извлечённый текст
    """
    # Пробуем PyMuPDF
    try:
        import fitz

        text_parts = []
        with fitz.open(stream=data, filetype="pdf") as doc:
            for page in doc:
                text_parts.append(page.get_text())

        return "\n".join(text_parts)
    except ImportError:
        pass
    except Exception:
        pass

    # Пробуем pdfplumber
    try:
        import pdfplumber

        text_parts = []
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

        return "\n".join(text_parts)
    except ImportError:
        pass
    except Exception:
        pass

    # Пробуем PyPDF2
    try:
        from PyPDF2 import PdfReader

        text_parts = []
        reader = PdfReader(io.BytesIO(data))
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

        return "\n".join(text_parts)
    except ImportError:
        pass
    except Exception:
        pass

    raise ValueError("Не удалось извлечь текст из PDF байтов")
