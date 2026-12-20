import csv
import json
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

TW_TZ = timezone(timedelta(hours=8))
from config import BODIES_DIR, CSV_PATH, DAILY_SAFE_CAP, MIN_QUEUE_THRESHOLD, TARGET_TOTAL_BRANDS
from merge_waves import regen_missing_bodies
from sync_sheets import pull, push


def run_gmail(args: list[str], retries: int = 3):
    gmail = shutil.which("gmail")
    assert gmail, "gmail CLI not found on PATH. Please install/connect the Gmail plugin."
    res = None
    for att in range(retries):
        res = subprocess.run([gmail] + args, capture_output=True, text=True, encoding="utf-8")
        if res.returncode == 0:
            return res
        err = (res.stderr or res.stdout or "").lower()
        if any(k in err for k in ["403", "rate_limit", "quota"]):
            if "daily user sending quota" in err:
                break
            time.sleep(10)
            continue
        if any(k in err for k in ["502", "500", "bad gateway", "no such host", "eof", "timeout", "connection reset"]):
            time.sleep(3)
            continue
        break
    return res


def get_sent_last_24h() -> int:
    # Use exact Unix epoch (24h + 10min safety buffer) so Gmail checks a true rolling 24h window regardless of UTC/local TZ
    cutoff_epoch = int(time.time()) - (24 * 3600 + 600)
    res = run_gmail(["readonly", "search", f"in:sent after:{cutoff_epoch}", "--max", "500", "--json"])
    if res.returncode != 0:
        raise RuntimeError(f"Failed to query sent count: {res.stderr}")
    arr = json.loads(res.stdout) if res.stdout.strip().startswith("[") else []
    return len(arr)


def check_and_mark_bounces(rows: list[list[str]], days_back: int = 2) -> list[str]:
    since = (datetime.now() - timedelta(days=days_back)).strftime("%Y/%m/%d")
    query = f"in:inbox after:{since} (mailer-daemon OR postmaster OR Delivery OR Undeliverable OR failed)"
    res = run_gmail(["readonly", "read", query, "--max", "50"])
    if res.returncode != 0 or not res.stdout.strip():
        return []

    by_email = {r[5].strip().lower(): r for r in rows[1:] if len(r) > 5 and r[5].strip()}
    msgs = re.split(r"\n--- Message \d+ ---\n", res.stdout)
    today_str = datetime.now(TW_TZ).strftime("%Y-%m-%d")
    marked = []

    for block in msgs[1:]:
        if "Delivery Status Notification (Delay)" in block or "Delivery incomplete" in block:
            continue
        found_emails = re.findall(r"[\w\.\+\-]+@[\w\.\-]+\.[a-zA-Z]{2,}", block)
        for em in found_emails:
            eml = em.lower()
            if eml in by_email:
                r = by_email[eml]
                if r[12] != "退信失敗":
                    r[12] = "退信失敗"
                    r[15] = today_str
                    r[16] = "退信失敗"
                    note_msg = f"{today_str} 退信失敗（自動掃描偵測永久無法送達）"
                    if note_msg not in r[24]:
                        r[24] = f"{r[24].strip()}；{note_msg}" if r[24].strip() else note_msg
                    marked.append(f"[{r[0]}] {r[1]} <{eml}>")
    return marked


def backfill_thread_ids(rows: list[list[str]], today_str: str) -> int:
    need = [r for r in rows[1:] if len(r) > 14 and r[13] == today_str and not r[14].strip()]
    if not need:
        return 0

    existing_tids = {r[14].strip() for r in rows[1:] if len(r) > 14 and r[14].strip()}
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y/%m/%d")
    res = run_gmail(["readonly", "search", f"in:sent after:{yesterday}", "--max", "500", "--json"])
    if res.returncode != 0:
        return 0
    msgs = json.loads(res.stdout) if res.stdout.strip().startswith("[") else []
    todo = [m for m in msgs if m.get("threadId") not in existing_tids]

    def fetch_to(m):
        r = run_gmail(["readonly", "get", m["id"], "--json"], retries=5)
        if r.returncode != 0:
            return None
        obj = json.loads(r.stdout)
        hdrs = {h.get("name", "").lower(): h.get("value", "") for h in obj.get("payload", {}).get("headers", [])}
        to_addr = hdrs.get("to", "").strip().lower()
        if "<" in to_addr and ">" in to_addr:
            to_addr = to_addr.split("<", 1)[1].split(">", 1)[0].strip()
        return (to_addr, obj.get("threadId", ""))

    to_tid = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        for item in ex.map(fetch_to, todo):
            if item and item[0] and item[1]:
                to_tid[item[0]] = item[1]

    filled = 0
    for r in need:
        em = r[5].strip().lower()
        if em in to_tid:
            r[14] = to_tid[em]
            filled += 1
    return filled


def main():
    dry_run = "--dry-run" in sys.argv
    check_only = "--check-only" in sys.argv
    skip_pull = "--skip-pull" in sys.argv

    if not skip_pull:
        pull()

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))

    total_rows = max(0, len(rows) - 1)
    counts = dict(Counter(r[12] for r in rows[1:] if len(r) > 12))
    queued = [r for r in rows[1:] if len(r) > 12 and r[12] == "待分批寄送"]
    sent_24h = get_sent_last_24h()
    quota = max(0, DAILY_SAFE_CAP - sent_24h)

    bounces_before = check_and_mark_bounces(rows, days_back=2)
    if bounces_before and not dry_run:
        with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows(rows)

    status = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "total_rows": total_rows,
        "target_total": TARGET_TOTAL_BRANDS,
        "send_counts": counts,
        "queued_count": len(queued),
        "sent_last_24h": sent_24h,
        "daily_safe_cap": DAILY_SAFE_CAP,
        "remaining_safe_quota": quota,
        "bounces_marked_before_send": bounces_before,
        "needs_more_leads": (len(queued) < max(MIN_QUEUE_THRESHOLD, quota)) and (TARGET_TOTAL_BRANDS <= 0 or total_rows < TARGET_TOTAL_BRANDS),
    }

    if check_only or dry_run:
        status["mode"] = "dry_run" if dry_run else "check_only"
        status["would_send"] = min(len(queued), quota)
        print(json.dumps(status, ensure_ascii=False, indent=2))
        return

    # Ensure every queued row has a body file
    regen_cnt = regen_missing_bodies(rows)
    if regen_cnt:
        print(f"Generated {regen_cnt} missing email body files.", flush=True)

    # Prioritize existing birthday offers first
    queued.sort(key=lambda r: (0 if "已有生日優惠" in r[10] else 1, int(r[0]) if r[0].isdigit() else 999999))
    targets = queued[:quota]

    today_str = datetime.now(TW_TZ).strftime("%Y-%m-%d")
    followup_str = (datetime.now(TW_TZ) + timedelta(days=7)).strftime("%Y-%m-%d")
    sent_now = 0
    failed = []

    for idx, r in enumerate(targets, 1):
        rid = r[0].strip()
        em = r[5].strip()
        subj = r[11].strip().replace("%", "％").replace('"', "'")
        body_path = BODIES_DIR / f"body_{rid}.txt"
        if not body_path.exists():
            failed.append((rid, em, "Missing body file"))
            continue

        res = run_gmail(["mutate", "send", "--to", em, "--subject", subj, "--body-file", str(body_path), "--json"])
        if res.returncode != 0:
            err = (res.stderr or res.stdout or "").strip()
            failed.append((rid, em, err[:160]))
            if any(k in err.lower() for k in ["daily user sending quota", "user-rate limit", "quota exceeded", "429", "limit exceeded"]):
                print("Gmail quota limit reached; stopping cleanly.", flush=True)
                break
            continue

        r[12] = "已寄送"
        r[13] = today_str
        r[16] = "等待回覆"
        r[23] = followup_str
        sent_now += 1
        if sent_now <= 5 or sent_now % 25 == 0 or idx == len(targets):
            print(f"SENT [{sent_now}/{len(targets)}] id={rid}: {r[1]} <{em}>", flush=True)

        if sent_now % 10 == 0:
            with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
                csv.writer(f).writerows(rows)
        time.sleep(0.4)

    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)

    bounces_after = check_and_mark_bounces(rows, days_back=1)
    tids_filled = backfill_thread_ids(rows, today_str)

    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)

    push()

    final_counts = dict(Counter(r[12] for r in rows[1:] if len(r) > 12))
    result = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "sent_now": sent_now,
        "failed_now": len(failed),
        "bounces_marked": bounces_before + bounces_after,
        "thread_ids_filled": tids_filled,
        "final_counts": final_counts,
        "total_rows": total_rows,
        "target_total": TARGET_TOTAL_BRANDS,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
