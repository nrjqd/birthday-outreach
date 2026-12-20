import csv
import glob
import json
import os
import sys
from pathlib import Path
from config import BODIES_DIR, CSV_PATH, WAVES_DIR
from sync_sheets import norm_brand, rebuild_keys


def format_greeting(brand: str, salutation: str = "") -> str:
    sal = (salutation or f"{brand} 品牌與行銷團隊").strip()
    if sal.endswith("您好：") or sal.endswith("您好:"):
        return sal
    if sal.endswith("您好"):
        return f"{sal}："
    return f"您好，{sal}："


def build_existing_bday_body(brand: str, salutation: str = "", bday_src: str = "", custom_line: str = "") -> str:
    greeting = format_greeting(brand, salutation)
    cl = (custom_line or "").strip()
    if not cl:
        bday = (bday_src or "會員生日專屬優惠").strip()
        cl = f"我們注意到貴品牌提供「{bday}」等常態壽星專屬禮遇，希望能整理分享給正在尋找慶生去處與優惠的讀者。"

    return (
        f"{greeting}\n\n"
        f"我們是「Birthday Selection 生日優惠情報站」，致力於整理台灣各品牌的生日優惠資訊，讓消費者更方便查詢生日專屬優惠、活動內容及領取方式。\n\n"
        f"官方網站：\n"
        f"https://birthday.forisexp.com/\n\n"
        f"希望透過資訊整理及社群分享，協助消費者認識貴品牌的生日優惠，並引導有興趣的消費者前往貴品牌官方網站或門市。\n\n"
        f"{cl}\n\n"
        f"因此，希望向貴品牌申請以下使用授權：\n\n"
        f"・品牌名稱及 Logo\n"
        f"・官方公開的生日優惠活動圖片\n"
        f"・生日優惠內容及活動相關資訊\n"
        f"・於本站及 Instagram 社群刊登上述資訊\n\n"
        f"我們將標示資訊來源、提供官方連結，並尊重貴品牌的素材使用規範，不以官方合作夥伴名義進行宣傳。\n\n"
        f"若貴品牌有指定的素材、刊登規範或授權申請流程，也歡迎提供相關資訊。\n\n"
        f"若此信箱非相關業務承辦窗口，也煩請協助轉交行銷、公關或品牌管理部門。\n\n"
        f"期待有機會協助貴品牌增加生日優惠活動的曝光，感謝您的閱讀與回覆。\n\n"
        f"祝 商祺\n\n"
        f"Birthday Selection\n"
        f"生日優惠情報站\n"
        f"https://birthday.forisexp.com/\n"
    )


def build_invite_launch_body(brand: str, salutation: str = "", industry: str = "", custom_line: str = "") -> str:
    greeting = format_greeting(brand, salutation)
    cl = (custom_line or "").strip()
    if not cl:
        ind = (industry or "品牌特色").strip()
        cl = f"我們非常欣賞 {brand} 在「{ind}」累積的好口碑與質感體驗，非常適合作為許多讀者慶生、聚會或挑選生日禮物的首選。"

    return (
        f"{greeting}\n\n"
        f"我們是「Birthday Selection 生日優惠情報站」，致力於收錄與推廣台灣各品牌的生日專屬優惠資訊，幫助壽星與親友快速找到值得前往慶祝或消費的優質店家，並直接導流至品牌官網與門市。\n\n"
        f"官方網站：\n"
        f"https://birthday.forisexp.com/\n\n"
        f"{cl}\n\n"
        f"由於目前在公開頁面尚未查詢到貴品牌的常態生日優惠活動，因此誠摯寫信詢問：若貴品牌願意為「當月或當日壽星」提供一項簡單專屬禮遇（例如：內用消費贈飲品或小點、壽星小折扣、生日購物金、預約加贈小禮等，規則與門檻皆可由貴品牌全權自訂），我們非常樂意將貴品牌收錄進情報站與 Instagram 社群免費曝光宣傳！\n\n"
        f"若貴品牌有意願參與或近期已有不定期／新規劃的壽星方案，歡迎直接回信告訴我們以下資訊：\n\n"
        f"・壽星專屬優惠內容、適用條件與領取方式\n"
        f"・是否同意我們刊登品牌名稱、Logo 與官方公開活動圖文並附上官方導流連結\n\n"
        f"本站純粹協助品牌免費整理導流，不收取任何上架費或抽成，也尊重貴品牌的所有素材使用規範。\n\n"
        f"若此信箱非相關業務承辦窗口，也煩請協助轉交店長、行銷或品牌負責人，感謝您的閱讀與時間！\n\n"
        f"祝 商祺\n\n"
        f"Birthday Selection\n"
        f"生日優惠情報站\n"
        f"https://birthday.forisexp.com/\n"
    )


def regen_missing_bodies(rows: list[list[str]]) -> int:
    created = 0
    for r in rows[1:]:
        if len(r) < 13 or r[12].strip() != "待分批寄送":
            continue
        rid = r[0].strip()
        body_path = BODIES_DIR / f"body_{rid}.txt"
        if body_path.exists():
            continue
        brand = r[1].strip()
        industry = r[3].strip() if len(r) > 3 else ""
        bday_src = r[9].strip() if len(r) > 9 else ""
        priority = r[10].strip() if len(r) > 10 else ""
        has_bday = ("已有生日優惠" in priority) or (bool(bday_src) and "尚無公開" not in bday_src and "邀約" not in priority)
        if has_bday:
            txt = build_existing_bday_body(brand=brand, bday_src=bday_src)
        else:
            txt = build_invite_launch_body(brand=brand, industry=industry)
        body_path.write_text(txt, encoding="utf-8")
        created += 1
    return created


def merge_wave_files() -> dict:
    assert CSV_PATH.exists(), f"Missing {CSV_PATH}. Run 'python sync_sheets.py pull' first."
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))

    existing = rows[1:]
    max_id = max((int(r[0]) for r in existing if r and r[0].isdigit()), default=0)
    seen_emails = {r[5].strip().lower() for r in existing if len(r) > 5 and r[5].strip()}
    seen_brands = {norm_brand(r[1]) for r in existing if len(r) > 1 and r[1].strip()}

    wave_files = sorted(glob.glob(str(WAVES_DIR / "*.json")))
    added = 0
    skipped = 0
    bday_cnt = 0
    invite_cnt = 0
    per_file = {}

    for fp in wave_files:
        fname = os.path.basename(fp)
        data = json.loads(Path(fp).read_text(encoding="utf-8"))
        f_added = 0
        for item in data:
            em = (item.get("email") or "").strip().lower()
            br = (item.get("brand") or item.get("name") or "").strip()
            nb = norm_brand(br)
            if not em or "@" not in em or not br or em in seen_emails or nb in seen_brands:
                skipped += 1
                continue
            seen_emails.add(em)
            seen_brands.add(nb)

            has_bday = bool(item.get("has_bday", False))
            if has_bday:
                subj = f"【品牌素材使用授權申請】Birthday Selection 生日優惠情報站 × {br}"
                body = build_existing_bday_body(br, item.get("salutation", ""), item.get("bday_src", ""), item.get("custom_line", ""))
                priority = "中（雲端批次 已有生日優惠）"
                bday_cnt += 1
            else:
                subj = f"【生日優惠免費導流曝光邀約】Birthday Selection 生日優惠情報站 × {br}"
                body = build_invite_launch_body(br, item.get("salutation", ""), item.get("industry", ""), item.get("custom_line", ""))
                priority = "中（雲端批次 邀約推出生日優惠）"
                invite_cnt += 1

            max_id += 1
            rid = str(max_id)
            (BODIES_DIR / f"body_{rid}.txt").write_text(body, encoding="utf-8")

            new_row = [
                rid,
                br,
                (item.get("group") or br).strip(),
                (item.get("industry") or "台灣品牌／店家").strip(),
                (item.get("web") or "").strip(),
                (item.get("email") or "").strip(),
                (item.get("dept") or "官方公開信箱").strip(),
                (item.get("email_src") or item.get("web") or "").strip(),
                (item.get("verify") or "已查證官網公開信箱（雲端自動拓展）").strip(),
                (item.get("bday_src") or ("尚無公開常態生日優惠（邀約共推壽星專屬方案）" if not has_bday else "")).strip(),
                priority,
                subj,
                "待分批寄送",
                "",
                "",
                "",
                "已建檔待寄（避開24小時寄信上限）",
                "待確認",
                "待確認",
                "待確認",
                "待確認",
                "待確認",
                "",
                "",
                (item.get("note") or f"雲端自動新增（{'既有優惠授權' if has_bday else '邀約推出生日方案'}）").strip(),
            ]
            rows.append(new_row)
            added += 1
            f_added += 1
        per_file[fname] = f_added

    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)

    keys = rebuild_keys()
    return {
        "per_file": per_file,
        "added": added,
        "existing_bday": bday_cnt,
        "invite_launch": invite_cnt,
        "skipped": skipped,
        "total_rows": keys["total_rows"],
    }


if __name__ == "__main__":
    if "--regen-missing" in sys.argv:
        with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        print(f"Regenerated missing body files: {regen_missing_bodies(rows)}")
    else:
        print(json.dumps(merge_wave_files(), ensure_ascii=False, indent=2))
