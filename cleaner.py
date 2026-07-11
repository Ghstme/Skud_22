import json
import shutil
from pathlib import Path
from datetime import datetime

from config import BOT_DIR


class LogCleaner:
    def __init__(self):
        self.bot_dir = Path(BOT_DIR)
        self.message_log = self.bot_dir / "messages_sent.jsonl"
        self.guard_log = self.bot_dir / "GuardLight.sob"
        self.last_clean_file = self.bot_dir / ".last_clean.json"

    def clean_message_log(self):
        if self.message_log.exists():
            shutil.copy2(self.message_log, self.message_log.with_suffix('.jsonl.bak'))
            self.message_log.write_text('', encoding='utf-8')

    def clean_guard_log(self):
        if self.guard_log.exists():
            shutil.copy2(self.guard_log, self.guard_log.with_suffix('.sob.bak'))
            lines = self.guard_log.read_text(encoding='utf-8').splitlines()
            self.guard_log.write_text((lines[0] + '\n') if lines else '', encoding='utf-8')

    def save_last_clean(self, msg_date, guard_date):
        self.last_clean_file.write_text(
            json.dumps({'message_log': msg_date, 'guard_log': guard_date}, indent=2),
            encoding='utf-8'
        )

    def load_last_clean(self):
        if self.last_clean_file.exists():
            return json.loads(self.last_clean_file.read_text(encoding='utf-8'))
        return {'message_log': None, 'guard_log': None}

    def run(self):
        now = datetime.now()
        last = self.load_last_clean()

        if last.get('message_log') != now.strftime('%Y-%m-%d'):
            if now.hour == 0 and now.minute == 0:
                self.clean_message_log()
            self.save_last_clean(now.strftime('%Y-%m-%d'), last.get('guard_log'))

        if now.weekday() == 2:  # Среда
            current_week = now.strftime('%Y-W%W')
            if last.get('guard_log', '')[:8] != current_week:
                if now.hour == 23 and now.minute == 59:
                    self.clean_guard_log()
                self.save_last_clean(last.get('message_log'), current_week)


if __name__ == "__main__":
    LogCleaner().run()
