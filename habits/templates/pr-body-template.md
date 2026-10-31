# Pull Request 摘要

<一段：這支 PR 做什麼、對應哪個 issue；跨 repo 時另一端 PR 與合併順序。>

## 👀 Reviewer 要判斷的事

只放**真的需要人拍板**的事（產品取捨、權限／安全決策、schema 改法、營運參數）。說明性內容放 Summary。

| # | 事項 | 採用的做法 | 理由 | 可逆？ |
| --- | --- | --- | --- | --- |
| K1 | … | … | … | 是 |

## Summary

- S1 …
- S2 …

## Why

<根因或需求背景；issue 建議的修法沒採用時，寫理由與證據；為什麼不是更小的修法。>

## Changes by area

### <模組>
- `<file>`：…

### 契約變更與消費端盤點（改了欄位語意／回應形狀／分頁行為才寫）

| 讀寫該值的位置 | 處置 |
| --- | --- |
| `<file>` | 已改／不受影響＋理由／待另一支 PR |

## Test evidence

- CI：run <id> 綠，jobs …
- 手動實測：<步驟與結果>
- 未驗／驗不到：…（寫天花板，不寫假結果）

## ✅AI已驗（reviewer可略過）

每條附機械檢查指令，不憑印象：

- [ ] 無 `#` 註解：`git diff origin/<base>...HEAD | grep -nE '^\+\s*#'` → 0 筆
- [ ] docstring 一行且不長於本體
- [ ] 型別檢查：`<pyright／tsc 指令>` 無新增錯誤
- [ ] lint：`<ruff／eslint 指令>`
- [ ] 同家族入口清單（plan §4.0）每列都有處置與驗證
- [ ] `/clean-review`：第 1 輪 <n> 條已修、留給人 <m> 條；第 2 輪（head `<sha>`）0 條必修

## Link

- Issue：<url>
- plan：`plan-<slug>.md`（本機，不入 repo）

## 提交檢查清單

照 repo 的 PR template 逐項勾；不適用寫 N/A 與原因；有部署風險（`atomic = False` migration、資料回填）自己加一條。
