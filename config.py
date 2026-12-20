from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
BODIES_DIR = BASE_DIR / "bodies"
WAVES_DIR = BASE_DIR / "waves"

DATA_DIR.mkdir(parents=True, exist_ok=True)
BODIES_DIR.mkdir(parents=True, exist_ok=True)
WAVES_DIR.mkdir(parents=True, exist_ok=True)

CSV_PATH = DATA_DIR / "brands.csv"
KEYS_PATH = DATA_DIR / "existing_keys.json"

SPREADSHEET_ID = "1uFDcrjUyrZAuT0ZKJO5QpL735dFiCeNYQ5okG7fImB0"
SHEET_NAME = "品牌授權管理"

# Consumer Gmail hard cap is 500 emails / rolling 24h.
# Keep 80-email safety buffer for manual replies and bounce retries.
DAILY_SAFE_CAP = 420
MIN_QUEUE_THRESHOLD = 300
# 0 表示不設上限，只要待寄名單不足就持續尋找新店家
TARGET_TOTAL_BRANDS = 0
