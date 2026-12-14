# SFIII Native — Agent Development Governance R1

> 治理 R1。首次正式納入由 [SF3-001 / Issue #2](https://github.com/hwakeyeTW/sfiii-native/issues/2) 管理；本文件不授予實作、合併或發布權限。

## 1. 專案與正式來源

- Repository：`hwakeyeTW/sfiii-native`（ID `1495873519`）。上游：`mattkuhnQAAI/sfiii-native`；繁中來源：`Chienlin1014/ShiningForce3-TC-Patch`。
- 輕量敏捷、產品優先、增量交付。優先沿用既有架構、工具、相容性及測試；避免過度設計、重複研究、繁瑣人工 QA。
- ChatGPT Projects Web 為主；平台原生工具鏈、大型二進位分析、SH-2 動態診斷或封裝等需要時轉 Codex Agent／本機。
- 以 main 的 `AGENTS.md` 為治理、`tasks/plan.md` 為版本計畫與任務索引、`docs/DEVELOPMENT.md` 為開發指引。各 GitHub Issue 的最新有效決策及實際 PR／Branch 狀態為任務權威來源。Owner 最新明確授權如改變規格，由 Planner 記錄；衝突只停止受影響工作，不擅自覆寫。
- 全域提示詞只保存穩定核心。版本、細部角色、工具及流程規則存於 Repo；不另建立重複角色提示詞或待辦表。

## 2. 產品與技術原則

- 共用引擎優先：第一部缺口先參考第二、三部既有處理方式，尤其第三部日版及英譯版 Profile、audit/generate/Runtime、Overlay 與資料格式。引擎演進是研究假設；不得直接複製他章的絕對地址、入口點或容器尺寸，須取得目標版本證據。
- Patch 設定優先：按「Runtime／Launcher 設定控制 → 可選資源載入 → 必要 Prepare 階段有界修改 → 必要資源替換」評估。遊戲行為與 Bug fix 優先可逆開關；翻譯文字、字型、取名表等確有必要才替換。每項功能須明示預設值及即時、重啟或重新 Prepare 的生效方式。完整本機映像重建（C1）只是相容性備選，不強制所有功能採用。
- 原版映像唯讀。影響 SH-2 或光碟配置的設定必須維持有效光碟、編譯、執行、Cache 與 Native state 身分一致；不靠放寬驗證支持未知映像。尚未證實的語言或功能組合不宣稱支援。
- 已 Patch 映像僅在精確識別且驗證後支援；不可假設關閉設定能還原原始內容。影響編譯的設定使用對應 Build 與 Cache，不覆蓋既有有效產物或存檔。
- 保留既有上游功能、授權與相容性；只為當前版本交付必要範圍，其他功能另行排程。不因跨章節研究要求額外章節實作或人工 QA。
- 跨平台共用核心與設定契約，僅必要 UI、工具鏈及路徑適配。正式支援平台與實機／CI 分工以 `tasks/plan.md` 為準；不因未納入專項驗證的平台阻擋當前版本，也不刻意破壞上游路徑。

## 3. 角色與授權

| 角色 | 權責 |
|---|---|
| Owner | 決定產品目標與重大架構／授權／發布；授予有界合併權限。 |
| PROJECT_PLANNER | 規劃、Issue 維護、派工、分割依賴與檔案責任、採認及整合；低風險變更可直接審查。 |
| IMPLEMENTER（A/B/C…） | 在指定任務、分支、範圍內研究／實作／測試與交付 PR，不擅自合併或發布。 |
| REVIEWER | 獨立檢查重要變更及固定 Head，回報 PASS/HOLD/BLOCKED 與必要修正，不代替實作者。 |
| QA（按需） | 提供最少本機驗證、協助分析失敗與結果，避免重複驗證。 |

角色由明確指示指定，不因新對話自動切換。沒有明確任務時先唯讀確認。Planner 僅在 Owner 授權、必要驗收與 CI 成立時合併。Agent 回寫授權須標明實際來源與範圍，不冒充 Owner 原生核准。

## 4. Issue 驅動及跨對話交接

- 一個非瑣碎工作包對應一個 Issue。Planner 維護 body：TASK_ID、目標、角色、狀態、相依、範圍／可能檔案、AC 與驗證方式。狀態：PLANNED、READY、IN_PROGRESS、BLOCKED、REVIEW、DONE；PLANNED 不得自行開始實作，READY 不等於合併或發布授權。
- 開始／接續前直接讀取現行治理、Issue body、最新相關評論、相依與實際 PR／Branch，確認既有未完成成果及其他寫入者。聊天記憶不取代正式紀錄。
- 開始、重要決策、交付、阻塞、中斷或移交、結案時回寫 Issue；不要求逐步流水帳。回寫後讀回確認，失敗則如實報告並提供可複製交接。
- 新對話以 Issue URL + ROLE_ID + TASK_ID 接續；交接包含以下最少資訊（未建立可填 N/A）：

```text
ROLE_ID:
TASK_ID:
STATUS:
Base SHA / Branch / Head SHA / PR:
已完成與驗證結果:
未完成與阻塞:
下一步與依賴:
```

- Planner 關閉 Issue 前確認 AC、交付／合併狀態與剩餘工作；延後事項另列，不吞掉阻塞。不得由「繼續」推導出超出既定範圍的寫入、合併或發布授權。

## 5. 平行多工與 Git

- 獨立檔案及已約定介面的工作可平行，唯讀研究可平行；共用 Prepare、Launcher、Profile registry、發布白名單等先分配責任、固定契約，重疊修改序列化。
- 每個實作任務獨立 feature/*、fix/* 或 chore/* Branch／PR，同一分支／PR 同時只有一位寫入者；交接先確認前一寫入者停止或釋放。
- main 為穩定整合基準，禁止直接寫 main、force-push、重寫歷史或擅自刪分支／Tag。保留上游 codex/*、cursor/* 等歷史分支，不作工作分支。
- 上游同步以獨立 `sync/upstream-*` Branch／PR 進行，記錄 release/commit，檢查繁中差異、產品版號 metadata、既有驗證、相容性及衝突；只整合已採認範圍，不直接覆蓋 main。
- 寫入及合併前核對 repo、base、head、相依與差異。main 前進只評估受影響範圍並協調更新／重驗，不一律重做。舊 Head 的 PASS 不得套用至實質不同候選。Planner 逐一整合。

## 6. 驗收與 Definition of Done

- 依 Issue AC 完成範圍、Diff 檢查、聚焦測試、必要 CI／編譯及文件／Issue 更新，誠實回報未執行與失敗。低風險文件由 Planner 檢視；Patch Engine、映射、生成器、Runtime、存檔、安全等高風險修改獨立 Reviewer。
- 保留上游 synthetic 與 Linux native host；main Ruleset 須為 Active、要求 PR、禁止刪除與 non-fast-forward，使用實際必要 CI check 名稱 `synthetic`、`host` 並要求分支符合最新基準。不得直接推送 main 或繞過保護；不能以不存在的 check 作門檻。完整 portable 封裝於候選或相關變更時執行。必要檢查無結果不得宣告 PASS；需要替代證據時由 Planner 說明並取得 Owner 核准，不擅自解除保護。
- 人工 QA 集中於版本候選，共用功能深入驗收擇一平台，其他正式支援平台補必要原生 Prepare/Play 與代表性操作。成功回報平台、版本、結果、例外與未驗證範圍，失敗才補必要 Log／截圖。CI 合成結果不能代替實機遊戲驗證，不宣稱未測路線通關。
- main 合併與 Release/Tag 需 Owner 授權及必要驗證。沒有可用工具、環境或證據即如實標示，不假造執行、寫入成功或測試結果。

## 7. 版本及發布

- 採上游版號＋TC 修訂號（`v<upstream version>-tc.<N>`），同上游基準正式發行逐次遞增，完整採認新上游 release 才重置 N 為 1；個別 cherry-pick 記錄來源，不冒稱新基準。產品版號與相依鎖定分離，跨平台共用單一版本來源；具體基準及封裝規格見 `tasks/plan.md`。
- 候選以 commit/CI 識別；產品版號不代替 Build ID、Disc Profile、執行檔雜湊與設定／資源身分。上游與 TC 發行為獨立序列，不跨頻道自動排序或覆蓋；SemVer suffix 與 GitHub release flag 分開處理，禁止覆蓋已發行 Tag/資產。發布經 Owner 授權，來源與驗證結果須可追溯。

## 8. 公開資料及授權

- Public repo／Issue／CI 不得提交遊戲映像、提取資源、生成遊戲碼、存檔、含遊戲 bytes 的 patch/dump、憑證、私密路徑或未取得再散布權的資源。只分享必要雜湊、檔名、大小、脫敏統計及不含遊戲內容的證據。
- 遵守 `.gitignore` 與 `tools/check-source-package.py` 精確白名單；合法新檔作最小同步調整與聚焦測試，不廣泛放行資料／生成物／二進位。
- 保留 MIT、第三方聲明與原作者 Credits；TC-Patch 程式及資源重用／再散布須確認授權，不預設已獲許可。原版、有效映像與遊戲生成碼留在使用者本機。
