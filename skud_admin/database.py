"""
Модуль для работы с данными
"""

import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict
import socket

# ============================================
# ПРОВЕРКА ИНТЕРНЕТА
# ============================================

def is_internet_available() -> bool:
    """Проверяет доступность интернета"""
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        return True
    except OSError:
        return False


class Database:
    """Класс для работы с данными"""

    def __init__(self, sob_file: str, tokens_file: str, last_file: str, status_file: str, bot_token: str = None):
        self.sob_file = Path(sob_file)
        self.tokens_file = Path(tokens_file)
        self.last_file = Path(last_file)
        self.status_file = Path(status_file)
        self.bot_token = bot_token

        logging.info(f"📁 Путь к tokens.csv: {self.tokens_file}")
        logging.info(f"📁 Файл существует: {self.tokens_file.exists()}")

        if self.bot_token:
            logging.info(f"✅ Токен бота загружен: {self.bot_token[:10]}...")
        else:
            logging.warning("⚠️ Токен бота НЕ ЗАГРУЖЕН!")

    def get_tokens(self) -> List[Dict]:
        """Получение списка токенов"""
        if not self.tokens_file.exists():
            logging.warning(f"⚠️ Файл токенов не найден: {self.tokens_file}")
            return []

        tokens = []
        try:
            with open(self.tokens_file, 'r', encoding='utf-8') as f:
                # Читаем заголовки
                reader = csv.DictReader(f, delimiter=',')
                fieldnames = reader.fieldnames
                logging.info(f"📋 Заголовки CSV: {fieldnames}")

                for row in reader:
                    token_data = {
                        'token': row.get('token', '').strip(),
                        'card': row.get('card_number', '').strip(),
                        'name': row.get('child_name', '').strip(),
                        'class': row.get('child_class', '').strip(),
                        'parent_id': row.get('parent_chat_id', '').strip()
                    }
                    tokens.append(token_data)
                    logging.info(f"📝 Загружен токен: {token_data}")

            logging.info(f"✅ Загружено {len(tokens)} токенов")
        except Exception as e:
            logging.error(f"❌ Ошибка чтения токенов: {e}")
            return []

        return tokens

    def get_stats(self) -> Dict:
        """Получение статистики"""
        stats = {
            'parents': 0,
            'children': 0,
            'tokens': 0,
            'today': 0,
            'last_read': None,
            'internet': 'unknown'
        }

        tokens = self.get_tokens()
        stats['tokens'] = len(tokens)

        children = set()
        parents = set()
        for token in tokens:
            if token.get('name'):
                children.add(token['name'])
            if token.get('parent_id'):
                parents.add(token['parent_id'])

        stats['children'] = len(children)
        stats['parents'] = len(parents)

        if self.last_file.exists():
            try:
                with open(self.last_file, 'r') as f:
                    content = f.read().strip()
                    if content:
                        dt = datetime.fromisoformat(content)
                        stats['last_read'] = dt.strftime('%d.%m.%Y %H:%M:%S')
            except:
                pass

        # Простая проверка интернета
        if is_internet_available():
            stats['internet'] = 'online'
        else:
            stats['internet'] = 'offline'

        stats['today'] = self.get_today_entries()

        return stats

    def get_today_entries(self) -> int:
        """Количество проходов за сегодня"""
        if not self.sob_file.exists():
            return 0

        today = datetime.now().strftime('%d.%m.%Y')
        count = 0

        try:
            with open(self.sob_file, 'r', encoding='utf-8') as f:
                for line in f.readlines()[1:]:
                    if not line.strip():
                        continue
                    parts = line.split(';')
                    if len(parts) >= 1:
                        date = parts[0].strip('"')
                        if date == today:
                            count += 1
        except:
            pass

        return count

    def get_last_entries(self, limit: int = 20) -> List[Dict]:
        """Получение последних записей из .sob"""
        if not self.sob_file.exists():
            return []

        entries = []
        try:
            with open(self.sob_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()[1:]
                for line in lines[-limit:]:
                    if not line.strip():
                        continue
                    parts = [p.strip('"') for p in line.strip().split(';')]
                    if len(parts) >= 10:
                        entries.append({
                            'date': parts[0],
                            'time': parts[1],
                            'card': parts[2],
                            'name': f"{parts[4]} {parts[5]}".strip(),
                            'class': parts[3],
                            'event': parts[9],
                            'cod': parts[8]
                        })
        except:
            pass

        return entries

    @staticmethod
    def is_internet_available():
        """Статический метод для проверки интернета"""
        return is_internet_available()