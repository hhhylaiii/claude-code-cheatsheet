# plan.json

`remix prepare` 會填好大部分欄位，通常只需要寫 `sections`。

| 欄位 | 意思 |
| --- | --- |
| `steps` | 一小節切成幾格：16 是四拍，12 是三拍感（6/8、慢搖） |
| `bar_seconds`、`first_bar` | 原曲一小節幾秒、第 0 小節從第幾秒開始 |
| `rate256` | 加速倍率的分子，倍率是 `rate256 / 256`。只能是整數，因為 macOS 的變速工具只有 1/256 的精度，用其他倍率人聲會慢慢跑掉 |
| `style` | `drill` 或 `jersey` |
| `sections` | 依播放順序排的段落，`bars` 是**原曲**的小節編號，含頭尾，可以跳、可以重複 |
| `hits` | 每次進副歌炸那一下的聲音，依序使用，不夠就循環 |
| `minor` | 小和弦的小節編號，`prepare` 會填；炸那一下的和弦大小調照它 |
| `levels` | 覆寫音量（dB），鍵：`hit vox low kick snr roll hat perc hey fx bass lead gtr bed`（`perc` 是搖鈴和鈴鼓） |
| `roots` | 每小節前半、後半的根音，808 照它走。表格上的和弦明顯不對時改這裡 |

## 段落種類

| `type` | 內容 | 用在哪 |
| --- | --- | --- |
| `intro` `calm` | 只有原曲和人聲 | 想留白的地方 |
| `quiet` | 小聲的鈸、少量大鼓 | 開頭 |
| `build` | 同上再加小鼓；接到 `drop` 或 `last` 時，自動加滾奏、一拍留白、重擊 | 副歌前，至少 2 小節，建議 4 |
| `drop` | 全套鼓、808、低八度人聲、喊聲 | 副歌 |
| `last` | 同 `drop`，更滿 | 最後一次副歌 |
| `post` | 較少的大鼓 | 副歌後的過門 |
| `verse` | 全套鼓，原曲伴奏較完整 | 主歌 |
| `half` | 長 808、拆開的鼓 | 主歌中間 2 小節的變化；只剩 1 小節要過場時用 `calm`，用 `half` 會像絆到（使用者說過「怪怪的」） |
| `out` | 收尾 | 結尾 4 小節 |

段落可以多寫 `"low": 0.5` 調整低八度人聲（0 關掉）。

## 炸那一下的聲音（`hits`）

以下全部是真實樂器的錄音，音高自動調到那一小節的根音與和弦：

| 名稱 | 聲音 |
| --- | --- |
| `piano` | 平台鋼琴最低的幾個八度重敲，尾音長 |
| `orchestra` | 整個管弦樂團齊奏一個短和弦 |
| `strings` | 低音弦樂加定音鼓，連拉三下 |
| `drums` | 一排巨鼓齊打一句短節奏 |
| `gong` | 大鑼，底下墊鋼琴與低音提琴 |

不想要樂器聲時用這兩個，`prepare` 不會自動選，要自己寫進 `hits`：

| 名稱 | 聲音 |
| --- | --- |
| `kick` | 只有這首歌自己的大鼓，前一拍完全只剩人聲，沒有銅鈸漸強和預敲 |
| `bassdrum` | 同上，底下多墊一顆音樂會大鼓，尾音較長 |

這時 `levels.hit` 設 0 到 1.5，`levels.roll` 降到 −4.5 左右，否則 `midrange jump` 會過不了。

上面五種樂器都疊了管弦樂大鼓、定音鼓，再加音樂廳回音。前面兩小節會自動抽掉低音並收窄，用銅鈸漸強帶進來。
前一拍敲一下樂器、吸一口氣，然後整組鼓和低音從第一拍全部回來；樂器重擊疊在上面，去掉低頻，讓大鼓和低音獨佔。

錄音來自 Versilian 的 VCSL 與 VSCO 2 CE（CC0，可自由使用），第一次用到時下載到 `~/Library/Caches/remix/samples/`，約 100 MB。
那個資料夾每首歌共用，清暫存時不要刪。新增樂器改 `scripts/sampler.py`，新增炸法改 `scripts/landings.py`。
使用者退過：合成銅管的變奏、汽笛、合唱、合成或罐頭爆炸聲、槍聲、虎吼（說過「聽起來很廉價」）。

鼓一直在打的地方，每 8 小節會把大鼓和低音抽掉 1–4 拍再放回來（沒人唱的地方只抽 1 拍），不必在 plan 裡寫。

副歌第 9 小節起自動多一層真實的搖鈴和鈴鼓，所以 `drop`、`last` 建議排 12 小節以上，只排 8 小節就聽不到這個變化。
Jersey Club 整首都有搖鈴；Drill 只在副歌後半出現。

## 範例：三拍，《Beautiful Things》，`rate256` 311

```json
"sections": [
  {"type": "quiet", "bars": [42, 45]}, {"type": "build", "bars": [46, 49]},
  {"type": "drop", "bars": [50, 61]}, {"type": "post", "bars": [62, 65]},
  {"type": "verse", "bars": [66, 71]}, {"type": "half", "bars": [72, 73]}, {"type": "verse", "bars": [74, 77]},
  {"type": "build", "bars": [78, 81]}, {"type": "last", "bars": [82, 93]},
  {"type": "post", "bars": [94, 97]}, {"type": "out", "bars": [98, 101]}
]
```

## 範例：四拍，《Babydoll》，`rate256` 269

```json
"sections": [
  {"type": "quiet", "bars": [2, 3]}, {"type": "build", "bars": [4, 7]},
  {"type": "drop", "bars": [8, 19]}, {"type": "post", "bars": [20, 23]},
  {"type": "verse", "bars": [24, 29]}, {"type": "half", "bars": [30, 31]}, {"type": "verse", "bars": [32, 47]},
  {"type": "build", "bars": [48, 51]}, {"type": "last", "bars": [52, 63]}, {"type": "out", "bars": [64, 67]}
]
```
