# 開發習慣

> 最後更新：2026-10-31

跟 Claude Code 協作時固定的做法。大部分已寫進 `CLAUDE.md`、output style、plan 模板與 `/clean-review`，這份是總表與理由。

## 1. 回覆格式：output style `owen-brief`

只讀三樣東西：結果、要我決定的事、下一步。回覆分五塊、固定順序、有需要才出現：`TL;DR` → `要拍板` → `ELI5` → `下一步` → `細節（可略）`。

- 檔案：[`../output-styles/owen-brief.md`](../output-styles/owen-brief.md) → `~/.claude/output-styles/owen-brief.md`
- 啟用：全域 `~/.claude/settings.json` 設 `"outputStyle": "owen-brief"`，舊 session 要重開。
- 不要在 repo 內跑 `/output-style`：會寫進該專案的 `.claude/settings.local.json`，蓋過全域。
- 不作用於 subagent（`/clean-review` 的 reviewer 有自己的 reviewer-first 格式）。
- 臨時指令：說「展開」給完整版、說「ELI5」補解釋、說「TL;DR」只要摘要。

## 2. 開工節奏

- 指令裡同時有「查證／評估」和「開始做」時，先做調查、回報結果，動 code 或開分支前再確認一次。調查結果本身會改變要不要修、修哪裡。
- 每個不可逆步驟前要人拍板：push、開 PR、刪東西、對外送出。
- 修 bug 先確認被修的路徑有活的呼叫端：從內層函式往上 grep 到 HTTP handler／task／CLI 入口。測試也是呼叫端，測試全綠證明不了路徑是活的。
- 同一根因的平行入口一起修，不只修回報裡提到的那一個；不用「某個使用者走哪條路」縮小方案。

## 3. 寫 plan

- 模板：[`templates/plan-template.md`](templates/plan-template.md) → `~/.claude/templates/plan-template.md`
- 位置：repo 根目錄 `plan-<slug>.md`（或 `plan.md`），**untracked**：不 commit、不寫進 `.git/info/exclude`，讓 `git status` 和 IDE 都看得到。用 worktree 開發時，worktree 內放指向正本的絕對路徑 symlink。
- 必填：現況要附 file:line 與呼叫端鏈路；§4 每一小節＝一個 commit；§4.0 同家族入口清單；§6 驗收清單（`/clean-review` 的 spec auditor 直接讀這一節）；§7 開發流程規範固定不刪。
- 規模：超過 5 段或約 1,500 行預設拆 2–3 支 PR，只有「必須同一次部署才正確」才留單一 PR。

## 4. Git

- 分段 commit：每完成一個邏輯段落 commit 一次（修正本體、測試、migration 各自一個），不整包塞一個。
- 英文 conventional commits：`type: description`，type 用 feat／fix／chore／test／docs／refactor／style／perf。
- 不加任何 Claude 署名：`settings.json` 設 `"attribution": {"commit": "", "pr": ""}`，`CLAUDE.md` 也寫明。
- 選擇性 staging：`git status` 看過後只 `git add <相關檔案>`，plan 檔與本機設定不 stage。
- 不主動 push、不主動開 PR：做完停在本地 commit，說「推」才推、說「開 PR」才開。
- 分支命名 `<type>/<短描述>`，破折號分隔。
- 不用 `--no-verify` 跳過 hook。

## 5. Code 風格

- **不寫 `#` 註解，沒有例外。** 需要解釋的推理寫進 PR 說明。
- **docstring 硬規則**：預設一行 summary；不得比它描述的 code body 長；不寫 Args／Returns／Raises／Example 樣板、不重述型別；需要補充最多 2–3 行，只寫那一個不顯而易見的重點。測試的 docstring 一句話講被驗證的行為。
- code 內的文字（變數、docstring、commit）一律英文。

## 6. PR 說明

- 模板：[`templates/pr-body-template.md`](templates/pr-body-template.md)，reviewer-first 九欄：摘要 → 👀 Reviewer 要判斷的事 → Summary → Why → Changes by area → Test evidence → ✅ AI 已驗 → Link → 提交檢查清單。
- 「👀 要判斷的事」只留真的要人決定的；說明性內容放 Summary。
- 「✅ AI 已驗」每條附機械檢查指令，宣稱不算證據。
- 開完 PR 在 diff 上替「看似可疑但刻意」的決定留少量 inline comment，測試檔不留。

## 7. Code review

- 用乾淨 context 審：[`../review-harness/`](../review-harness/) 的 `/clean-review`。不在寫 code 的同一個對話裡自審。
- 時機：全部實作完跑一次，修完對最終 head 再跑一次，**上限兩輪**。不要每段、每個 commit 跑。
- Claude 自己判斷該 review 時要先問；我直接打 `/clean-review` 就是授權一輪。
- 審查經驗清單：[`../review-harness/skills/clean-review/references/review-lessons.md`](../review-harness/skills/clean-review/references/review-lessons.md)，寫 plan 時也拿來預先自查。

## 8. 小咒語

- `ELI5`（Explain Like I'm 5）：快速理解一個機制。
- `TL;DR`：快速整理一大段資訊。
- `grill-me`：讓 Claude 反過來追問我，把需求問清楚再動手。來自 [mattpocock/skills](https://github.com/mattpocock/skills)：在 `/plugin` 從官方 marketplace 裝 `mattpocock-skills`，指令是 `/mattpocock-skills:grill-me`。
