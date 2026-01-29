"""Регулярные выражения для извлечения реквизитов из текста счетов."""

import re
from typing import List, Optional, Tuple


# ИНН: 10 цифр для юрлиц, 12 цифр для ИП
INN_PATTERN = re.compile(
    r'(?:ИНН|инн|INN)[:\s]*(\d{10,12})|'
    r'(?<!\d)(\d{10})(?!\d)(?=\s*[/КПП])|'  # ИНН перед КПП
    r'ИНН\s*[/:]\s*(\d{10,12})',
    re.IGNORECASE
)

# Альтернативный паттерн для ИНН без явной метки
INN_STANDALONE_PATTERN = re.compile(r'(?<!\d)(\d{10}|\d{12})(?!\d)')

# ОГРН: 13 цифр для юрлиц, ОГРНИП: 15 цифр для ИП
OGRN_PATTERN = re.compile(
    r'(?:ОГРН(?:ИП)?|огрн(?:ип)?)[:\s]*(\d{13,15})|'
    r'ОГРН\s*[/:]\s*(\d{13,15})',
    re.IGNORECASE
)

# Расчётный счёт: 20 цифр, начинается с 40702, 40703, 40802 и др.
CHECKING_ACCOUNT_PATTERN = re.compile(
    r'(?:Р[/.]?[сС]|р[/.]?с|расч[её]тный\s*сч[её]т|Расч[её]тный\s*сч[её]т)[.:\s]*(\d{20})|'
    r'(?:Р/С|р/с)[:\s]*(\d{20})|'
    r'(?<!\d)(40[0-9]{3}\d{15})(?!\d)',  # Счета начинающиеся с 40xxx
    re.IGNORECASE
)

# Корреспондентский счёт: 20 цифр, начинается с 30101
CORRESPONDENT_ACCOUNT_PATTERN = re.compile(
    r'(?:К[/.]?[сС]|к[/.]?с|корр(?:еспондентский)?\s*сч[её]т|Корр(?:еспондентский)?\s*сч[её]т)[.:\s]*(\d{20})|'
    r'(?:К/С|к/с)[:\s]*(\d{20})|'
    r'(?<!\d)(30101\d{15})(?!\d)',  # Корр. счета начинаются с 30101
    re.IGNORECASE
)

# БИК: 9 цифр, начинается с 04
BIK_PATTERN = re.compile(
    r'(?:БИК|бик|BIK)[:\s]*(\d{9})|'
    r'(?<!\d)(04\d{7})(?!\d)',
    re.IGNORECASE
)

# Паттерны для определения контекста (продавец/покупатель)
SELLER_CONTEXT = re.compile(
    r'(?:поставщик|продавец|исполнитель|получатель\s*платежа|банк\s*получателя)',
    re.IGNORECASE
)

BUYER_CONTEXT = re.compile(
    r'(?:покупатель|заказчик|плательщик|клиент)',
    re.IGNORECASE
)


def extract_inn(text: str) -> List[str]:
    """Извлекает все ИНН из текста."""
    matches = INN_PATTERN.findall(text)
    # Flatten и фильтруем пустые
    results = []
    for match in matches:
        if isinstance(match, tuple):
            for m in match:
                if m and len(m) in (10, 12):
                    results.append(m)
        elif match and len(match) in (10, 12):
            results.append(match)
    return list(set(results))


def extract_ogrn(text: str) -> List[str]:
    """Извлекает все ОГРН/ОГРНИП из текста."""
    matches = OGRN_PATTERN.findall(text)
    results = []
    for match in matches:
        if isinstance(match, tuple):
            for m in match:
                if m and len(m) in (13, 15):
                    results.append(m)
        elif match and len(match) in (13, 15):
            results.append(match)
    return list(set(results))


def extract_checking_account(text: str) -> List[str]:
    """Извлекает все расчётные счета из текста."""
    matches = CHECKING_ACCOUNT_PATTERN.findall(text)
    results = []
    for match in matches:
        if isinstance(match, tuple):
            for m in match:
                if m and len(m) == 20:
                    # Исключаем корр. счета (начинаются с 30101)
                    if not m.startswith('30101'):
                        results.append(m)
        elif match and len(match) == 20 and not match.startswith('30101'):
            results.append(match)
    return list(set(results))


def extract_correspondent_account(text: str) -> List[str]:
    """Извлекает все корреспондентские счета из текста."""
    matches = CORRESPONDENT_ACCOUNT_PATTERN.findall(text)
    results = []
    for match in matches:
        if isinstance(match, tuple):
            for m in match:
                if m and len(m) == 20:
                    results.append(m)
        elif match and len(match) == 20:
            results.append(match)
    return list(set(results))


def extract_bik(text: str) -> List[str]:
    """Извлекает все БИК из текста."""
    matches = BIK_PATTERN.findall(text)
    results = []
    for match in matches:
        if isinstance(match, tuple):
            for m in match:
                if m and len(m) == 9:
                    results.append(m)
        elif match and len(match) == 9:
            results.append(match)
    return list(set(results))


def extract_20_digit_accounts(text: str) -> Tuple[List[str], List[str]]:
    """
    Извлекает все 20-значные номера счетов и разделяет их на
    расчётные и корреспондентские.
    """
    # Находим все 20-значные числа
    all_accounts = re.findall(r'(?<!\d)(\d{20})(?!\d)', text)

    checking = []
    correspondent = []

    for acc in all_accounts:
        if acc.startswith('30101'):
            correspondent.append(acc)
        elif acc.startswith(('40', '42', '45', '47')):
            checking.append(acc)

    return list(set(checking)), list(set(correspondent))


def validate_inn(inn: str) -> bool:
    """Проверяет контрольную сумму ИНН."""
    if not inn or not inn.isdigit():
        return False

    if len(inn) == 10:
        # ИНН юрлица
        coefficients = [2, 4, 10, 3, 5, 9, 4, 6, 8]
        checksum = sum(int(inn[i]) * coefficients[i] for i in range(9)) % 11 % 10
        return checksum == int(inn[9])

    elif len(inn) == 12:
        # ИНН физлица/ИП
        coefficients1 = [7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
        coefficients2 = [3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8]

        checksum1 = sum(int(inn[i]) * coefficients1[i] for i in range(10)) % 11 % 10
        checksum2 = sum(int(inn[i]) * coefficients2[i] for i in range(11)) % 11 % 10

        return checksum1 == int(inn[10]) and checksum2 == int(inn[11])

    return False


def validate_ogrn(ogrn: str) -> bool:
    """Проверяет контрольную сумму ОГРН/ОГРНИП."""
    if not ogrn or not ogrn.isdigit():
        return False

    if len(ogrn) == 13:
        # ОГРН юрлица
        checksum = int(ogrn[:12]) % 11 % 10
        return checksum == int(ogrn[12])

    elif len(ogrn) == 15:
        # ОГРНИП
        checksum = int(ogrn[:14]) % 13 % 10
        return checksum == int(ogrn[14])

    return False
