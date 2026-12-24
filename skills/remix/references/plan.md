# plan.json

`remix prepare` 會填好大部分欄位，通常只需要寫 `sections`。

| 欄位 | 意思 |
| --- | --- |
| `steps` | 一小節切成幾格：16 是四拍，12 是三拍感（6/8、慢搖） |
| `bar_seconds`、`first_bar` | 原曲一小節幾秒、第 0 小節從第幾秒開始 |
| `rate256` | 加速倍率的分子，倍率是 `rate256 / 256`。只能是整數，因為 macOS 的變速工具只有 1/256 的精度，用其他倍率人聲會慢慢跑掉 |
| `style` | `drill` 或 `jersey` |
| `sections` | 依播放順序排的段落，`bars` 是**原曲**的小節編號，含頭尾，可以跳、可以重複 |
| `levels` | 覆寫音量（dB），鍵：`hit vox low kick snr roll hat hey fx bass lead gtr bed` |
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
| `half` | 長 808、拆開的鼓 | 主歌中間 2 小節的變化 |
| `out` | 收尾 | 結尾 4 小節 |

段落可以多寫 `"low": 0.5` 調整低八度人聲（0 關掉）。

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
