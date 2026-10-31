# 個人 code review harness：`/clean-review`

> 最後更新：2026-10-31

一支 skill＋三個 subagent，在乾淨 context 裡審 diff 或 PR。只依賴 Claude Code 本身、`git` 與 `gh`，不需要任何外部 plugin。

## 為什麼要乾淨 context

寫 code 的對話已經相信「這樣是對的」，裡面塞滿「為什麼這樣寫」的解釋。在同一個 context 自審，reviewer 會被那些解釋說服。`/clean-review` 開全新的 subagent，prompt 裡只有 diff 指令、repo 規範與驗收清單，不放對話內容；reviewer 自己跑 `git diff`／`gh pr diff`，讀到的是事實而不是轉述。

## 流程

```
/clean-review [PR]
  │
  ├─ Step 1  解析 diff 指令（PR → gh pr diff；否則 merge-base...HEAD → staged → unstaged）＋規模檢查
  ├─ Step 2  規範：被審 repo 的 REVIEW.md／CLAUDE.md／AGENTS.md＋review-lessons.md
  │          驗收清單：--spec → .review/spec-*.md → plan 檔的「驗收清單」一節（沒有就不開 auditor）
  ├─ Step 3  平行開 reviewer
  │            clean-reviewer       永遠開（--deep 時依維度開 5 個）
  │            clean-spec-auditor   有驗收清單才開
  ├─ Step 4  clean-skeptic 逐條反證（--deep 開 2 個，兩個都推翻才砍）
  ├─ Step 5  合併重複、信心 < 0.6 砍掉（blocker 例外）、取捨類一律交給人
  └─ Step 6  reviewer-first 報告：👀 人要判斷 → 🤖 AI 已驗 → ❌ 必修 → ⚠️ 重要 → 💡 一般
```

| 檔案 | 角色 |
| --- | --- |
| [`skills/clean-review/SKILL.md`](skills/clean-review/SKILL.md) | 指令本體：解析 diff、決定開哪些 reviewer、彙整與輸出格式 |
| [`agents/clean-reviewer.md`](agents/clean-reviewer.md) | 正確性、安全、效能、假綠測試、資料格式、規範、根因深度、修法規模 |
| [`agents/clean-spec-auditor.md`](agents/clean-spec-auditor.md) | 驗收清單逐條 PASS／FAIL／UNCERTAIN，附 file:line |
| [`agents/clean-skeptic.md`](agents/clean-skeptic.md) | 對 findings 做對抗式反證，沒證據不准砍 |
| [`skills/clean-review/references/review-lessons.md`](skills/clean-review/references/review-lessons.md) | 跨專案審查經驗清單（reviewer 讀，寫 plan 時自查也用） |

## 安裝

```bash
git clone https://github.com/hhhylaiii/claude-code-cheatsheet.git
cd claude-code-cheatsheet
./install.sh --dry-run     # 先看會放哪些檔
./install.sh --link        # symlink 安裝；之後 git pull 就更新
```

裝完重開 Claude Code。`/clean-review` 出現在指令清單，`/agents` 看得到 `clean-reviewer`、`clean-spec-auditor`、`clean-skeptic`。

命名刻意加了 `clean-` 前綴：ECC 也會裝一個叫 `code-reviewer` 的 agent，同名會互相覆蓋。

## 用法

```text
/clean-review                         審當前分支（有開 PR 就審那支 PR）
/clean-review 42                      審當前 repo 的 PR #42
/clean-review https://github.com/o/r/pull/42
/clean-review --spec plan-login.md    指定驗收清單
/clean-review 42 --deep               合併前的重裝審查（多維度＋雙 skeptic）
/clean-review 42 --comment            把 findings 貼成 PR inline comment（貼之前會先給你看）
/clean-review --fix                   只套安全的機械修正，不 commit
```

## 規則

- 同一支 PR 上限兩輪：實作完一輪、修完對最終 head 一輪。
- Claude 自己想跑 review 時要先問；你直接打 `/clean-review` 就是授權一輪。
- 除了 `--comment`、`--fix`，全程唯讀。
- 不自己編驗收條件：沒有清單就不開 spec auditor。
- 讓專案自己的規則生效：在被審 repo 根目錄放 `REVIEW.md`，寫該專案的慣例、陷阱與「已知誤判」，reviewer 會先讀它再提 finding。

## 成本

一般模式開 2–3 個 subagent（reviewer、可選的 auditor、skeptic）；`--deep` 開 7–8 個，約一般模式的 3–5 倍 token。小改動用一般模式，碰到 auth、金流、migration、資料刪除或要合併前的大 PR 再用 `--deep`。
