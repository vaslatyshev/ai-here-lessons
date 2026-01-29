"""
Invoice Extractor - приложение для извлечения реквизитов из счетов.

Поддерживает форматы: PDF, JPG, JPEG, PNG
Извлекает: ОГРН, ИНН, расчетный счет, корреспондентский счет
"""

from .extractor import InvoiceExtractor
from .models import InvoiceData

__version__ = "1.0.0"
__all__ = ["InvoiceExtractor", "InvoiceData"]
