"""
Скрипт для добавления тестовых записей в .sob файл
Добавляет 5 записей с текущим временем
"""

import sys
from pathlib import Path

# Добавляем путь к корню проекта
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import SOB_FILE, TOKENS_FILE
from datetime import datetime, timedelta
import csv
import random

# ============================================
# НАСТРОЙКИ
# ============================================

# Количество записей для добавления
RECORDS_COUNT = 5  # 5 записей


def load_children():
    """Загружает детей из tokens.csv"""
    children = []
    if not Path(TOKENS_FILE).exists():
        print(f"❌ Файл {TOKENS_FILE} не найден!")
        # Тестовые данные
        return [
            {'card': '64953', 'name': 'Алёна Иващенко', 'class': '6В'},
            {'card': '22500', 'name': 'Яна Кайгородова', 'class': '9Б'},
            {'card': '45455', 'name': 'Денис Бакаринцев', 'class': 'сотр'},
        ]

    with open(TOKENS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            children.append({
                'card': row['card_number'].strip(),
                'name': row['child_name'].strip(),
                'class': row['child_class'].strip()
            })
    return children


def generate_record(child, pass_time, pass_type='in'):
    """
    Генерирует ОДНУ запись прохода

    Args:
        child (dict): Данные ребенка
        pass_time (datetime): Время прохода
        pass_type (str): 'in' - вход, 'out' - выход

    Returns:
        str: Строка для добавления в .sob файл
    """
    card = child['card']
    name_parts = child['name'].split()

    if len(name_parts) >= 2:
        fam = name_parts[0]
        name = ' '.join(name_parts[1:])
    else:
        fam = child['name']
        name = ""

    # Направление
    if pass_type == 'in':
        direction = "Вход"
    else:
        direction = "Выход"

    # Формируем строку
    return (
        f'"{pass_time.strftime("%d.%m.%Y")}";'
        f'"{pass_time.strftime("%H:%M:%S")}";'
        f'{card};'
        f'"Класс {child["class"]}";'
        f'"{fam}";'
        f'"{name}";'
        f'"cid_{card}";'
        f'"({card[:3]},{card})";'
        f'5;'
        f'"{direction} по карте разрешен"'
    )


def add_records():
    """Главная функция добавления записей"""
    print("=" * 60)
    print("📝 ДОБАВЛЕНИЕ ТЕСТОВЫХ ЗАПИСЕЙ")
    print("=" * 60)

    # Загружаем детей
    children = load_children()
    if not children:
        print("❌ Нет детей для добавления!")
        return

    print(f"\n👨‍👩‍👧‍👦 Найдено детей: {len(children)}")

    # Проверяем существование .sob файла
    sob_path = Path(SOB_FILE)
    if not sob_path.exists():
        sob_path.parent.mkdir(parents=True, exist_ok=True)
        with open(SOB_FILE, 'w', encoding='utf-8') as f:
            f.write('DATE;TIME;CTRL;DEPART;FAM;NAME;SubNAME;CARD;Cod;Sobit\n')
        print(f"📁 Создан новый файл {SOB_FILE}")

    now = datetime.now()
    records_added = []

    # Добавляем записи
    for i in range(RECORDS_COUNT):
        # Выбираем случайного ребенка
        child = random.choice(children)

        # Время прохода: текущее время + i секунд (чтобы записи были разные)
        pass_time = now + timedelta(seconds=i * 2)

        # Случайно выбираем вход или выход
        pass_type = random.choice(['in', 'out'])

        record = generate_record(child, pass_time, pass_type)

        # Добавляем в файл
        with open(SOB_FILE, 'a', encoding='utf-8') as f:
            f.write('\n' + record)

        direction = "Вход" if pass_type == 'in' else "Выход"
        records_added.append({
            'time': pass_time,
            'name': child['name'],
            'direction': direction,
            'card': child['card']
        })

        print(f"✅ {i+1}. {child['name']} — {direction} в {pass_time.strftime('%H:%M:%S')}")

    print(f"\n🎉 Добавлено {len(records_added)} записей в {SOB_FILE}")
    print(f"📅 Время: {now.strftime('%d.%m.%Y %H:%M:%S')}")

    # Показываем последние строки файла
    print("\n📄 Последние 5 записей:")
    with open(SOB_FILE, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        for line in lines[-5:]:
            if line.strip():
                parts = line.split(';')
                if len(parts) >= 2:
                    date = parts[0].strip('"')
                    time = parts[1].strip('"')
                    event = parts[9].strip('"') if len(parts) > 9 else ''
                    print(f"  {date} {time} — {event}")

    print("\n💡 Чтобы бот отправил уведомления:")
    print("   Вариант 1: Удалить last_processed.txt")
    print("   Вариант 2: Дождаться, пока бот сам обработает (3 секунды)")
    print(f"   Путь: {Path(SOB_FILE).parent / 'last_processed.txt'}")


def main():
    """Главная функция"""
    print("\n📋 Настройки:")
    print(f"   Количество записей: {RECORDS_COUNT}")
    print("   Тип: случайные (вход/выход)")
    print("   Время: текущее + сдвиг\n")

    response = input("Добавить тестовые записи? (y/n): ")
    if response.lower() != 'y':
        print("❌ Отменено")
        return

    add_records()

if __name__ == '__main__':
    main()
