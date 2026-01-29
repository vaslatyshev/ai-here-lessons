#!/usr/bin/env python3
"""
CLI интерфейс для извлечения реквизитов из счетов.

Использование:
    python main.py invoice.pdf
    python main.py invoice.jpg
    python main.py ./invoices/ --recursive
    python main.py invoice.pdf --output result.json
"""

import argparse
import json
import sys
import logging
from pathlib import Path
from typing import List

from invoice_extractor import InvoiceExtractor, InvoiceData


def setup_logging(verbose: bool = False):
    """Настройка логирования."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def format_output(invoices: List[InvoiceData], format_type: str) -> str:
    """Форматирует результаты для вывода."""
    if format_type == 'json':
        data = [inv.to_dict() for inv in invoices]
        return json.dumps(data, ensure_ascii=False, indent=2)

    elif format_type == 'text':
        lines = []
        for inv in invoices:
            lines.append(f"\n{'='*60}")
            lines.append(f"Файл: {inv.source_file}")
            lines.append(f"{'='*60}")

            seller = inv.seller
            if not seller.is_empty():
                lines.append("\nРеквизиты (продавец/получатель):")
                if seller.inn:
                    lines.append(f"  ИНН: {seller.inn}")
                if seller.ogrn:
                    lines.append(f"  ОГРН: {seller.ogrn}")
                if seller.checking_account:
                    lines.append(f"  Расчётный счёт: {seller.checking_account}")
                if seller.correspondent_account:
                    lines.append(f"  Корр. счёт: {seller.correspondent_account}")
                if seller.bik:
                    lines.append(f"  БИК: {seller.bik}")

            buyer = inv.buyer
            if not buyer.is_empty():
                lines.append("\nРеквизиты (покупатель/плательщик):")
                if buyer.inn:
                    lines.append(f"  ИНН: {buyer.inn}")
                if buyer.ogrn:
                    lines.append(f"  ОГРН: {buyer.ogrn}")
                if buyer.checking_account:
                    lines.append(f"  Расчётный счёт: {buyer.checking_account}")
                if buyer.correspondent_account:
                    lines.append(f"  Корр. счёт: {buyer.correspondent_account}")
                if buyer.bik:
                    lines.append(f"  БИК: {buyer.bik}")

            if seller.is_empty() and buyer.is_empty():
                lines.append("\n  Реквизиты не найдены")

        return '\n'.join(lines)

    else:
        raise ValueError(f"Неизвестный формат: {format_type}")


def main():
    parser = argparse.ArgumentParser(
        description='Извлечение реквизитов из счетов (PDF, RTF, JPG)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  %(prog)s invoice.pdf                    # Обработать PDF файл
  %(prog)s invoice.rtf                    # Обработать RTF файл
  %(prog)s invoice.jpg                    # Обработать изображение
  %(prog)s ./invoices/                    # Обработать все файлы в папке
  %(prog)s ./invoices/ -r                 # Рекурсивно обработать папку
  %(prog)s invoice.pdf -o result.json     # Сохранить результат в файл
  %(prog)s invoice.pdf -f json            # Вывод в формате JSON

Поддерживаемые форматы: PDF, RTF, JPG, JPEG, PNG, BMP, TIFF, GIF

Извлекаемые реквизиты:
  - ИНН (10 или 12 цифр)
  - ОГРН (13 цифр) / ОГРНИП (15 цифр)
  - Расчётный счёт (20 цифр)
  - Корреспондентский счёт (20 цифр)
  - БИК (9 цифр)
        """
    )

    parser.add_argument(
        'input',
        help='Путь к файлу или директории'
    )

    parser.add_argument(
        '-o', '--output',
        help='Файл для сохранения результатов'
    )

    parser.add_argument(
        '-f', '--format',
        choices=['text', 'json'],
        default='text',
        help='Формат вывода (по умолчанию: text)'
    )

    parser.add_argument(
        '-r', '--recursive',
        action='store_true',
        help='Рекурсивно обрабатывать поддиректории'
    )

    parser.add_argument(
        '--no-validate',
        action='store_true',
        help='Не проверять контрольные суммы ИНН/ОГРН'
    )

    parser.add_argument(
        '--lang',
        default='rus+eng',
        help='Языки для OCR (по умолчанию: rus+eng)'
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Подробный вывод'
    )

    parser.add_argument(
        '--show-text',
        action='store_true',
        help='Показать распознанный текст'
    )

    args = parser.parse_args()

    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    # Создаём экстрактор
    extractor = InvoiceExtractor(
        validate=not args.no_validate,
        ocr_lang=args.lang
    )

    input_path = Path(args.input)

    try:
        # Обрабатываем вход
        if input_path.is_file():
            logger.info(f"Обработка файла: {input_path}")
            invoices = [extractor.extract_from_file(str(input_path))]

        elif input_path.is_dir():
            logger.info(f"Обработка директории: {input_path}")
            invoices = extractor.extract_from_directory(
                str(input_path),
                recursive=args.recursive
            )

            if not invoices:
                print("Не найдено подходящих файлов для обработки")
                sys.exit(0)

        else:
            print(f"Ошибка: {args.input} не является файлом или директорией")
            sys.exit(1)

        # Показываем распознанный текст если запрошено
        if args.show_text:
            for inv in invoices:
                print(f"\n--- Текст из {inv.source_file} ---")
                print(inv.raw_text)
                print("--- Конец текста ---\n")

        # Форматируем вывод
        output = format_output(invoices, args.format)

        # Сохраняем или выводим
        if args.output:
            output_path = Path(args.output)
            output_path.write_text(output, encoding='utf-8')
            logger.info(f"Результаты сохранены в: {args.output}")
        else:
            print(output)

    except FileNotFoundError as e:
        print(f"Ошибка: {e}")
        sys.exit(1)

    except ValueError as e:
        print(f"Ошибка: {e}")
        sys.exit(1)

    except Exception as e:
        logger.exception("Непредвиденная ошибка")
        print(f"Ошибка: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
