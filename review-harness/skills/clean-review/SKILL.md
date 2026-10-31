---
name: clean-review
description: >-
  在乾淨 context 裡審查一份 diff 或一支 PR：開全新的 reviewer subagent，只餵 diff 指令、repo 規範與驗收清單，
  不餵這段對話；平行找問題 → skeptic 反證 → 信心分數過濾 → reviewer-first 報告（人要判斷的事擺最上面）。
  用法：/clean-review [<PR URL 或編號>] [--spec <path>] [--deep] [--comment] [--fix]。
  觸發：「review 這支 PR」「幫我審 diff」「開 PR 前審一次」「clean review」。
argument-hint: "[<PR URL 或編號>] [--spec <path>] [--deep] [--comment] [--fix]"
allowed-tools: Bash, Read, Grep, Glob, Agent
---

# /clean-review — 乾淨 context 的程式碼審查

一句話心法：**好的 review 不是再想一遍剛剛寫了什麼，而是假裝沒寫過這段 code，只看 diff 挑毛病。**

寫 code 的那個對話已經相信「這樣是對的」，裡面還塞滿「為什麼這樣寫」的解釋。拿同一個 context 自審，reviewer 會被那些解釋說服，替 bug 找藉口。所以這支 skill 的唯一鐵則：

> review 一律在新開的 subagent 裡跑；subagent 的 prompt 只有 diff 指令、規範、驗收清單，絕不放這段對話的任何內容（包括你對改動的摘要、你覺得哪裡有風險）。

## 何時可以跑

- 使用者直接打 `/clean-review` ＝ 授權跑一輪。
- 你自己判斷「該 review 了」（例如 plan 寫收尾要審）→ 先問一句，說明這是第幾輪、diff 多大、會開哪些 reviewer，使用者說跑才跑。
- 同一支 PR／分支**上限兩輪**：第 1 輪在實作全部完成後，第 2 輪在修完 findings 的最終 head。第 2 輪後仍有必修就修、回報，不自己跑第 3 輪。
- 不要每個 commit、每一段都跑：前段的 findings 常被後段自然改掉，白燒 token。

## Step 1：解析 diff（只記指令字串，不貼內容）

`$ARGUMENTS` 帶 PR：

- 完整 URL → 從 URL 取 `owner/repo` 與編號。
- 純編號 → 用 cwd 的 repo（`gh repo view --json nameWithOwner -q .nameWithOwner`）。

```bash
gh -R "$OWNER/$REPO" pr view "$PR" --json title,body,baseRefName,headRefName,additions,deletions,files
DIFF_CMD="gh -R $OWNER/$REPO pr diff $PR"
```

沒帶 PR：

```bash
PR=$(gh pr view --json number -q .number 2>/dev/null)
```

有 PR 就照上面走；沒有就審當前分支對預設分支的 diff：

```bash
BASE=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null | sed 's#^origin/##')
[ -n "$BASE" ] || BASE=$(gh repo view --json defaultBranchRef -q .defaultBranchRef.name 2>/dev/null)
[ -n "$BASE" ] || BASE=main
git fetch origin "$BASE" --quiet
MERGE_BASE=$(git merge-base HEAD "origin/$BASE")
DIFF_CMD="git -C $(git rev-parse --show-toplevel) diff $MERGE_BASE...HEAD"
```

分支 diff 是空的（人在預設分支上）→ 依序改用 `git diff --cached`、`git diff`，取第一個有內容的。都空就回報「沒有可審的改動」並停。

**規模檢查**：PR 用 `additions + deletions`，本地用 `git diff --shortstat`。超過約 500 行就在報告頂端提醒「建議拆小」，但照樣審。

## Step 2：找規範與驗收清單

**規範**：不在這裡摘要任何 repo 規則。把下面這些路徑交給 subagent，叫它自己讀：

- 被審 repo 根目錄的 `REVIEW.md`、`CLAUDE.md`、`AGENTS.md`、`CONTRIBUTING.md`（有哪個讀哪個；`REVIEW.md` 的嚴重度階層照用）
- 本 skill 目錄下的 `references/review-lessons.md`（跨專案的審查經驗清單；預設安裝在 `~/.claude/skills/clean-review/references/review-lessons.md`，交給 subagent 時寫展開後的絕對路徑）

**驗收清單**（決定要不要開 spec auditor），依序找第一個存在的：

1. `--spec <path>` 指定的檔案
2. repo 根目錄的 `.review/spec-*.md`
3. repo 根目錄的 plan 檔（`plan.md`、`plan-*.md`）裡的「驗收清單」一節

找不到就**不開** spec auditor，報告寫「無驗收清單可比對」。不要自己編驗收條件：審別人的 PR 時本機通常沒有作者的 plan，這是正常的。

## Step 3：平行開 reviewer（同一則訊息送出）

| Subagent（`subagent_type`） | 何時開 | 看什麼 |
| --- | --- | --- |
| `clean-reviewer` | 永遠 | 正確性、安全、效能、假綠測試、規範、根因深度、修法規模 |
| `clean-spec-auditor` | 有驗收清單 | 每條驗收項 PASS／FAIL／UNCERTAIN，附 file:line |

每個 prompt 只包含：

1. `DIFF_CMD`（叫它自己跑；PR 路徑另給 `baseRefName`，本地路徑另給 `MERGE_BASE`，讓它能讀修改前的檔案）
2. 被審 repo 的根目錄路徑與 Step 2 的規範檔清單
3. 驗收清單的路徑（只給 spec auditor）
4. 一句「你看不到開發對話，這是刻意的；只依 diff 與你自己讀到的 code 判斷」

`--deep`（合併前的重裝關卡、或碰到 auth／金流／migration／資料刪除時才用，token 成本約一般模式的 3–5 倍）：`clean-reviewer` 改成依維度開多個，各帶一個 `FOCUS`，同一則訊息平行送出：

- `correctness`：邏輯、邊界、競態、回歸（含擴張型回歸）
- `security`：輸入驗證、權限、機密外洩、注入
- `performance`：查詢形狀、N+1、熱路徑上的重運算、記憶體
- `tests`：假綠測試、被釘死的測試沒跟著改、mock 忠實度
- `before-after`：讀 base 版本還原每個修改點原本的行為，逐點比對修改後的行為差異，標「規格內」或「規格外」；規格外的差異就是回歸候選

## Step 4：反證（砍假陽性）

收齊 findings 後，開 `clean-skeptic` subagent，把**全部 findings 的原文**（不是你的摘要）＋ `DIFF_CMD` ＋ repo 根目錄交給它。它逐條去讀真實 code，盡力證明每條是錯的，回 `KEEP`／`DROP`、最終信心分數與證據。

- 一般模式：1 個 skeptic 看全部 findings。
- `--deep`：2 個 skeptic 各自獨立看（同一則訊息送出）；一條 finding 只有在兩個都判 `DROP` 且都附 file:line 證據時才砍。

## Step 5：彙整與過濾

1. 合併重複（多個 reviewer 講同一件事算一條，保留證據最完整的那份）。
2. 丟掉最終信心 < 0.6 的；**例外**：severity 是 blocker 的照留，標「待人確認」。
3. **一致性、慣例、產品呈現的取捨類 finding 不准用分數自動砍**，一律放進「👀 需要人判斷」，註明這是取捨不是缺陷。分數只能裁掉可查證的事實。
4. 每一條被否決的 finding，否決依據要寫進「🤖 AI 已驗」並附 file:line；找不到 file:line 的不准否決。
5. 程式碼裡標了 `[skip-harness]` 的地方是作者刻意豁免，降為 informational。

## Step 6：reviewer-first 報告

```
## 🔍 Clean Review — <PR #n 標題 ／ branch 名>

**範圍**：<DIFF_CMD> ｜ **規模**：+A −D（✅ 500 行內 ／ ⚠️ 偏大建議拆）｜ **驗收清單**：<路徑 ／ 無>
**Reviewer**：clean-reviewer ×N、spec-auditor <有／無>、skeptic ×N ｜ **第幾輪**：1／2

### 👀 需要人判斷（先看這裡）
<只放機器不能替你決定的：產品取捨、規格意圖、驗收項 FAIL／UNCERTAIN、待人確認的 blocker。通常 0–5 條，沒有就寫「無」。>
1. `path/file.py:88` — 一句話講要判斷什麼、為什麼 AI 不敢自己決定。

### 🤖 AI 已驗（可略過）
- 每條都附 file:line 或指令，例：無 N+1，列表已 prefetch（`views.py:42`）
- 被否決的 finding 與否決依據

### ❌ 必修（blocker／信心 ≥ 0.9）
1. **[類別]** `path:line` — 為什麼是問題
   **Fix**：最小、可照做的修法

### ⚠️ 重要（0.75–0.89）
### 💡 一般（0.6–0.74）

---
結論：✅ 通過 ／ ⚠️ 通過，附 N 條建議 ／ ❌ 未通過，N 條必修
砍掉 W 條低信心或已反證的 finding。
```

## Flags

- `--comment`：把 ≥ 0.75 的 findings 貼成 PR inline comment，「👀」放 review summary。**這是別人看得到的寫入動作**：先把要貼的內容整份列給使用者，同意才送。
- `--fix`：只套安全、機械的修正（移除除錯輸出、補型別、拼字），不動 migration、測試、lockfile、依賴，不做大於 30 行或跨 3 個以上檔案的修改；套完重跑 Step 1–5 一次確認沒製造新問題。只改工作目錄，不 commit、不 push。

## 紅線

- 不在當前對話自審；subagent prompt 不含這段對話。
- 除了 `--comment`、`--fix`，全程唯讀：不 commit、不 push、不切分支。
- 不自己編驗收條件。
- 同一支 PR 上限兩輪。
