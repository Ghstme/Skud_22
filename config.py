from pathlib import Path

# Корневая папка проекта
BASE_DIR = Path(__file__).parent

# Папки проекта
BOT_DIR = BASE_DIR / "Bot"
ADMIN_DIR = BASE_DIR / "skud_admin"
DATA_DIR = BASE_DIR / "data"

# Файлы данных (в папке data)
SOB_FILE = str(DATA_DIR / "GuardLight.sob")
TOKENS_FILE = str(DATA_DIR / "tokens.csv")
LAST_FILE = str(DATA_DIR / "last_processed.txt")
STATUS_FILE = str(DATA_DIR / "status.json")
MESSAGE_LOG_FILE = str(DATA_DIR / "messages_sent.jsonl")
BOT_LOG_FILE = str(DATA_DIR / "bot.log")
ENV_FILE = str(DATA_DIR / ".env")

# Настройки
CHECK_INTERVAL = 3

# Файлы интерфейса
ADMIN_STYLE_FILE = str(ADMIN_DIR / "resources" / "style.qss")
ADMIN_UI_FILE = str(ADMIN_DIR / "ui" / "main_window.ui")