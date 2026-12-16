# 首版開發計畫 — Scenario 1 Traditional Chinese

> R1；[Issue #2](https://github.com/hwakeyeTW/sfiii-native/issues/2) 正式納入治理，[Issue #12](https://github.com/hwakeyeTW/sfiii-native/issues/12) 為合併後獨立治理審查，[Issue #13](https://github.com/hwakeyeTW/sfiii-native/issues/13) 為後續有界維護。GitHub Issues 是唯一工作清單；本文件為版本範圍與依賴索引，不複製任務狀態。

## R4 開發入口與接管

[R4 接管 Issue #27](https://github.com/hwakeyeTW/sfiii-native/issues/27) 依 AGENTS.md 統一協調：只用 Dot 原生雲端及指定 GPT-6.3 Astra／High 的原生子 Agent，不使用 Codex 或 Owner 電腦，不以額度降低品質；正常 CI 保持不含遊戲資料。R4 不變更現有產品依賴或各 Issue 的准入。先完成治理合併、私有環境實證與有界交接，再就符合依賴的工作包試行；優先核對 #24／#3，再依實際契約接續 #6／#7、#8、#9、#10。缺合法資料、固定候選或 Windows／Steam Deck 必要證據則保留 HOLD，不擅自替代驗收。正式 Tag／Release 仍待 Owner 核准。

## 目標

讓玩家以第一部日文原版完成原生繁中遊戲準備與執行。初始研究基準：GS-9175 V1.006、TC-Patch v1.3.0 預設輸出、sfiii-native 上游 v0.9.5 源碼（`336035e90d5497e3557191283503eb8d8cc069a7`）。保留上游既有功能與版本完整性防護。

## 平台與交付

| 平台 | 目標與驗證 |
|---|---|
| Windows x64 | 正式支援；ZIP Portable、必要原生實機驗收。 |
| Linux x86-64 | 正式支援；tar.gz Portable、Steam Deck（SteamOS）實機驗收。 |
| Ubuntu | ubuntu-24.04 host、ubuntu-22.04 Portable CI；Owner 無 Ubuntu 實機，不要求另備主機。 |
| macOS ARM64 | 保留上游架構與封裝路徑，暫不專項驗證或設為發行門檻。 |

Steam Deck 優先建議 Desktop Mode 的原生 Linux Launcher、自含工具鏈及可寫資料目錄；不要求 Proton、系統解鎖或 Ubuntu 安裝。Gaming Mode/Steam 整合按需另驗。共用資源、Profile、設定與 Prepare 核心；Windows C#、POSIX Python Launcher 僅必要適配。Linux CI 不代表實機遊戲驗證，發布如實標示各平台結果。


## 架構決策

- 共用引擎優先：以第一部既有 USA／英譯與第二、三部 Profile 交叉比對，尤其第三部日版/英譯的映射處理；重用 audit/generate/Runtime 通用路徑。第一部目標版本須具備實際映射證據。參考其他章節不代表必須完成它們的 Native 或繁中驗收。
- 設定優先：Launcher／遊戲設定控制、可選資源載入優先，必要時才使用 Prepare 階段有界修改或資源替換。C1 完整本機有效映像為備選。語言與遊戲行為分開配置；設定的預設值、是否即時生效、是否需要重啟或重新 Prepare 由研究確定。
- 官方 TC-Patch 預設輸出是對照，不要求最終程式全量套用原 Patch。優先繁中、必要語言資源、原版預設修正的設定能力及最小開關機制。額外數值功能（成長、經驗、金錢、好感度等）依成本另排，不承諾全部首版交付。
- 已核准首版策略（[#3](https://github.com/hwakeyeTW/sfiii-native/issues/3)／[#4](https://github.com/hwakeyeTW/sfiii-native/issues/4) 最新 R2 契約）：必要 X5（文本／字型）與 X032 取名表成組、STTL1 章節標題；原版日文 title／Now Loading 優先原樣保留，仍須實證。Hagane MP 修正預設 ON，優先安全可逆設定；未證 Runtime hook 不採，必要時有界 Prepare，OFF 僅由原版重建且有效映像、映射／Profile、Cache／Native state 均驗證後才開放。五項選配 `max_growth`、`exp_x2`、`gold_x2`、`friend_x2`、`friend_nodrop` 首版延後、OFF，未支援的 true 不得靜默略過。不承諾未驗 JP-only Play、其他配置或已 Patch 映像可逆。設定／可選資源優先，只有無法證明 probe/generate/Runtime 使用同一有效資料時才採 C1 外部本機完整有效映像備案，不預先重寫通用 Overlay／writer。這是產品策略，並非實作或驗證結果；具體範圍依 [#7](https://github.com/hwakeyeTW/sfiii-native/issues/7) 派工。
- 原版唯讀，資源合法取得且固定版本；只有實際驗證的配置可以使用。涉及程式碼/光碟配置者維持有效資料、Native 生成與執行、Cache、Native state 身分一致；失敗不覆蓋既有有效 build 或存檔。資源再散布授權未確認，生成資料僅留於 AGENTS.md §8 核准私有工作環境（玩家操作在本機；R4 維護限 Owner 指定且通過准入的 Dot 私有容器），不進公開儲存庫、CI 或發布產物。
- 資源由使用者依法自作者正式來源取得、選取固定 archive；玩家操作仍在其本機，維護者可依 AGENTS.md §8 於核准私有工作環境使用；自有整合仍須有相應權利依據。未確認授權不得重用、移植、vendor、鏡像或散布 TC Patcher、翻譯／字表、字型或遊戲素材；公開下載不等於授權。無明確封面再散布許可時 [#9](https://github.com/hwakeyeTW/sfiii-native/issues/9) 採 placeholder，保留合法素材可選路徑。
- 不將完整日版原生支援、第二／三部繁中化、Premium Disc、通用 Overlay、其他平台新功能或全劇情通關驗證設為首版硬性前置。


## 版號方案 A（Owner 已核准）

`v<upstream version>-tc.<N>`；初版若仍基於 v0.9.5，採 `v0.9.5-tc.1`。同基準每次正式發行 N+1；完整採認新上游 release 才更新前三段並將 N 重置為 1。Cherry-pick 個別修正記錄來源，不提高上游版號。採 Fork 獨立序列，不跨上游／TC 頻道自動排序或覆蓋；SemVer 的 `-` 為 prerelease 語義，GitHub release flag 按成熟度及 Owner 授權。

- 封裝：`SFIII-Native-0.9.5-tc.1-win64.zip`、`SFIII-Native-0.9.5-tc.1-linux-x86_64.tar.gz`（依實際採認基準），各附 SHA256。
- 單一版本來源（建議 `desktop/version.json`）共用 packager、CI、manifest 與必要顯示；保留 dependency locks 與相依雜湊。記錄 `version`、`upstream_version`、`upstream_commit`、實際 clean `source_commit`、繁中資源來源版本與平台。保留數字 Bundle Version 相容性；TC-Patch 版號不等於產品版號。
- 候選用 commit/CI run 識別，不逐次建 Tag。保留原 build_id、disc/profile/executable 與設定/資源身分；不以版號放寬存檔、Native state 檢查。#5 研究最小契約、#9 封裝實作與一致性驗證、#10 Owner 授權後發布。參見 [版號提案與採認](https://github.com/hwakeyeTW/sfiii-native/issues/10#issuecomment-7690505474) 及 [Issue #10 最新規格](https://github.com/hwakeyeTW/sfiii-native/issues/10)。

## 任務索引與依賴

| 任務 | Issue / PR | 前置 |
|---|---|---|
| SF3-000 初始化 | [PR #1](https://github.com/hwakeyeTW/sfiii-native/pull/1) | — |
| SF3-001 治理 | [#2](https://github.com/hwakeyeTW/sfiii-native/issues/2) | PR #1 |
| SF3-001A 合併後獨立治理審查 | [#12](https://github.com/hwakeyeTW/sfiii-native/issues/12) | #2 |
| SF3-001B 治理維護（非核心工程阻塞） | [#13](https://github.com/hwakeyeTW/sfiii-native/issues/13) | #2、#12 |
| SF3-001E Dot 自主開發接管 R4 | [#27](https://github.com/hwakeyeTW/sfiii-native/issues/27) | [#25](https://github.com/hwakeyeTW/sfiii-native/issues/25)、[PR #26](https://github.com/hwakeyeTW/sfiii-native/pull/26) |
| SF3-002A 映像／SH-2 研究 | [#3](https://github.com/hwakeyeTW/sfiii-native/issues/3) | #2 |
| SF3-002B 資源／設定契約研究 | [#4](https://github.com/hwakeyeTW/sfiii-native/issues/4) | #2 |
| SF3-002C CI／封裝與版號契約研究 | [#5](https://github.com/hwakeyeTW/sfiii-native/issues/5) | #2 |
| SF3-003 Native 啟動切片 | [#6](https://github.com/hwakeyeTW/sfiii-native/issues/6) | #3、#4 |
| SF3-004A 繁中資源與設定優先整合 | [#7](https://github.com/hwakeyeTW/sfiii-native/issues/7) | #3、#4 |
| SF3-004B Prepare／Launcher 整合 | [#8](https://github.com/hwakeyeTW/sfiii-native/issues/8) | #6、#7 |
| SF3-005 Windows/Linux 候選／最小實機 QA | [#9](https://github.com/hwakeyeTW/sfiii-native/issues/9) | #5、#8 |
| SF3-006 發布準備 | [#10](https://github.com/hwakeyeTW/sfiii-native/issues/10) | #9 |

#2 正式治理生效後，#3/#4/#5 可平行研究；#6/#7 正式派工前的 #12 獨立治理審查 checkpoint 已由 [Planner 採認](https://github.com/hwakeyeTW/sfiii-native/issues/12#issuecomment-7693824239)。#13 非阻塞維護可與 #3/#4 平行，不新增核心工程前置門檻；原研究及整合依賴不變。研究採認與固定共用契約後，#6/#7 可平行實作；共用檔案由 Planner 序列化，#8 統一整合。

歷史取證基準（不授權 R4 再次使用本機、不重置既有 Grant）：依 [#3 共用本機取證方案 A／R2](https://github.com/hwakeyeTW/sfiii-native/issues/3) 與 [#4 R2](https://github.com/hwakeyeTW/sfiii-native/issues/4)，A 唯一 collector 寫入者，B 協作操作 metadata／負例與資源契約；Owner 使用合法原版、同源官方預設 TC 成品及固定 release ZIP 一次唯讀本機取證，兩者採認同一脫敏 JSON／SHA256，不另要求重複操作或第二套工具。缺實際映射、配置或權利證據時仍限制相應能力。詳細驗收及工程派工以各 Issue 最新有效契約為準。

## 檢查點

1. 研究定稿：來源指紋、第一部映射證據、Patch 操作分類與設定生效契約、CI/封裝與版號契約；依研究調整 Issue 範圍後派工。核心工程前治理 checkpoint 見 #12 正式採認；非阻塞 #13 不另設門檻。
2. 整合可用：Native 已知繁中映像啟動、設定優先的資源整合、Windows/Linux 原版輸入 Prepare、必要正負測試與 Reviewer 結果。
3. 版本候選：既有必要 CI、雙平台候選封裝與版號一致性、依核准契約完成雙平台最小實機 QA、授權與來源檢查；發布以 Owner 授權為準。

人工 QA 集中於同一候選：Windows 或 Steam Deck 擇一深入驗證原版 Prepare、繁中對話/選單/取名、首場戰鬥、存讀檔、畫質及代表性開關 ON/OFF、持久性與重 Prepare 提示。另一平台只補原生 Prepare/Play、繁中顯示、基本控制（Deck 內建控制器）、存讀檔及設定持久性。回報平台、OS、候選與結果即可；失敗才追加診斷。不要求 Ubuntu 實機、macOS 專項或完整通關。

## 待解風險

| 風險 | 處理方式 |
|---|---|
| 第一部 JP／TC 映射缺失 | #3 比較三部，目標 bytes 取證，#6 精確映射與拒絕未知版本。 |
| 設定是否可 Runtime 生效 | #3/#4 分類；可選資源或設定優先，必要時有界 Prepare；不強行承諾即時切換。 |
| TC 資料/程式授權 | #4 查證；不散布未授權資源。 |
| 存檔與 Native state 跨配置 | #4/#7/#8 定義身分及拒絕不相容狀態，#9 最小驗證。 |
| 雙平台 CI／封裝 | #5 核驗工具鏈、字型與 GUI/Tk、SDL/Vulkan、動態庫及 Steam Deck 風險；#9 原生候選封裝、CI 與實機驗收。 |
| 版號與上游同步 | #5 單一版本來源與精確白名單，#9 雙平台 manifest/檔名一致，#10 唯一 Tag/來源核對。 |
| 初始化與治理納入 | PR #1 已於 2026-12-14 經 Owner 授權合併，正常 PR `synthetic` / `host` SUCCESS，Ruleset Active；初始化合併基準 `cac559df62c45c429d8556675bad8489c086acac`。#2 治理已正式納入（[結案紀錄](https://github.com/hwakeyeTW/sfiii-native/issues/2#issuecomment-7693450292)），後續獨立審查及維護依 #12/#13 正式紀錄。 |

尚待研究定稿：資源取得與授權、第一部映射、最終設定清單、具體整合路徑及版本 metadata 最小實作。命名方案 A 已採納，實際首版以上游採認基準為準。所有任務以各 Issue 最新有效紀錄為準。
