# Birthday Selection — 雲端自動化規則（Remote Agents）

本專案用於在 **Google Antigravity Remote Agents（雲端環境）** 自動化執行「Birthday Selection 生日優惠情報站」的台灣店家查證、去重、客製化 Gmail 開發信寄送與 Google Sheets 同步。

## 核心鐵律
1. **以 Google Sheets 為唯一資料來源**：每次開始前務必執行 `python sync_sheets.py pull`，結束前務必執行 `python sync_sheets.py push`（雲端容器無本機永久磁碟）。
2. **嚴禁猜測 Email**：每筆新增店家的 Email 必須透過 `search_web` 或 Python HTTP 直接從官網／公開聯絡頁面實測抓取驗證。
3. **嚴禁重複寄送**：新增前必須比對 `data/existing_keys.json`（Email 與正規化品牌名稱）。
4. **嚴守 Gmail 24 小時上限**：每日安全上限為 **420 封／24 小時**（含使用者手動回信），`run_daily.py` 會自動計算剩餘安全額度；若額度為 0 則略過寄信。
5. **雙軌篩選策略**：優先尋找「已有常態生日優惠」之台灣品牌／單店（`has_bday: true`）；不足則納入適合受邀共推壽星方案的優質台灣店家（`has_bday: false`），兩者使用不同客製化信件模板。
