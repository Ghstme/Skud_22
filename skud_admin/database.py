"""
Модуль для работы с данными
"""

import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict
import requests

# ============================================
# ПРОВЕРКА СТАТУСА БОТА
# ============================================

def is_bot_online(token: str) -> bool:
    """
    Проверяет, отвечает ли бот через API MAX

    Args:
        token (str): Токен бота

    Returns:
        bool: True если бот онлайн, False если нет
    """
    if not token:
        logging.warning("⚠️ Токен не передан для проверки")
        return False

    # Правильные эндпоинты для MAX API
    urls_and_headers = [
        # Вариант 1: GET /updates (Long Polling) — всегда работает, если бот активен
        {
            "url": f"https://platform-api2.max.ru/updates",
            "headers": {"Authorization": token},
            "params": {"limit": 1, "timeout": 1}
        },
        # Вариант 2: GET /messages — проверка доступности API
        {
            "url": f"https://platform-api2.max.ru/messages",
            "headers": {"Authorization": token},
            "params": {"limit": 1}
        },
        # Вариант 3: Старый API с токеном в URL (может еще работать)
        {
            "url": f"https://api.max.me/bot{token}/getMe",
            "headers": {},
            "params": {}
        },
        # Вариант 4: platform-api2 с токеном в URL
        {
            "url": f"https://platform-api2.max.ru/bot{token}/getMe",
            "headers": {},
            "params": {}
        },
    ]

    for attempt, config in enumerate(urls_and_headers, 1):
        try:
            url = config["url"]
            headers = config.get("headers", {})
            params = config.get("params", {})

            logging.info(f"🔍 Попытка {attempt}: {url}")

            if headers:
                logging.info(f"   Заголовки: {headers}")
            if params:
                logging.info(f"   Параметры: {params}")

            response = requests.get(url, headers=headers, params=params, timeout=10)

            logging.info(f"📊 Статус: {response.status_code}")

            # 200 OK — бот работает
            if response.status_code == 200:
                logging.info(f"✅ Бот отвечает на {url}")
                return True

            # 401 — неверный токен
            elif response.status_code == 401:
                logging.warning(f"⚠️ Ошибка авторизации (401) для {url}")

            # 404 — эндпоинт не найден (пробуем следующий)
            elif response.status_code == 404:
                logging.warning(f"⚠️ Эндпоинт не найден (404) для {url}")

            # 429 — слишком много запросов
            elif response.status_code == 429:
                logging.warning(f"⚠️ Слишком много запросов (429) для {url}")

            else:
                logging.warning(f"⚠️ HTTP {response.status_code} для {url}")
                if response.text and len(response.text) < 500:
                    logging.warning(f"   Ответ: {response.text[:200]}")

        except requests.exceptions.Timeout:
            logging.warning(f"⏰ Таймаут: {url}")
        except requests.exceptions.ConnectionError:
            logging.warning(f"🔌 Ошибка соединения: {url}")
        except Exception as e:
            logging.error(f"❌ Ошибка: {e}")

    return False


class Database:
    """Класс для работы с данными"""

    def __init__(self, sob_file: str, tokens_file: str, last_file: str, status_file: str, bot_token: str = None):
        self.sob_file = sob_file
        self.tokens_file = tokens_file
        self.last_file = last_file
        self.status_file = status_file
        self.bot_token = bot_token

        if self.bot_token:
            logging.info(f"✅ Токен бота загружен: {self.bot_token[:10]}...")
        else:
            logging.warning("⚠️ Токен бота НЕ ЗАГРУЖЕН!")

    def get_tokens(self) -> List[Dict]:
        """Получение списка токенов"""
        if not Path(self.tokens_file).exists():
            return []

        tokens = []
        try:
            with open(self.tokens_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    tokens.append({
                        'token': row.get('token', '').strip(),
                        'card': row.get('card_number', '').strip(),
                        'name': row.get('child_name', '').strip(),
                        'class': row.get('child_class', '').strip(),
                        'parent_id': row.get('parent_chat_id', '').strip()
                    })
        except Exception as e:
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
            'status': 'unknown'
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

        if Path(self.last_file).exists():
            try:
                with open(self.last_file, 'r') as f:
                    content = f.read().strip()
                    if content:
                        dt = datetime.fromisoformat(content)
                        stats['last_read'] = dt.strftime('%d.%m.%Y %H:%M:%S')
            except:
                pass

        # 👇 ПРОВЕРКА СТАТУСА БОТА
        if self.bot_token:
            # Проверяем интернет
            import socket
            try:
                socket.create_connection(("8.8.8.8", 53), timeout=3)
                internet_ok = True
            except OSError:
                internet_ok = False
                logging.warning("🌐 Нет доступа к интернету!")

            if not internet_ok:
                stats['status'] = 'no_internet'
            else:
                if is_bot_online(self.bot_token):
                    stats['status'] = 'online'
                else:
                    stats['status'] = 'offline'
        else:
            stats['status'] = 'no_token'
            logging.warning("⚠️ Токен не передан в Database")

        stats['today'] = self.get_today_entries()

        return stats

    def get_today_entries(self) -> int:
        """Количество проходов за сегодня"""
        if not Path(self.sob_file).exists():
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
        if not Path(self.sob_file).exists():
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