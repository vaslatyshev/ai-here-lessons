"""Модуль для извлечения текста из изображений с помощью OCR."""

from pathlib import Path
from typing import Optional
import io


SUPPORTED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.gif'}


def extract_text_from_image(file_path: str, lang: str = 'rus+eng') -> str:
    """
    Извлекает текст из изображения с помощью OCR.

    Args:
        file_path: Путь к файлу изображения
        lang: Языки для распознавания (по умолчанию русский + английский)

    Returns:
        Распознанный текст

    Raises:
        FileNotFoundError: Если файл не найден
        ValueError: Если формат не поддерживается или OCR недоступен
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {file_path}")

    if path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
        raise ValueError(
            f"Неподдерживаемый формат изображения: {path.suffix}. "
            f"Поддерживаются: {', '.join(SUPPORTED_IMAGE_EXTENSIONS)}"
        )

    # Пробуем Tesseract через pytesseract
    text = _try_tesseract(file_path, lang)
    if text:
        return text

    # Пробуем EasyOCR
    text = _try_easyocr(file_path, lang)
    if text:
        return text

    raise ValueError(
        f"Не удалось распознать текст из изображения: {file_path}. "
        "Убедитесь, что установлен Tesseract OCR и pytesseract, или EasyOCR. "
        "Для установки Tesseract: sudo apt install tesseract-ocr tesseract-ocr-rus"
    )


def _try_tesseract(file_path: str, lang: str) -> Optional[str]:
    """Пытается распознать текст с помощью Tesseract."""
    try:
        import pytesseract
        from PIL import Image

        image = Image.open(file_path)

        # Предобработка изображения для лучшего распознавания
        image = _preprocess_image(image)

        # Конфигурация для лучшего распознавания
        custom_config = r'--oem 3 --psm 6'

        text = pytesseract.image_to_string(image, lang=lang, config=custom_config)
        return text.strip()

    except ImportError:
        return None
    except Exception as e:
        # Tesseract может быть не установлен в системе
        if 'tesseract' in str(e).lower():
            return None
        raise


def _try_easyocr(file_path: str, lang: str) -> Optional[str]:
    """Пытается распознать текст с помощью EasyOCR."""
    try:
        import easyocr

        # Преобразуем формат языков
        languages = []
        if 'rus' in lang:
            languages.append('ru')
        if 'eng' in lang:
            languages.append('en')
        if not languages:
            languages = ['ru', 'en']

        reader = easyocr.Reader(languages, gpu=False)
        results = reader.readtext(file_path)

        # Собираем текст из результатов
        text_parts = [result[1] for result in results]
        return "\n".join(text_parts)

    except ImportError:
        return None
    except Exception:
        return None


def _preprocess_image(image):
    """
    Предобработка изображения для улучшения качества OCR.

    Args:
        image: PIL Image объект

    Returns:
        Обработанное изображение
    """
    from PIL import Image, ImageEnhance, ImageFilter

    # Конвертируем в градации серого
    if image.mode != 'L':
        image = image.convert('L')

    # Увеличиваем контраст
    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(1.5)

    # Увеличиваем резкость
    enhancer = ImageEnhance.Sharpness(image)
    image = enhancer.enhance(1.5)

    # Масштабируем если изображение слишком маленькое
    min_dimension = 1000
    if min(image.size) < min_dimension:
        scale = min_dimension / min(image.size)
        new_size = (int(image.size[0] * scale), int(image.size[1] * scale))
        image = image.resize(new_size, Image.Resampling.LANCZOS)

    return image


def extract_text_from_image_bytes(data: bytes, lang: str = 'rus+eng') -> str:
    """
    Извлекает текст из изображения, переданного как байты.

    Args:
        data: Байты изображения
        lang: Языки для распознавания

    Returns:
        Распознанный текст
    """
    try:
        import pytesseract
        from PIL import Image

        image = Image.open(io.BytesIO(data))
        image = _preprocess_image(image)

        custom_config = r'--oem 3 --psm 6'
        text = pytesseract.image_to_string(image, lang=lang, config=custom_config)
        return text.strip()

    except ImportError:
        pass
    except Exception:
        pass

    # Пробуем EasyOCR
    try:
        import easyocr
        from PIL import Image
        import numpy as np

        image = Image.open(io.BytesIO(data))
        image_np = np.array(image)

        languages = []
        if 'rus' in lang:
            languages.append('ru')
        if 'eng' in lang:
            languages.append('en')
        if not languages:
            languages = ['ru', 'en']

        reader = easyocr.Reader(languages, gpu=False)
        results = reader.readtext(image_np)

        text_parts = [result[1] for result in results]
        return "\n".join(text_parts)

    except ImportError:
        pass
    except Exception:
        pass

    raise ValueError("Не удалось распознать текст из изображения")


def is_image_file(file_path: str) -> bool:
    """Проверяет, является ли файл изображением."""
    return Path(file_path).suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
