"""Основной модуль для извлечения реквизитов из счетов."""

from pathlib import Path
from typing import List, Optional, Union
import logging

from .models import InvoiceData, CompanyDetails
from .pdf_reader import extract_text_from_pdf, extract_text_from_pdf_bytes
from .rtf_reader import extract_text_from_rtf, extract_text_from_rtf_bytes
from .image_reader import (
    extract_text_from_image,
    extract_text_from_image_bytes,
    is_image_file,
    SUPPORTED_IMAGE_EXTENSIONS,
)
from .patterns import (
    extract_inn,
    extract_ogrn,
    extract_checking_account,
    extract_correspondent_account,
    extract_bik,
    extract_20_digit_accounts,
    validate_inn,
    validate_ogrn,
)


logger = logging.getLogger(__name__)


class InvoiceExtractor:
    """
    Класс для извлечения реквизитов из счетов.

    Поддерживает форматы: PDF, RTF, JPG, JPEG, PNG и другие изображения.
    Извлекает: ИНН, ОГРН, расчётный счёт, корреспондентский счёт, БИК.
    """

    SUPPORTED_EXTENSIONS = {'.pdf', '.rtf'} | SUPPORTED_IMAGE_EXTENSIONS

    def __init__(self, validate: bool = True, ocr_lang: str = 'rus+eng'):
        """
        Инициализация экстрактора.

        Args:
            validate: Проверять контрольные суммы ИНН и ОГРН
            ocr_lang: Языки для OCR (по умолчанию русский + английский)
        """
        self.validate = validate
        self.ocr_lang = ocr_lang

    def extract_from_file(self, file_path: str) -> InvoiceData:
        """
        Извлекает реквизиты из файла.

        Args:
            file_path: Путь к файлу (PDF или изображение)

        Returns:
            InvoiceData с извлечёнными реквизитами

        Raises:
            FileNotFoundError: Если файл не найден
            ValueError: Если формат не поддерживается
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"Файл не найден: {file_path}")

        ext = path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Неподдерживаемый формат файла: {ext}. "
                f"Поддерживаются: {', '.join(sorted(self.SUPPORTED_EXTENSIONS))}"
            )

        # Извлекаем текст в зависимости от формата
        if ext == '.pdf':
            text = extract_text_from_pdf(file_path)
        elif ext == '.rtf':
            text = extract_text_from_rtf(file_path)
        else:
            text = extract_text_from_image(file_path, lang=self.ocr_lang)

        logger.debug(f"Извлечён текст из {file_path}:\n{text[:500]}...")

        # Парсим реквизиты
        return self._parse_text(text, str(path))

    def extract_from_bytes(
        self,
        data: bytes,
        filename: str,
        file_type: Optional[str] = None
    ) -> InvoiceData:
        """
        Извлекает реквизиты из байтов файла.

        Args:
            data: Байты файла
            filename: Имя файла (для определения типа и отчётности)
            file_type: Явное указание типа ('pdf' или 'image')

        Returns:
            InvoiceData с извлечёнными реквизитами
        """
        ext = Path(filename).suffix.lower()

        if file_type == 'pdf' or ext == '.pdf':
            text = extract_text_from_pdf_bytes(data)
        elif file_type == 'rtf' or ext == '.rtf':
            text = extract_text_from_rtf_bytes(data)
        elif file_type == 'image' or ext in SUPPORTED_IMAGE_EXTENSIONS:
            text = extract_text_from_image_bytes(data, lang=self.ocr_lang)
        else:
            raise ValueError(f"Неподдерживаемый формат: {ext}")

        return self._parse_text(text, filename)

    def extract_from_directory(
        self,
        directory: str,
        recursive: bool = False
    ) -> List[InvoiceData]:
        """
        Извлекает реквизиты из всех файлов в директории.

        Args:
            directory: Путь к директории
            recursive: Обрабатывать поддиректории

        Returns:
            Список InvoiceData для каждого файла
        """
        path = Path(directory)
        if not path.is_dir():
            raise ValueError(f"Не является директорией: {directory}")

        results = []
        pattern = '**/*' if recursive else '*'

        for file_path in path.glob(pattern):
            if file_path.is_file() and file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS:
                try:
                    result = self.extract_from_file(str(file_path))
                    results.append(result)
                    logger.info(f"Обработан: {file_path}")
                except Exception as e:
                    logger.error(f"Ошибка обработки {file_path}: {e}")

        return results

    def _parse_text(self, text: str, source_file: str) -> InvoiceData:
        """
        Парсит текст и извлекает реквизиты.

        Args:
            text: Текст для парсинга
            source_file: Исходный файл (для отчётности)

        Returns:
            InvoiceData с извлечёнными реквизитами
        """
        invoice = InvoiceData(source_file=source_file, raw_text=text)

        # Извлекаем все найденные значения
        inns = extract_inn(text)
        ogrns = extract_ogrn(text)
        checking_accounts = extract_checking_account(text)
        correspondent_accounts = extract_correspondent_account(text)
        biks = extract_bik(text)

        # Дополнительно ищем счета по паттерну 20 цифр
        extra_checking, extra_correspondent = extract_20_digit_accounts(text)
        checking_accounts = list(set(checking_accounts + extra_checking))
        correspondent_accounts = list(set(correspondent_accounts + extra_correspondent))

        # Валидация если включена
        if self.validate:
            inns = [inn for inn in inns if validate_inn(inn)]
            ogrns = [ogrn for ogrn in ogrns if validate_ogrn(ogrn)]

        # Заполняем данные продавца (основные реквизиты в счёте обычно продавца)
        if inns:
            invoice.seller.inn = inns[0]
            if len(inns) > 1:
                invoice.buyer.inn = inns[1]

        if ogrns:
            invoice.seller.ogrn = ogrns[0]
            if len(ogrns) > 1:
                invoice.buyer.ogrn = ogrns[1]

        if checking_accounts:
            invoice.seller.checking_account = checking_accounts[0]
            if len(checking_accounts) > 1:
                invoice.buyer.checking_account = checking_accounts[1]

        if correspondent_accounts:
            invoice.seller.correspondent_account = correspondent_accounts[0]
            if len(correspondent_accounts) > 1:
                invoice.buyer.correspondent_account = correspondent_accounts[1]

        if biks:
            invoice.seller.bik = biks[0]
            if len(biks) > 1:
                invoice.buyer.bik = biks[1]

        return invoice

    def extract_simple(self, file_path: str) -> dict:
        """
        Упрощённый метод извлечения - возвращает словарь с реквизитами.

        Args:
            file_path: Путь к файлу

        Returns:
            Словарь с найденными реквизитами
        """
        invoice = self.extract_from_file(file_path)
        details = invoice.get_all_details()

        return {
            'inn': details.inn,
            'ogrn': details.ogrn,
            'checking_account': details.checking_account,
            'correspondent_account': details.correspondent_account,
            'bik': details.bik,
        }
