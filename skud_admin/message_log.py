from datetime import datetime
from pathlib import Path
import json

try:
    from config import MESSAGE_LOG_FILE
except ImportError:
    MESSAGE_LOG_FILE = str(Path(__file__).parent.parent / "data" / "messages_sent.jsonl")


def _ensure_dir():
    Path(MESSAGE_LOG_FILE).parent.mkdir(parents=True, exist_ok=True)


def record_sent_message(chat_id, msg_type='admin'):
    _ensure_dir()
    entry = {
        "ts": datetime.now().isoformat(),
        "type": msg_type,
        "chat_id": str(chat_id)
    }
    with open(MESSAGE_LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')


def count_today_messages() -> int:
    if not Path(MESSAGE_LOG_FILE).exists():
        return 0
    today = datetime.now().date()
    count = 0
    try:
        with open(MESSAGE_LOG_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    ts = datetime.fromisoformat(data.get('ts', ''))
                    if ts.date() == today:
                        count += 1
                except:
                    continue
    except:
        pass
    return count