"""Модели данных для хранения извлечённых реквизитов."""

from dataclasses import dataclass, field
from typing import Optional
import json


@dataclass
class CompanyDetails:
    """Реквизиты компании."""

    inn: Optional[str] = None
    ogrn: Optional[str] = None
    checking_account: Optional[str] = None  # Расчётный счёт
    correspondent_account: Optional[str] = None  # Корреспондентский счёт
    bik: Optional[str] = None  # БИК банка (дополнительно)
    company_name: Optional[str] = None  # Название компании (дополнительно)

    def to_dict(self) -> dict:
        """Преобразует в словарь."""
        return {
            "ИНН": self.inn,
            "ОГРН": self.ogrn,
            "Расчётный счёт": self.checking_account,
            "Корр. счёт": self.correspondent_account,
            "БИК": self.bik,
            "Название": self.company_name,
        }

    def to_json(self, indent: int = 2) -> str:
        """Преобразует в JSON строку."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def is_empty(self) -> bool:
        """Проверяет, что все поля пусты."""
        return all(v is None for v in [
            self.inn, self.ogrn, self.checking_account,
            self.correspondent_account, self.bik, self.company_name
        ])


@dataclass
class InvoiceData:
    """Данные извлечённые из счёта."""

    source_file: str
    seller: CompanyDetails = field(default_factory=CompanyDetails)
    buyer: CompanyDetails = field(default_factory=CompanyDetails)
    raw_text: Optional[str] = None

    def to_dict(self) -> dict:
        """Преобразует в словарь."""
        return {
            "source_file": self.source_file,
            "seller": self.seller.to_dict(),
            "buyer": self.buyer.to_dict(),
        }

    def to_json(self, indent: int = 2) -> str:
        """Преобразует в JSON строку."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def get_all_details(self) -> CompanyDetails:
        """
        Возвращает все найденные реквизиты в одном объекте.
        Полезно когда не важно разделение на продавца/покупателя.
        """
        details = CompanyDetails()

        # Приоритет отдаём продавцу, т.к. обычно это основные реквизиты в счёте
        details.inn = self.seller.inn or self.buyer.inn
        details.ogrn = self.seller.ogrn or self.buyer.ogrn
        details.checking_account = self.seller.checking_account or self.buyer.checking_account
        details.correspondent_account = self.seller.correspondent_account or self.buyer.correspondent_account
        details.bik = self.seller.bik or self.buyer.bik
        details.company_name = self.seller.company_name or self.buyer.company_name

        return details
