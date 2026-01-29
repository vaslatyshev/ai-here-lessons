# Invoice Extractor

Приложение для извлечения реквизитов из счетов контрагентов.

## Возможности

- Обработка PDF, RTF файлов и изображений (JPG, PNG и др.)
- Извлечение реквизитов:
  - ИНН (10 или 12 цифр)
  - ОГРН (13 цифр) / ОГРНИП (15 цифр)
  - Расчётный счёт (20 цифр)
  - Корреспондентский счёт (20 цифр)
  - БИК (9 цифр)
- Валидация контрольных сумм ИНН и ОГРН
- Пакетная обработка файлов
- Вывод в текстовом формате или JSON

## Установка

### 1. Установите зависимости Python

```bash
pip install -r requirements.txt
```

### 2. Установите Tesseract OCR (для обработки изображений)

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install tesseract-ocr tesseract-ocr-rus
```

**macOS:**
```bash
brew install tesseract tesseract-lang
```

**Windows:**
Скачайте установщик с [GitHub](https://github.com/UB-Mannheim/tesseract/wiki) и добавьте путь в PATH.

## Использование

### Командная строка

```bash
# Обработать PDF файл
python main.py invoice.pdf

# Обработать RTF файл
python main.py invoice.rtf

# Обработать изображение
python main.py invoice.jpg

# Обработать все файлы в папке
python main.py ./invoices/

# Рекурсивно обработать папку
python main.py ./invoices/ -r

# Сохранить результат в JSON
python main.py invoice.pdf -f json -o result.json

# Показать распознанный текст
python main.py invoice.jpg --show-text

# Подробный вывод
python main.py invoice.pdf -v
```

### Использование как библиотеки

```python
from invoice_extractor import InvoiceExtractor

# Создание экстрактора
extractor = InvoiceExtractor()

# Извлечение из файла
result = extractor.extract_from_file("invoice.pdf")

# Получение реквизитов
print(f"ИНН: {result.seller.inn}")
print(f"ОГРН: {result.seller.ogrn}")
print(f"Расчётный счёт: {result.seller.checking_account}")
print(f"Корр. счёт: {result.seller.correspondent_account}")

# Упрощённый вывод в виде словаря
details = extractor.extract_simple("invoice.pdf")
print(details)
# {'inn': '1234567890', 'ogrn': '1234567890123', ...}

# Вывод в JSON
print(result.to_json())

# Обработка директории
results = extractor.extract_from_directory("./invoices/", recursive=True)
for inv in results:
    print(f"{inv.source_file}: ИНН={inv.seller.inn}")
```

## Структура проекта

```
invoice_extractor/
├── __init__.py          # Экспорт публичного API
├── extractor.py         # Основной класс InvoiceExtractor
├── models.py            # Модели данных (InvoiceData, CompanyDetails)
├── patterns.py          # Регулярные выражения для реквизитов
├── pdf_reader.py        # Извлечение текста из PDF
├── rtf_reader.py        # Извлечение текста из RTF
└── image_reader.py      # OCR для изображений

main.py                  # CLI интерфейс
requirements.txt         # Зависимости
README.md               # Документация
```

## Поддерживаемые форматы

- **PDF**: `.pdf`
- **RTF**: `.rtf`
- **Изображения**: `.jpg`, `.jpeg`, `.png`, `.bmp`, `.tiff`, `.tif`, `.gif`

## Параметры командной строки

| Параметр | Описание |
|----------|----------|
| `input` | Путь к файлу или директории |
| `-o, --output` | Файл для сохранения результатов |
| `-f, --format` | Формат вывода: `text` (по умолчанию) или `json` |
| `-r, --recursive` | Рекурсивно обрабатывать поддиректории |
| `--no-validate` | Не проверять контрольные суммы ИНН/ОГРН |
| `--lang` | Языки для OCR (по умолчанию: `rus+eng`) |
| `-v, --verbose` | Подробный вывод |
| `--show-text` | Показать распознанный текст |

## Примеры вывода

### Текстовый формат

```
============================================================
Файл: invoice.pdf
============================================================

Реквизиты (продавец/получатель):
  ИНН: 7707083893
  ОГРН: 1027700132195
  Расчётный счёт: 40702810500000012345
  Корр. счёт: 30101810400000000225
  БИК: 044525225
```

### JSON формат

```json
[
  {
    "source_file": "invoice.pdf",
    "seller": {
      "ИНН": "7707083893",
      "ОГРН": "1027700132195",
      "Расчётный счёт": "40702810500000012345",
      "Корр. счёт": "30101810400000000225",
      "БИК": "044525225",
      "Название": null
    },
    "buyer": {
      "ИНН": null,
      "ОГРН": null,
      "Расчётный счёт": null,
      "Корр. счёт": null,
      "БИК": null,
      "Название": null
    }
  }
]
```

## Лицензия

MIT
