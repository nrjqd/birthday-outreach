import csv
import json
import re
import shutil
import subprocess
import sys
from config import CSV_PATH, KEYS_PATH, SHEET_NAME, SPREADSHEET_ID


def norm_brand(s: str) -> str:
    return re.sub(r"\s+", "", (s or "").strip().lower())


def rebuild_keys() -> dict:
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    emails = sorted({r[5].strip().lower() for r in rows[1:] if len(r) > 5 and r[5].strip()})
    brands = sorted({norm_brand(r[1]) for r in rows[1:] if len(r) > 1 and r[1].strip()})
    obj = {"total_rows": max(0, len(rows) - 1), "emails": emails, "brands": brands}
    KEYS_PATH.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return obj


def pull():
    gsheets = shutil.which("gsheets")
    assert gsheets, "gsheets CLI not found on PATH. Please install/connect the Google Sheets plugin."
    cmd = [
        gsheets, "readonly", "export",
        SPREADSHEET_ID, str(CSV_PATH),
        "--format", "csv",
        "--sheet", SHEET_NAME,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if res.returncode != 0:
        print(res.stderr or res.stdout, file=sys.stderr)
        sys.exit(res.returncode)
    keys = rebuild_keys()
    print(f"PULLED {keys['total_rows']} rows from Google Sheet '{SHEET_NAME}' -> {CSV_PATH}")


def push():
    gsheets = shutil.which("gsheets")
    assert gsheets, "gsheets CLI not found on PATH. Please install/connect the Google Sheets plugin."
    assert CSV_PATH.exists(), f"Missing CSV file: {CSV_PATH}"
    cmd = [
        gsheets, "mutate", "import-csv",
        SPREADSHEET_ID, str(CSV_PATH),
        "--sheet", SHEET_NAME,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if res.returncode != 0:
        print(res.stderr or res.stdout, file=sys.stderr)
        sys.exit(res.returncode)
    print(res.stdout.strip() or f"PUSHED {CSV_PATH} -> Google Sheet '{SHEET_NAME}'")


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "pull"
    if action == "pull":
        pull()
    elif action == "push":
        push()
    elif action == "keys":
        k = rebuild_keys()
        print(f"Rebuilt keys: {k['total_rows']} rows")
    else:
        print("Usage: python sync_sheets.py [pull|push|keys]")
        sys.exit(1)
