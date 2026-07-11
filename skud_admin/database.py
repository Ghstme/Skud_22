import csv
from datetime import datetime
from pathlib import Path
from typing import List, Dict
import socket


def is_internet_available() -> bool:
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        return True
    except OSError:
        return False


class Database:
    def __init__(self, sob_file: str, tokens_file: str, last_file: str, status_file: str, bot_token: str = None):
        self.sob_file = Path(sob_file)
        self.tokens_file = Path(tokens_file)
        self.last_file = Path(last_file)
        self.status_file = Path(status_file)
        self.bot_token = bot_token

    def get_tokens(self) -> List[Dict]:
        if not self.tokens_file.exists():
            return []

        tokens = []
        try:
            with open(self.tokens_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f, delimiter=',')
                for row in reader:
                    tokens.append({
                        'token': row.get('token', '').strip(),
                        'card': row.get('card_number', '').strip(),
                        'name': row.get('child_name', '').strip(),
                        'class': row.get('child_class', '').strip(),
                        'parent_id': row.get('parent_chat_id', '').strip()
                    })
        except Exception:
            return []
        return tokens

    def get_stats(self) -> Dict:
        tokens = self.get_tokens()
        stats = {
            'tokens': len(tokens),
            'parents': len({t['parent_id'] for t in tokens if t.get('parent_id')}),
            'children': len({t['name'] for t in tokens if t.get('name')}),
            'today': self.get_today_sent_messages(),
            'last_read': None,
            'internet': 'online' if is_internet_available() else 'offline'
        }

        if self.last_file.exists():
            try:
                with open(self.last_file, 'r') as f:
                    content = f.read().strip()
                    if content:
                        stats['last_read'] = datetime.fromisoformat(content).strftime('%d.%m.%Y %H:%M:%S')
            except:
                pass

        return stats

    def get_today_sent_messages(self) -> int:
        from message_log import count_today_messages
        return count_today_messages()

    def record_sent_message(self, chat_id, msg_type='admin'):
        from message_log import record_sent_message
        record_sent_message(chat_id, msg_type)

    def get_today_entries(self) -> int:
        if not self.sob_file.exists():
            return 0

        today = datetime.now().strftime('%d.%m.%Y')
        try:
            with open(self.sob_file, 'r', encoding='utf-8') as f:
                return sum(1 for line in f.readlines()[1:]
                           if line.strip() and line.split(';')[0].strip('"') == today)
        except:
            return 0

    def get_last_entries(self, limit: int = 20) -> List[Dict]:
        if not self.sob_file.exists():
            return []

        try:
            with open(self.sob_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()[1:]
                entries = []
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
                return entries
        except:
            return []

    @staticmethod
    def is_internet_available():
        return is_internet_available()
