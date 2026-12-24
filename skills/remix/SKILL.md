---
name: remix
description: >-
  給一首歌名，做出一支運動用的 remix mp3：找到電腦裡的音樂檔 → 分離人聲 → 自動抓速度、拍號、和弦 →
  排段落 → 合成鼓和 808、進副歌用真實樂器重擊 → 混音 → 量測驗收 → 打開資料夾。預設又重又酷的 Drill，另附 Jersey Club 供挑選。
  用法：/remix <歌名> [歌手] [--style drill|jersey] [補充要求]。
  觸發：「幫我 remix 這首」「把這首混成運動可以聽的」「用同樣的風格做這首」，或對既有 remix 提出修改
  （鼓大一點、副歌更炸、從 1:02 開始、速度調快）。
argument-hint: "<歌名> [歌手] [--style drill|jersey] [補充要求]"
allowed-tools: Bash, Read, Edit, Write
---

# /remix — 給歌名，交出一支 remix

工具在 `~/.claude/skills/remix/scripts/remix`（以下寫 `remix`）。只支援 macOS，需要 `uv`、`ffmpeg`、`swiftc`。

**開始前先讀 `references/preferences.md`**：那是使用者一版一版挑出來的口味，段落怎麼排、鼓怎麼打都照它。
寫 `plan.json` 前讀 `references/plan.md`：欄位、段落種類、兩首歌的完整範例。

你聽不到聲音。所有判斷都靠量測，回報時要講明這點，不要寫「聽起來很讚」。

## 1. 找歌

```bash
remix find <歌名> <歌手>
```

- 印出 `FILE <路徑>`：直接用。有好幾個時選原曲（official audio 優先於 MV、live、cover），講一句選了哪個。
- 找不到：先換寫法再試一次（只用歌名、英文名、去掉標點）。
- 還是沒有：它會列出 iTunes Store 的購買連結。給使用者最相符的那一條，說明「買了或把檔案放進 `~/Music`，我會自己接著做」，
  然後用背景執行等檔案出現，出現後直接往下做，不必再問：

```bash
remix find <歌名> --wait 10800
```

**不從 YouTube、Spotify 或任何串流服務抓音檔**，也不去找代抓的網站或工具：平台條款不允許，也有著作權問題。
`.m4p`（有保護的檔案）和串流 App 的離線檔不能用。購買由使用者自己按。

## 2. 準備

```bash
remix prepare "<檔案>" --title "<歌名>" --artist "<歌手>"
```

約 30–60 秒。產出 `~/Music/<歌名>-remix/製作檔/plan.json`（段落還是空的），並印出逐小節表：

```text
 50 1:26.0 Eb  Eb   inst -13.2 drums -21.2 [#++.+###]
小節 時間   和弦     伴奏音量   鼓音量      人聲（8 格，# 大聲 + 小聲 . 沒有）
```

先檢查三件事，再往下：

| 看什麼 | 正常 | 不正常時 |
| --- | --- | --- |
| `on_grid` | 0.33 以上 | 低於 0.30 多半不是用節拍器錄的歌，新鼓會和原曲慢慢錯開。告訴使用者，只取速度穩定的一段 |
| `meter_candidates` 前兩名 | 第一名分數明顯較高 | 用你對這首歌的認識判斷三拍或四拍，加 `--bar 秒數 --steps 12或16` 重跑 |
| `downbeat_candidates` 前兩名 | 差 ≥ 0.5 | 看和弦是不是在小節頭換、樂句是不是從小節頭附近開始；不是就加 `--shift N` 重跑 |

## 3. 排段落

在 `plan.json` 填 `sections`。副歌是伴奏最大聲、會重複出現的那幾段；用歌詞結構的知識對照表格確認。

- 從第一次副歌前 4–8 小節開始，**12 秒內進副歌**，而且要從一句歌的開頭進，不要切到字（看人聲欄）。
- 骨架：`quiet → build → drop → post → verse → half → verse → build → last → out`。
- 總長 1:15–2:30。原曲拖沓的地方直接跳過；`bars` 可以剪、可以換順序。
- `last` 用原曲最滿的那次副歌。
- `hits` 是每次進副歌炸那一下的聲音，照順序用。`prepare` 會先填三個別首歌少用的，通常照用就好。
  同一首的三下要不一樣，也不要和上一首同一組。種類見 `references/plan.md`。

## 4. 產生兩個版本

```bash
remix render plan.json --tag Drill
remix render plan-jersey.json --tag Jersey-Club
```

`plan-jersey.json` 是同一份、把 `style` 改成 `jersey`。兩個可以平行跑（各約 40 秒），平行時要各自指定 `--version v1`、`--version v2`。
使用者指定了風格就只做那一種。

最後一行要是 `ALL PASS`。有 `FAIL` 就修設定再產生一次，不要放寬標準：

| FAIL | 先試 |
| --- | --- |
| `jump from the gap`、`louder than the roll`、`midrange jump` | 副歌起點差一小節；或前一段本來就很滿，把前一段改成 `build` 或換成較安靜的小節 |
| `bass gone before it`、`no hiss before it` | 進副歌前一段太滿：換成 `build` 或較安靜的小節；還有嘶聲就 `levels.roll` −2 |
| `groove holds after it` | 副歌第一小節和後面差太多：先看起點有沒有差一小節，再試 `levels.hit` ±1 |
| `not boxy` | 悶：`levels.bed`、`levels.lead` −2，或 `levels.bass` +1 |
| `highs are wide` | 打擊樂被關小了，或自己加的聲音全在正中間；新音色用左右兩個不同的錄音 |
| `tone against the references` | 看它印的頻段是哪一層（`remix who`），調那一層的 `levels` |
| `backing grows after eight bars` | `levels.perc` +2 |
| `voice above backing` | `levels.vox` 加減 1–2 |
| `original drums against grid` | 拍號或第一拍抓錯，回到第 2 步 |

## 5. 交付

1. 做一支比較短片，兩版各取開頭到副歌進來後約 6 秒：
   `remix clip "<資料夾>/0-試聽比較.mp3" "<v1.mp3>" "<v2.mp3>" --start 0 --end 20`
2. `open` 那個資料夾。
3. 回報：檔案位置、每版一句特色、副歌進來的時間點、建議選哪個、哪些是量測而不是聽出來的。請使用者挑一個。

## 6. 修改

使用者用秒數講話，例如「0:07 那個聲音」。**先查那一秒是哪個聲音，再改**，猜錯會改到別的東西：

```bash
remix who plan.json 6 13 --bright
```

| 使用者說 | 調整 |
| --- | --- |
| 大鼓大一點／小一點 | `levels.kick` ±1.5（上限約 1） |
| 片、鈸、嚓嚓聲 | `levels.hat` ±3 |
| 沙沙的搖鈴、鈴鼓 | `levels.perc` ±3 |
| 人聲被蓋住、或伴奏忽大忽小 | `polish.py` 的 `POCKET`（現在 4，越大伴奏讓越多） |
| 拔聲、滾奏 | `levels.roll`；進場時間在 `arrange.py` 的 `late_roll` |
| 進副歌更炸 | `levels.hit` +1.5；或讓前一段更空 |
| 炸得不夠爽 | 先看副歌後面的鼓夠不夠重（`groove holds after it`、`not boxy`），不要先加大爆炸聲；再試 `levels.hit` +1 |
| 進副歌太雜、只要大鼓 | `hits` 改成 `["kick"]`，要厚一點用 `bassdrum`；`levels` 照 `references/plan.md` 那一段設 |
| 炸那下的聲音換一個 | `hits` 換種類；要新的就加真實樂器錄音，不要用合成音效 |
| 快一點 | `rate256` +6 到 +13（約 +4 到 +8 BPM），人聲音高不變；上限約 311 |
| 從 1:02 開始 | 查表格那一秒是第幾小節，改第一段的 `bars` |
| 接話難聽 | 只用整句原唱的電話音回音，不要做切碎的人聲旋律 |

數字以外的改動（新音色、新節奏）改 `scripts/` 裡的程式，改完用一份舊的 plan 重跑，確認其他歌沒被改壞。
使用者認可的新口味寫回 `references/preferences.md`，下一首才會直接做對。

每次修改都是新版本號，舊版留著。使用者選定後，把淘汰的移到垃圾桶（`mv` 到 `~/.Trash`），**不要 `rm`**，也不要動原曲檔。

## 界線

- 成品給使用者自己聽。要上架或公開發佈，得先有原曲的授權，被問到時直接說明。
- 不覆蓋既有檔案，不改使用者的原始音樂檔。
- 暫存在 `~/Library/Caches/remix/`，一首約 0.3–0.5 GB。使用者選定後刪掉那首的資料夾，需要時 30 秒內會重建。
