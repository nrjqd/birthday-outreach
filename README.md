# Birthday Selection — 雲端 Remote Agents 部署指南

本資料夾為 **100% 跨平台（無 Windows `C:\` 路徑）** 的雲端自動化套件，資料直接以 Google Sheets（`品牌授權管理`）為唯一來源，部署至 **Antigravity Remote Agents** 後，**即使電腦完全關機或離線**，每日皆會自動執行查證與寄信。

## 事前確認
* Google 帳號須為 **Google AI Pro** 或 **Google AI Ultra**（或 **Gemini Team / Google Workspace pay-as-you-go** 且管理員啟用 *Hosted remote agents*）。
* 建議先將 Google 試算表（`1uFDcrjUyrZAuT0ZKJO5QpL735dFiCeNYQ5okG7fImB0`）的「**編輯權限**」共用給 `forisexp@gmail.com`（若想在雲端只登入同一組帳號即可同時操作 Gmail 與 Google Sheets）。

## 5 步驟完成上雲
1. **開啟雲端環境**
   * 在 Antigravity App 點選訊息框的專案選單 → **New Project > Remote**（或打開網頁版 [antigravity.google.com](https://antigravity.google.com)）。
2. **掛載本專案資料夾**
   * 點 **`+ Add Resource`** → 選擇 **Upload Files**（上傳整個 `cloud_outreach/` 內的 `.py`、`.md` 檔案）或先將 `cloud_outreach/` 推送至您的 **GitHub 私有倉庫** 後直接匯入。
   * *(無須上傳 `brands.csv`，程式每次執行會自動從 Google Sheets 拉取最新 2,174+ 筆資料！)*
3. **在雲端環境連結 Gmail 與 Google Sheets 外掛**
   * 左側欄 **Customizations > Marketplace** → 安裝並 OAuth 登入 **Gmail**（`forisexp@gmail.com`）與 **Google Sheets**（`luke180horse@gmail.com` 或已取得共用權限之 `forisexp@gmail.com`）。
   * *注意：新增外掛後請開一個**新對話**才會生效。*
4. **確認雲端自動執行權限**
   * **Settings > General > Permissions**（網頁版 **Settings > Permissions**）→ 確認 **Remote** 為 **Always proceed (Turbo)**。
5. **建立每日自動排程**
   * 在該雲端專案的新對話輸入 **`/automation`**，選擇 **Daily → 14:00（Asia/Taipei）**，並貼上 `CLOUD_AUTOMATION_PROMPT.md` 內的完整指令，依畫面提示透過瀏覽器完成 Google 授權即可！

## 常用本機／雲端測試指令
```bash
python sync_sheets.py pull          # 從 Google Sheets 拉取最新 CSV 與 existing_keys.json
python run_daily.py --dry-run       # 乾跑檢查額度、退信與預計寄送數（不會真的寄信）
python merge_waves.py               # 合併 waves/*.json 並生成客製化信件內文
python run_daily.py                 # 正式執行每日控量寄送、退信檢查、Thread ID 回寫與同步
```
