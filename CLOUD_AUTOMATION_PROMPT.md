# 雲端 `/automation` 貼上用指令

在 **Antigravity Remote Agents** 雲端專案中開啟新對話，輸入 `/automation` 後選擇 **Daily → 14:00（Asia/Taipei）**，並將以下內容完整貼上作為任務指令：

---

```text
【每日雲端排程：Birthday Selection 自動擴充名單與客製化 Gmail 寄送】

請於專案目錄（cloud_outreach）依序執行：

1. **同步最新試算表並檢查額度與退信**：
   - 執行 `python run_daily.py --check-only`（會自動從 Google Sheets 拉取最新 CSV、更新 `data/existing_keys.json`、標記近 2 日永久退信，並回傳 `remaining_safe_quota` 與 `needs_more_leads`）。

2. **名單不足或歸零時，務必自動持續尋找新店家（不設總數上限）**：
   - 只要 `queued_count` 少於 300 筆或少於 `remaining_safe_quota`（或為 0）：
     - 平行啟動 4～6 組研究子任務，依序輪替拓展台灣尚未飽和的縣市與細分領域（例如：各縣市單店餐酒館／居酒屋／拉麵／鍋物／燒肉／早午餐、獨立咖啡廳與烘焙甜點、特色民宿／露營／溫泉旅宿、美髮／美甲／美睫／SPA／按摩／皮拉提斯／瑜珈、IG／Shopline／Cyberbiz／EasyStore 獨立服飾飾品香氛與文創選物、地方伴手禮／農漁會／酒莊／觀光工廠、DIY 手作工坊／密室逃脫／桌遊／攀岩／酒吧娛樂、寵物／親子／喜餅彌月／視光眼鏡／獨立書店／戶外裝備等），每輪共查證約 **400～600 筆**新店家。
     - 每組必須先讀取 `data/existing_keys.json` 跳過重複品牌與 Email，且每筆 Email **必須直接從官網／公開頁面實測抓取驗證**（嚴禁猜測）。
     - 優先收錄「已有常態生日優惠」者（`has_bday: true`），不足則收錄適合受邀共推壽星方案的優質店家（`has_bday: false`），寫入 `waves/wave_<日期>_<類別>.json`（每筆含 `email, brand, salutation, group, industry, web, dept, email_src, verify, has_bday, bday_src, custom_line, note`）。
     - 完成後執行 `python merge_waves.py` 去重合併並生成客製化信件內文。
     - 若合併後 `queued_count` 仍少於今日 `remaining_safe_quota`，請直接再補跑新一輪搜尋與合併，直到佇列足夠寄出或確認當日無法再擴充為止。

3. **執行今日控量寄送、退信檢查與 Thread ID 回寫**：
   - 執行 `python run_daily.py --skip-pull`（僅在剩餘額度 > 0 時寄送，最多寄滿今日 420 封／24 小時安全上限；寄畢後自動檢查即時退信、補齊 Thread ID 並回寫同步至 Google Sheets）。
   - 完成後清理本次已合併的 `waves/*.json` 避免重複掃描（或保留以利稽核）。

4. **掃描近期新品牌回覆並回報**：
   - 使用 `gmail readonly search "in:inbox after:<前天YYYY/MM/DD> -from:mailer-daemon -from:postmaster -from:tasker -from:linkedin -from:portaly -from:meta -from:instagram" --max 40 --json` 檢視近 1–2 日新回覆，簡要列出需要使用者親自回覆或處理的品牌清單。
   - 最後回報：今日寄出數、退信數、Thread ID 補齊數、新擴充筆數、總筆數（朝 10,000 筆進度）與剩餘待寄佇列。
```
