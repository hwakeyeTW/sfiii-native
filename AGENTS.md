# SFIII Native — Agent Development Governance R1

> 治理 R1。首次正式納入由 [SF3-001 / Issue #2](https://github.com/hwakeyeTW/sfiii-native/issues/2) 管理；本文件不授予實作、合併或發布權限。

## 1. 專案與正式來源

- Repository：`hwakeyeTW/sfiii-native`（ID `1495873519`）。上游：`mattkuhnQAAI/sfiii-native`；繁中來源：`Chienlin1014/ShiningForce3-TC-Patch`。
- 輕量敏捷、產品優先、增量交付。優先沿用既有架構、工具、相容性及測試；避免過度設計、重複研究、繁瑣人工 QA。
- ChatGPT Projects Web 與 Dot 可作開發入口；Dot 原生執行能力及任務准入須依實際驗證，必要時依授權使用 Codex Agent／本機。遊戲相關私有資料的開發環境依 §8，不因選用執行入口而自動取得資料、寫入或實際驗收授權。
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

## 4. Issue 驅動、生命週期及跨對話交接

- Intake：一個非瑣碎工作包對應一個 Issue。以穩定 TASK_ID、目標、範圍／排除與可能檔案、相依、責任角色、狀態、AC 與驗證方式為最小欄位。新建議、未定案或待前置依賴標 PLANNED；瑣碎且屬既有範圍的修正沿原 Issue，重大新範圍或獨立可驗收成果另建 Issue 並連結。先查重、前置、工作槽與既有未完成成果。Labels／Milestones 按需分類，不另作狀態權威；暫不建立 GitHub Projects、流程自動化 workflow、模板或重複 tracker。
- 日常生命週期維持六種主要狀態；CI_PENDING、PASS、HOLD 等僅為附屬驗證狀態：

| 狀態 | 進入／退出條件 |
|---|---|
| PLANNED | 未定案、待依賴或延期；不得自行開始實作。Planner 確認有效規格、AC、依賴、角色及必要授權後轉 READY；寫入任務另須確定 Base、Branch、範圍。 |
| READY | 指定 Agent 讀回實況、確認無其他寫入者並記錄正式接手後轉 IN_PROGRESS；不等於合併或發布授權。 |
| IN_PROGRESS | 執行已授權範圍；交付可追溯成果、固定候選或研究證據及未完成驗證後轉 REVIEW。 |
| REVIEW | Planner 核對 AC、必要驗收與授權、合併或研究採認及依賴交接後轉 DONE；HOLD 依下述修訂流程退回。 |
| BLOCKED | 已開工階段遇實際阻塞；記錄原因、影響、可用 Checkpoint、解除條件、負責者及恢復階段。解除後核驗並回適當 READY／IN_PROGRESS／REVIEW；單純等正常前置排程仍為 PLANNED。 |
| DONE | 必要 AC、驗收及授權已完成，Planner 依下述結案規則同步並關閉。原驗收缺口依重開規則處理。 |

- 紀錄子修訂 R2（[SF3-001C／Issue #20](https://github.com/hwakeyeTW/sfiii-native/issues/20)）：Planner 仍是 Issue body 唯一維護者，負責有效規格、授權、範圍、派工、最近採認狀態及結案。Body 採 CURRENT BODY＋原始證據索引，原位更新而非不斷附加歷史狀態；保留單一現行 STATUS、TASK_ID／角色／工作槽／輪次、目標／範圍／排除、依賴、固定 Base／Branch／Head／PR（不適用填 N/A）、有效 AC／驗證方式、阻塞及下一步。以通常 1–3k 字元為軟目標，必要契約或證據定位不得為縮短而省略。
- 原始紀錄索引：Body 指向適用 Owner 原始授權、最新有效規格／派工、工程／研究原報告、審查裁決、Planner 採認及固定證據的精確 URL／comment ID／commit 或 artifact 身分；注明取代關係與適用候選。另記 LATEST_EFFECTIVE_RECORD 及最近核對的評論水位（LATEST_CHECKED_COMMENT，精確 comment ID／URL，含已讀但尚未同步採認的較新評論；無評論時填 N/A 並記實際核對結果），必要時注明未同步事項。水位只標記已核對範圍，不等於授權或採認，也不保證其後無新紀錄。較新評論或實況與 body 衝突時先核驗，再由 Planner 對齊；不得因舊 READY 重複接手、把未核准評論當授權，或以聊天記憶取代正式紀錄。
- 開始／接續前直接讀取完整現行治理與本 Issue CURRENT BODY，完整讀回適用 Owner 原始決策、有效契約及原規定的必要審查讀集；查相依、其他寫入者、未完成成果及實際 PR／Branch／CI。優先用精確 comment GET、有限尾頁或定向查找，核對索引／水位及最新評論（包括尚未同步進 Body 的紀錄）；相關技術文件及歷史證據依本任務實際需要讀取，不預設跨頁載入全部評論。單頁不足以確認最新紀錄、必要來源或完整範圍時續讀所需頁／段，確認實際涵蓋及完整性；不能以摘要、工具成功或 hash 代替必要可讀原始證據。遇缺失、過期、衝突、無法確認最新或重複相同讀取失敗，停止受影響工作（STOP／HOLD，依原狀態流程回報），精確記錄缺失來源／範圍、原因、可用 Checkpoint、解除條件及下一位負責者；不跳過必要讀集或無界重試。原授權、驗收、獨立審查、資料安全及 §6–8 門檻不變。
- 其他角色以具名角色／TASK_ID 評論回報實際狀態及證據。原工程／研究／審查報告留在原 comment／PR／CI／合法固定附件，Planner 引用精確原報告並補充裁決、限制與下一步，不轉錄另一份完整技術報告。更正以追加紀錄標明被取代報告／候選，不改寫他人原始報告。證據須可供必要審查合法取得，保留必要原始紀錄與固定身分；摘要、hash 或本機路徑不能代替必要可讀原證據；依 §8 保持原件私有及合法資料保護，不為保存或索引而新增公開資料權限、工具、目錄或 tracker。
- 開始、重要決策、交付、阻塞、中斷或移交、結案時回寫 Issue；Planner 於接收交付或規劃檢查點同步 body，不要求逐步流水帳或每個微小步驟更新兩處。精鍊既有長 Body 前先於合法可讀位置保存原文，記錄來源、原始 UTF-8 bytes／SHA256（如分段，保留順序及可無損重組的身分），讀回核對原文後再原位更新並保留封存索引；不刪原評論。已結案 Issue 保留歷史，不批次改寫。所有紀錄寫入後讀回確認實際內容／身分；回應不明先核對是否已寫入，不盲目重送。失敗則如實報告並提供可複製交接。
- 新對話以 Issue URL + ROLE_ID + TASK_ID 接續；交接包含以下最少資訊（不適用或未建立填 N/A；以精確來源連結代替重貼長報告）：

```text
ROLE_ID:
TASK_ID:
STATUS:
Base SHA / Branch / Head SHA / PR:
LATEST_EFFECTIVE_RECORD / LATEST_CHECKED_COMMENT:
適用原始授權／契約／報告／證據 URL:
已完成與驗證結果:
未完成與阻塞:
下一步與依賴:
```

- REVIEW HOLD：Planner 定稿有界修正、固定候選與必要重驗，沿同 Issue、同 PR（可行時）重新 READY；原角色或經確認移交之新寫入者接續，以 R2／R3 等修訂輪次交付，不為每次失敗另建 Issue。新 Head／變更後基準依風險重驗且滿足 Ruleset，不沿用失效 PASS。重大範圍變更須 Owner 採認；拆出獨立工作以新 Issue 與原依賴連結。不得由「繼續」推導出超出既定範圍的寫入、合併或發布授權。
- 結案：研究 Issue 可無 Branch／PR，依 AC 採認報告、來源、限制及後續契約；不強制空 PR。工程 Issue 須完成核准 AC、必要 CI／審查、Owner 授權的 PR 合併與合併後身分核對；其他任務依自身 AC（如發布需實際授權發布證據）。未完成必要前置或實際驗證不得關閉為 DONE。Planner 先記錄採認、結果、剩餘已同意另排事項及依賴交接（不吞掉阻塞），再同步 body STATUS=DONE、關閉為 completed 並讀回 GitHub state／紀錄。PR 建議用 Refs #N 而非 Closes／Fixes #N，避免合併早於採認而自動關閉。一般 Issue 關閉無需 Owner 逐一額外核准，合併、發布、範圍變更仍依既有授權；結案後分支清理依第 5 節另行辦理。
- 例外：延期留 open／PLANNED 並記錄原因及依賴；取消、重複或被取代經必要採認後以 GitHub not planned 關閉（若不支援，明示實際關閉原因），body 記錄原因及替代 Issue（如適用），不冒稱 DONE／AC PASS。原驗收缺口或錯誤結案由 Planner 重開同 Issue，記錄原因、最新 Base、重新驗收範圍，依授權／前置回 READY 或 PLANNED；已正確完成後發現的新缺陷或新需求另建 Issue 並追溯原任務。

### 紀錄子修訂 R3 — Issue 階層化與有界交接

依 [SF3-001D／Issue #22](https://github.com/hwakeyeTW/sfiii-native/issues/22) 核准方案 A，沿用 R1 主治理及上述 R2 紀錄規範；下列僅補充兩層索引與交接，未拆分的工作包仍依 R2 辦理。

- 最多兩層 Parent／Work Package，GitHub Issues 仍為唯一 tracker。父 Issue 保留穩定整體目標、總 AC／依賴、有效策略、子工作包索引、目前活躍項及下一個採認 gate；Body 約 1–2k 字元為軟目標。子 Issue 是該工作包唯一操作權威，依 R2 保存唯一 TASK_ID、具名角色／工作槽／輪次、有效授權／契約、固定候選、原始證據及自身水位、狀態／阻塞／下一步，Body 約 1–3k 字元為軟目標。父以精確子 Issue／原始紀錄連結索引，不另複製子項有效執行狀態、授權或全文；只在派工、依賴變更、採認或結案等必要檢查點同步。父狀態或授權不自動賦予子執行權，子 DONE 不等於父 DONE；父仍須依總 AC、原依賴及結案規則採認。
- 拆分以獨立可驗收成果、明確工作包邊界及責任／依賴交接為準，且須能減少不必要讀取。評論達 50 則、Body 超過 3000 字元或多階段交疊時檢視，達 100 則優先評估；皆非硬上限或自動拆分條件，不機械截斷必要證據或按角色、修訂輪次分卷。同一 finding 修正、複審及同一單次授權的完整生命週期留在原操作權威 Issue，不能為降低評論數而拆開。
- 跨層開始／接續仍須依 R2 完整讀取適用治理、自己的及適用父／子 CURRENT BODY、相關索引與有效原始授權／契約及必要審查證據，分別核對必要新評論、各自水位、本次唯一活躍操作權威、角色／寫入者、候選、授權範圍與耗用狀態、依賴及實際 PR／Branch／CI。以精確來源、有限尾頁及按需讀集核對，不預設全史或固定頁數；父摘要／子索引不代替必要可讀原件。跨層權威、授權、候選或狀態不一致、原證據缺失或最新實況不明時依 R2 STOP／HOLD，只停止受影響工作，不自行擇一或重複派工。
- R3 經正式審查、Owner 授權合併及 main 驗收生效後，Planner 才於下一個獨立可驗收工作包邊界向前試行，不批次搬移既有 Issue、不重開已結案項。原工作包在可核驗終態或正式有界移交前保留原操作權威；未決／未知的單次授權、耗用、回執或採認不得移轉，不改原授權 ID、位置、額度、候選或 gate。原 Body／評論／URL 原地保留；需精鍊 Body 先依 R2 完整封存及讀回驗證，原始決策、報告與合法證據用精確連結引用，不搬動、重貼或改寫。
- 新子工作包先建為 PLANNED，由 Planner 核對唯一 TASK_ID、責任／範圍、必要授權契約及原證據、固定基準（如適用）、雙向精確父／子 Issue 連結，核實原活躍項終態／有界交接、前一寫入者停止或釋放及父索引；逐次寫入並讀回確認，再依原 READY 條件啟動新子項，且同一操作只有一個有效權威及派工位置。任何部分寫入失敗、權責衝突或讀回不明均停止相關派工，記錄實況及 checkpoint，不雙派工、不盲目重送；不同且獨立的工作包仍依第 5 節平行。原生 GitHub sub-issue 關聯寫入非門檻，以雙向精確 Issue 連結即可；不新增 tracker、工具或自動化，不據此擴大授權。
- 向前試行的採認以同一工作情境的必要讀集、實際評論數、UTF-8 本文量及 Body 長度比較，計入父／子額外讀取，區分工具取得量與模型載入量；不以固定 Token 節省率或裁掉必要讀集換取效益。無證據／權威缺口且確有收益才擴展，否則停止擴展並維持 R2 安全讀取；必要治理回退另依原有界修訂及授權。上述不改角色權責、六狀態、原產品依賴、必要讀取／驗收／獨立審查、合併／發布與資料安全門檻。

## 5. 平行多工與 Git

- 採輕量 GitHub Flow。main 為唯一長期正式整合分支，包含已採認功能，但不代表已通過完整產品 QA 或已發布；正式版本以 Owner 授權且不可覆蓋的 Tag／Release 為準（第 7 節）。不另建長期 develop/dev、章節或 Agent 分支。獨立檔案及已約定介面的工作可平行，唯讀研究可平行；無原始碼變更的研究只需 Issue 記錄，不建 Branch／PR。共用 Prepare、Launcher、Profile registry、發布白名單等先分配責任、固定契約，重疊修改序列化。
- 每個實作任務獨立短期 Branch／PR；命名小寫、簡短且可追溯 Issue／TASK_ID，不按人名或工作槽命名：`feature/sf3-<task>-<slug>`（功能）、`fix/sf3-<task>-<slug>`（修正，含 hotfix）、`chore/sf3-<task>-<slug>`（治理／建置等）、`sync/upstream-<version-or-short-sha>`（上游同步）。既有 `chore/sf3-000-fork-initialization`、`chore/sf3-001-governance-r1` 保留不更名。拆分同一工作包由 Planner 先記錄子範圍及各 Branch／PR；同一 Branch／PR 只能有一位寫入者，交接先確認前一寫入者停止或釋放。
- 工作分支自派工時實際採認的 main SHA 建立，Issue 記錄 Base／Head、Branch、PR、工作槽及依賴。未合併前置原則不作基準；確需 stacked PR 時由 Planner 先協調基準、合併順序與重驗。提交可增量；已公開分支以正常合併最新 main 更新，不 force-push、rebase 或其他歷史改寫。寫入及合併前核對 repo、base、head、相依與差異；main 前進只補受影響的聚焦驗證，仍須滿足 Ruleset 的正常 PR synthetic／host，不以舊 Head／base 的 PASS 代替新候選。
- Planner 序列化整合，預設 Merge commit 以保留分支來源與已驗收候選 ancestry；固定 Head、最新 Base、Diff／必要審查／CI 及 Owner 有界授權成立才合併，合併後核對 main Tree 與預期整合內容。Squash／Rebase 非預設，確需採用時須事前採認並驗收最終來源。保留 main Ruleset（第 6 節），不把每個短期工作分支設為須 PR 才能寫入；禁止直接寫 main、force-push、重寫歷史或擅自刪除分支／Tag。
- 清理：短期工作分支須已合併、驗收、Issue 結案及交接完成，Planner 才可依 Owner 明確授權刪除。刪除前核對 merged 狀態、Branch HEAD 與採認內容一致，無未合併成果、依賴或其他寫入者，且非歷史／維護分支；回寫並讀回清理結果。未合併或取消分支不自動刪除，維持 `delete_branch_on_merge=false`。若日後 Owner 授予常設清理權，僅限已合併且結案的短期分支；目前無此授權，無明確授權即保留（含初始化及治理工作分支）。
- `codex/*`、`cursor/*` 是唯讀上游歷史參照，保留原 ref／commit，不作本專案工作分支或定期改寫。可另行建議歷史分支 Ruleset 限制更新／刪除及 force-push、不加 CI／PR 要求；技術防護須另行採認，不據此修改設定。上游同步自最新 main 建立獨立 `sync/upstream-*` Branch／PR，記錄精確上游 release／commit，保留 upstream ancestry、繁中差異、依賴鎖定、產品 metadata、既有驗證、相容性、授權及資料防護，處理衝突後只整合已採認範圍。不以 Sync fork 直接覆蓋 main 或盲目採用上游版本；局部 cherry-pick 記錄來源，不提高上游基準版號（第 7 節）。
- 發行維護：平常直接採認固定 main commit、CI、雙平台封裝及最小 QA，經 Owner 授權後 Tag／Release，不預建 `release/*`。若需同時進行下一版開發並凍結候選，由 Planner／Owner 明確採認後自固定 main SHA 建立 `release/v<upstream>-tc.<N>`，僅限發行修正，採同等保護、CI、驗證及授權；修正須回整 main，發行與必要回整完成後依授權清理。不要求維護所有歷史版本；若需舊版 hotfix，另定自已發行 Tag 的維護基準、版號、相容性與回整 main，不擅自發行或移動 Tag。

## 6. 驗收與 Definition of Done

- 依 Issue AC 完成範圍、Diff 檢查、聚焦測試、必要 CI／編譯及文件／Issue 更新，誠實回報未執行與失敗。低風險文件由 Planner 檢視；Patch Engine、映射、生成器、Runtime、存檔、安全等高風險修改獨立 Reviewer。
- 重大治理變更（[GOV-P01／Issue #13](https://github.com/hwakeyeTW/sfiii-native/issues/13)）：首次建立治理，或實質改變角色權責、授權、合併／發布／清理界線、資料安全／第三方授權或必要驗收門檻，原則上於合併前由未參與該規範制定或實作的獨立 REVIEWER 核對固定候選，交 Planner 採認；Owner 合併及發布授權不變。依實質影響而非副檔名判斷；一般低風險文句、連結、格式、操作說明及不改規則的流程微調仍由 Planner 直接審查。例外須依既有 Owner 有界授權及明示採認，Planner 不得自行略過已核准的必要審查。不新增所有 PR 的 GitHub 強制審批要求，不追溯否定已合併的 PR #11。
- 保留上游 synthetic 與 Linux native host；main Ruleset 須為 Active、要求 PR、禁止刪除與 non-fast-forward，使用實際必要 CI check 名稱 `synthetic`、`host` 並要求分支符合最新基準。不得直接推送 main 或繞過保護；不能以不存在的 check 作門檻。完整 portable 封裝於候選或相關變更時執行。必要檢查無結果不得宣告 PASS；需要替代證據時由 Planner 說明並取得 Owner 核准，不擅自解除保護。
- 人工 QA 集中於版本候選，共用功能深入驗收擇一平台，其他正式支援平台補必要原生 Prepare/Play 與代表性操作。成功回報平台、版本、結果、例外與未驗證範圍，失敗才補必要 Log／截圖。CI 合成結果不能代替實機遊戲驗證，不宣稱未測路線通關。
- main 合併與 Release/Tag 需 Owner 授權及必要驗證。沒有可用工具、環境或證據即如實標示，不假造執行、寫入成功或測試結果。

## 7. 版本及發布

- 採上游版號＋TC 修訂號（`v<upstream version>-tc.<N>`），同上游基準正式發行逐次遞增，完整採認新上游 release 才重置 N 為 1；個別 cherry-pick 記錄來源，不冒稱新基準。產品版號與相依鎖定分離，跨平台共用單一版本來源；具體基準及封裝規格見 `tasks/plan.md`。
- 候選以 commit/CI 識別；產品版號不代替 Build ID、Disc Profile、執行檔雜湊與設定／資源身分。上游與 TC 發行為獨立序列，不跨頻道自動排序或覆蓋；SemVer suffix 與 GitHub release flag 分開處理，禁止覆蓋已發行 Tag/資產。發布經 Owner 授權，來源與驗證結果須可追溯。

## 8. 公開資料及授權

- Public repo／Issue／CI 不得提交遊戲映像、提取資源、生成遊戲碼、存檔、含遊戲 bytes 的 patch/dump、憑證、私密路徑或未取得再散布權的資源。只分享必要雜湊、檔名、大小、脫敏統計及不含遊戲內容的證據。
- 遵守 `.gitignore` 與 `tools/check-source-package.py` 精確白名單；合法新檔作最小同步調整與聚焦測試，不廣泛放行資料／生成物／二進位。
- 保留 MIT、第三方聲明與原作者 Credits；TC-Patch 程式及資源重用／再散布須確認授權，不預設已獲許可。原版、有效映像與遊戲生成碼僅留在 §8 所定義的核准私有工作環境。

### 私有開發資料環境（[SF3-001E／Issue #25](https://github.com/hwakeyeTW/sfiii-native/issues/25)）

- Owner 可選擇自己的本機或明確指定的 Dot 私有雲端容器，存放及處理其合法提供且有權於該環境使用的 ISO／BIN／CUE、Patch 資源、擷取資料、生成遊戲碼、私有測試結果及相關開發產物。此為維護者開發資料位置的選擇，不授予第三方再散布、下載來源取得、公開上傳或轉移至其他雲端環境的權利；平台與來源授權條件仍須符合。
- 首次准入前確認實際容器身分、私有存取範圍、容量、可讀性、持久性與清理方式；不把角色指示或工具可見性當作技術隔離保證。Owner 指定資料與環境後，由 Planner 按任務授權具名必要角色最小存取；未確認必要隔離或授權則停止受影響的私有資料工作。本機保留原件或可復原的獨立備份；原版唯讀，固定大小／SHA256 及必要 Disc Profile／CUE 相依身分，衍生物使用隔離可寫範圍，不覆蓋原件或有效候選。
- 私有資料與衍生物必須置於 Git 工作樹與發布／CI 收集範圍之外，不得提交、附掛、同步到公開 Repo、Issue、PR、CI artifact、Release 或未核准服務；只回報必要脫敏 metadata、雜湊與不含遊戲內容的證據。依任務授權保留必要私有 checkpoint；完成或停止時確認 Worker 已交還、保留及清理狀態，未確認則記錄限制，不宣稱永久保存或已刪除，不擅刪 Owner 原件及必要證據。
- 此變更不自動移轉既有本機任務、單次授權或候選，不放寬實盤／Native 啟動、獨立審查、正式平台 QA、CI 或合併／發布門檻。需要跨環境接續時，按原 Issue 明確核准範圍、固定同 bytes 及必要工具鏈、驗證可比性、確認前一寫入者交還；無法取得必要原件或滿足平台條件則如實 HOLD／BLOCKED。Dot 能完成的開發及已授權驗證可於私有容器進行；Windows／Steam Deck 等實機驗收仍依原契約，不以雲端合成或建置結果替代。
