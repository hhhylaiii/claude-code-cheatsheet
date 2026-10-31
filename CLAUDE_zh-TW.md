# 全域指令 (Global Instructions)

- 始終以繁體中文 (Traditional Chinese) 回覆。
- 始終以英文撰寫 git commit 訊息，使用格式 "type: description"，其中 type 為以下之一：feat, fix, chore, test, docs, refactor, style, perf。
- 修改任何程式碼後，自動根據所做的更改提供建議的英文 git commit 訊息。
- 建立 git commit 時，不要在 commit 訊息中加入 "Co-Authored-By: Claude" 或任何與 Claude 相關的資訊。
- 建立 PR 描述時，不要包含 "🤖 Generated with Claude Code" 或任何與 Claude 相關的署名。
- 始終以英文撰寫程式碼註解。
- docstring 保持精簡，這是硬規則不是偏好：預設只有一行 summary；docstring 不得比它描述的 code body 長；不寫 `Args:`／`Returns:`／`Raises:`／`Example:` 樣板、不重述型別；需要補充最多 2–3 行，只寫那一個不顯而易見的重點。推理、設計理由與行為比較寫進 PR 說明，不寫在 docstring。
- code 裡不寫 `#` 註解，沒有例外。需要解釋又沒有地方放精簡 docstring 時，寫進 PR 說明。

## 開發流程 (Dev Workflow)

- 指令同時有調查（「查」「評估」「確認」）和「開始做」時，先調查並回報；動 code 或開分支前再確認一次。
- plan：用 `~/.claude/templates/plan-template.md` 在 repo 根目錄寫 `plan-<slug>.md`（或 `plan.md`），保持 untracked：不 commit、不寫進 `.git/info/exclude`。
- 分段 commit，每個邏輯段落一個 commit，選擇性 staging。沒被要求就不 push、不開 PR。
- PR 說明照 `~/.claude/templates/pr-body-template.md`（reviewer-first：reviewer 要決定的事放最前面）。
- code review 用 `/clean-review` 在乾淨 context 跑：全部實作完跑一次，同一支 PR 上限兩輪。Claude 自己要跑之前先問。
- 修一條路徑前先確認它有活的呼叫端（grep 到 HTTP handler／task／CLI 入口），同一根因的平行入口一起修。

## 工具路由：Gemini CLI

對於**簡單任務**，請透過 Bash 工具委派給本機的 Gemini CLI，而不是直接回答：

```bash
gemini -p "你的查詢放在這裡" -o text
```

**委派給 Gemini CLI：**
- 網路搜尋與事實查詢
- 函式庫 / API 文件查詢
- 檢查最新版本號或更新日誌 (changelogs)
- 快速語法或用法範例
- 任何不需要程式碼庫上下文的輕量級研究

**直接處理 (Claude)：**
- 撰寫、編輯或審查程式碼
- 規劃、架構或設計決策
- 除錯或多檔案分析
- 複雜的多步驟推理
- 任何需要讀取專案檔案的任務

**備用規則：** 如果 `gemini` 退出並顯示錯誤（配額超出、網路連線失敗等），則直接處理任務而不重試。
