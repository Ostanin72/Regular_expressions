import csv
import re
from typing import List


# ------------------------------------------------------------
# 1. Функция для нормализации ФИО из первых трёх столбцов
# ------------------------------------------------------------
def normalize_fio(contact: List[str]) -> None:
    """
    Объединяет непустые части из первых трёх столбцов,
    разбивает по пробелам и распределяет обратно по трём полям.
    """
    parts = [x.strip() for x in contact[:3] if x and x.strip()]
    fio = " ".join(parts).split()
    # Заполняем поля, дополняя пустыми строками при необходимости
    contact[0] = fio[0] if len(fio) > 0 else ""
    contact[1] = fio[1] if len(fio) > 1 else ""
    contact[2] = fio[2] if len(fio) > 2 else ""


# ------------------------------------------------------------
# 2. Функция для форматирования телефонного номера
# ------------------------------------------------------------
def format_phone(raw_phone: str) -> str:
    """
    Приводит российский номер телефона к виду +7(XXX)XXX-XX-XX
    и добавляет добавочный номер (доб.XXXX), если есть.
    """
    if not raw_phone:
        return ""

    # Улучшенное регулярное выражение:
    #   +7 или 8 в начале (опционально)
    #   код (3 цифры) с возможными скобками/дефисами/пробелами
    #   основная часть: 3, 2, 2 цифры с разделителями
    #   добавочный: доб., доб, доб.XXXX, доб XXXX
    pattern = re.compile(
        r"(\+7|8)?[\s\(-]*(\d{3})[\s\)-]*(\d{3})[\s-]*(\d{2})[\s-]*(\d{2})"
        r"(?:\s*\(?\s*(?:доб\.?|доб|ext\.?)\s*(\d+)\s*\)?)?",
        re.IGNORECASE
    )
    match = pattern.search(raw_phone)
    if not match:
        # Если номер не распознан, возвращаем как есть
        return raw_phone

    # groups: 1: код страны, 2: код города, 3,4,5: остальные цифры,
    # 6: добавочный
    # country = match.group(1)  # +7 или 8
    area = match.group(2)     # 3 цифры кода
    part1 = match.group(3)    # 3 цифры
    part2 = match.group(4)    # 2 цифры
    part3 = match.group(5)    # 2 цифры
    extension = match.group(6)  # добавочный (если есть)

    # Если нет кода страны или это 8, заменяем на +7
    main_phone = f"+7({area}){part1}-{part2}-{part3}"
    if extension:
        return f"{main_phone} доб.{extension}"
    return main_phone


# ------------------------------------------------------------
# 3. Функция для слияния двух записей (приоритет – более полное значение)
# ------------------------------------------------------------
def merge_contacts(existing: List[str], new: List[str]) -> List[str]:
    """
    Объединяет две записи одунакового человека (по фамилии и имени).
    Если поле в existing пустое, берётся из new.
    Если оба непустые и разные, выбирается более длинное (как более полное).
    """
    merged = existing[:]  # копия
    for i in range(len(new)):
        if i >= len(merged):
            merged.append(new[i])
        else:
            if not merged[i] and new[i]:
                merged[i] = new[i]
            elif merged[i] and new[i] and merged[i] != new[i]:
                # Конфликт: выбираем более длинное значение
                if len(new[i]) > len(merged[i]):
                    merged[i] = new[i]
    return merged


# ------------------------------------------------------------
# 4. Основная логика обработки файла
# ------------------------------------------------------------
def process_phonebook(input_filename: str = "phonebook_raw.csv",
                      output_filename: str = "phonebook.csv") -> None:
    # Чтение исходного файла
    with open(input_filename, "r", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter=",")
        rows = list(reader)

    if not rows:
        print("Файл пуст.")
        return

    # Определяем, есть ли заголовок (поиск типичных слов в первой строке)
    header = None
    data_start_index = 0
    first_row = rows[0]
    header_keywords = {
        "фамилия", "имя", "отчество", "телефон", "email",
        "lastname", "firstname", "phone"
    }
    # Если первая строка содержит хотя бы одно ключевое слово
    # (по-любому регистру)
    if any(any(
            kw in cell.lower() for kw in header_keywords
            ) for cell in first_row if cell):
        header = first_row
        data_start_index = 1

    # Данные начинаются с data_start_index
    contacts_list = rows[data_start_index:] if header else rows

    # 4.1 Нормализация ФИО
    for contact in contacts_list:
        normalize_fio(contact)

    # 4.2 Форматирование телефонов (поле 5 – индекс телефона)
    for contact in contacts_list:
        if len(contact) > 5:
            contact[5] = format_phone(contact[5])

    # 4.3 Слияние дубликатов по (фамилия, имя)
    merged_dict = {}
    for contact in contacts_list:
        key = (contact[0].strip(), contact[1].strip())
        if not key[0] or not key[1]:
            # Если нет ни фамилии, ни имени – сохраняем как есть,
            # но лучше пропустить? Оставим.
            # Для таких записей используем уникальный ключ на основе
            # всего контакта
            key = tuple(contact)
        if key not in merged_dict:
            merged_dict[key] = contact
        else:
            merged_dict[key] = merge_contacts(merged_dict[key], contact)

    new_contacts_list = list(merged_dict.values())

    # 4.4 Запись результата
    with open(output_filename, "w", encoding="utf-8", newline='') as f:
        writer = csv.writer(f, delimiter=",")
        if header:
            writer.writerow(header)
        writer.writerows(new_contacts_list)

    print(f"Готово! Обработано {len(contacts_list)} записей, "
          f"после слияния — {len(new_contacts_list)}. "
          f"Результат в '{output_filename}'.")


# ------------------------------------------------------------
# 5. Точка входа
# ------------------------------------------------------------
if __name__ == "__main__":
    process_phonebook()
