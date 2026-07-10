from pathlib import Path


# Корневая папка проекта
BASE_DIR = Path(__file__).parent

# Папки проекта
BOT_DIR = BASE_DIR / "Bot"
ADMIN_DIR = BASE_DIR / "skud_admin"

SOB_FILE = str(BOT_DIR / "GuardLight.sob")
TOKENS_FILE = str(BOT_DIR / "tokens.csv")
LAST_FILE = str(BOT_DIR / "last_processed.txt")
STATUS_FILE = str(BOT_DIR / "status.json")

ENV_FILE = str(BOT_DIR / ".env")

CHECK_INTERVAL = 3

ADMIN_STYLE_FILE = str(ADMIN_DIR / "resources" / "style.qss")
ADMIN_UI_FILE = str(ADMIN_DIR / "ui" / "main_window.ui")
