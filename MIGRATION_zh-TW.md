# 遷移至新 Mac (Migrating to a New Mac)

在全新的 macOS 機器上重建此 Claude Code 環境，包含它所依賴的終端機設定。

此處引用的每個檔案的完整內容，皆記錄於 [my-config.md](my-config.md)。

---

## 開始之前 — 需由本人手動完成的啟動步驟

agent 無法安裝或驗證它自己所執行的那個工具，所以以下三件事必須先手動完成，
之後才能交棒給 agent：

```bash
# 1. 安裝 Claude Code（階段 3）
curl -fsSL https://claude.ai/install.sh | bash

# 2. clone 此 repo
git clone https://github.com/hhhylaiii/claude-code-cheatsheet.git

# 3. 啟動 Claude Code 並登入
cd claude-code-cheatsheet && claude      # 接著執行 /login
```

然後再叫 agent 讀這份文件。全新機器上還沒有權限白名單，預期會跳出大量權限確認 —
可考慮該 session 使用較寬鬆的權限模式，並待在旁邊：大約有六個步驟需要你本人操作。

---

## 給讀到這份文件的 Claude Code agent

如果你是在新機器上執行的 Claude Code，而使用者要你看這份文件，以下是你的任務清單：

1. **階段 3 與階段 6 的登入部分已經完成** — 使用者為了讓你能運行已經先做完了。
   用 `claude --version` 確認後就往下走。你無法安裝或驗證你自己。
2. 你的負責範圍是階段 1、2、4、5，以及階段 6 中不需登入的部分。
3. **依序**執行 — 階段 5 必須在階段 4 之後，因為 ECC 安裝程式會覆寫
   `~/.claude/settings.json`。
4. 每個安裝步驟前，先檢查工具是否已存在（`which brew`、`which gemini`…），
   已完成的就跳過。
5. **以下請交回給使用者**，你無法完成：`xcode-select --install`（GUI 對話框）、
   Homebrew 安裝程式（需 sudo 密碼）、oh-my-zsh 安裝程式（互動式，且會覆蓋
   `~/.zshrc` — 請先備份既有檔案）、`gemini` 首次登入（瀏覽器 OAuth）、
   Chrome 擴充功能與其逐站權限、重新連接 claude.ai 連接器、貼上真實 API 金鑰。
   絕不要自行編造憑證。
6. 注意 **shell 狀態不會在你的各次 Bash 呼叫之間保留**。在某一次呼叫中
   export `ECC_HOOK_PROFILE` 不會延續到下一次 — 請把它寫進 `~/.zshrc`，
   並以讀取檔案內容的方式驗證，而不是用 echo 變數。
7. 最後執行底部的驗證檢查清單、回報哪些項目通過，並告訴使用者**重新啟動
   Claude Code**。`CLAUDE.md`、`settings.json` 與 ECC hooks 都是在 session
   啟動時讀取的，所以你剛裝好的東西在你自己這個 session 內都尚未生效。

---

## 哪些要搬，哪些不要搬

| 類別 | 項目 | 動作 |
|------|------|------|
| **從此 repo 複製** | `CLAUDE.md`、`notification-permission-filter.js`、`ccstatusline/settings.json`，以及 `my-config.md` 中的 `settings.json` 片段與 `.zshrc` 片段 | 手動複製到對應位置 |
| **由此 repo 的 `install.sh` 安裝** | `output-styles/owen-brief.md`、`/clean-review` skill、`clean-*` agents、`habits/templates/*.md` | `./install.sh --link`（在 ECC 之後） |
| **由安裝程式重建** | `~/.claude/rules/`、`agents/`、`commands/`、`skills/`、`hooks/`、`scripts/`、`settings.json` 中 ECC 產生的 hooks、`mcp-configs/mcp-servers.json` | 重跑 ECC `install.sh`；絕不手動複製 |
| **絕對不要複製** | `~/.claude.json`、`history.jsonl`、`session-data/`、`sessions/`、`session-env/`、`telemetry/`、`cache/`、`backups/`、`file-history/`、`paste-cache/`、`shell-snapshots/`、`bash-commands.log`、`cost-tracker.log` | 留在舊機器 — 屬於本機狀態 |

`~/.claude.json` 是最關鍵的一個：它存放**舊帳號**的 OAuth session、`userID` 與
`machineID`。把它複製到將以不同帳號登入的機器上會造成登入衝突。讓 Claude Code
自行重新產生即可。

---

## 階段 1 — 系統先決條件

```bash
# Xcode 命令列工具
xcode-select --install

# Homebrew
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Node.js（ECC hooks 與 ccstatusline 都需要，必裝）
brew install node

# bun（選用 — 只有想讓 $BUN_INSTALL PATH 生效才需要）
curl -fsSL https://bun.sh/install | bash
```

---

## 階段 2 — 終端機環境

```bash
# oh-my-zsh
sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"

# zsh-autosuggestions（透過 Homebrew — 不是 oh-my-zsh 外掛）
brew install zsh-autosuggestions

# oh-my-zsh 自訂外掛
git clone https://github.com/zsh-users/zsh-syntax-highlighting.git \
  ${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins/zsh-syntax-highlighting
git clone https://github.com/paulirish/git-open.git \
  ${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins/git-open
```

接著套用 [my-config.md → Terminal / Shell Setup](my-config.md#terminal--shell-setup)
中的 `~/.zshrc` 區塊：主題、`plugins=(...)`、`DEFAULT_USER`、autosuggestion 的
highlight 樣式與 `source` 行、`_my_tab_behavior` 的 Tab 綁定，以及 `ECC_HOOK_PROFILE`。

```bash
source ~/.zshrc
```

> 舊機器上那幾行 `Added by Antigravity` 的 PATH 可以跳過 — 它們指向本機安裝的 IDE，
> 若你安裝該 IDE 它會自行重新加入。

---

## 階段 3 — Claude Code

> 若已依照上方的啟動步驟完成，此階段只需驗證即可。

```bash
# 原生安裝（安裝至 ~/.local/share/claude，並在 ~/.local/bin/claude 建立符號連結）
curl -fsSL https://claude.ai/install.sh | bash

# 確認 ~/.local/bin 在 PATH 上（階段 2 的 .zshrc 區塊已包含）
claude --version
```

同時安裝 `CLAUDE.md` 工具路由規則所使用的 Gemini CLI：

```bash
brew install gemini-cli
gemini            # 首次執行需要互動式登入
```

---

## 階段 4 — ECC (everything-claude-code)

安裝 [README.md](README.md) 全文所引用的 rules、agents、commands、skills 與 hooks。

```bash
git clone https://github.com/affaan-m/everything-claude-code.git
cd everything-claude-code
npm install
./install.sh --profile full
```

`ECC_HOOK_PROFILE="standard"` 必須已經匯出（階段 2），否則 hooks 雖然裝好但永遠不會觸發。

---

## 階段 5 — 從此 repo 還原個人設定

務必在**階段 4 之後**執行 — `install.sh` 會寫入 `~/.claude/settings.json`，
若提早合併個人設定會被覆蓋掉。

```bash
git clone https://github.com/hhhylaiii/claude-code-cheatsheet.git
cd claude-code-cheatsheet

# 全域指令
cp CLAUDE.md ~/.claude/CLAUDE.md

# Output style、/clean-review harness、plan 與 PR 模板
./install.sh --dry-run
./install.sh --link

# 狀態列
npm install -g ccstatusline@2.2.30
mkdir -p ~/.config/ccstatusline
cp ccstatusline/settings.json ~/.config/ccstatusline/settings.json

# 通知過濾 hook
mkdir -p ~/.claude/scripts/hooks
cp notification-permission-filter.js ~/.claude/scripts/hooks/
```

接著把 [my-config.md → `~/.claude/settings.json`](my-config.md#claudesettingsjson)
中的個人設定合併進既有的 `~/.claude/settings.json`：`model`、`outputStyle`、
`attribution`、`modelSettings`、`statusLine`、`theme`、`tui`、`showTurnDuration`
以及 `Notification` hook。ECC 產生的 hooks 一律不要動。

> `install.sh` 必須在 ECC 之後跑：review agents 加了 `clean-` 前綴，不會跟 ECC 自己的
> `code-reviewer` 撞名，但 `~/.claude/agents/`、`skills/` 仍由 ECC 安裝程式管理。
> 之後重裝 ECC，要再跑一次 `./install.sh --link`。
> 帶用量額度的兩行 ccstatusline 版面是選用，見
> [my-config.md → ccstatusline](my-config.md#ccstatusline)。

> JSON 內不會展開 `~`。`settings.json` 中的絕對路徑必須完整寫出，並把
> `YOUR_USERNAME` 換成新帳號的短使用者名稱（用 `whoami` 確認 — 可能與舊機器不同）。

---

## 階段 6 — 帳號層級設定

以下項目跟隨的是 **Claude 帳號**而非機器，所以換帳號等於全部要重新設定一次：

```bash
claude          # 然後執行 /login 完成 OAuth 流程
```

| 項目 | 做法 |
|------|------|
| 登入 | 在 Claude Code 內執行 `/login` |
| 模型 / effort 預設值 | `/model` 與 `/effort`，或用階段 5 的 `settings.json` 設定 |
| claude.ai 連接器（Google Drive、Notion…） | 在新帳號下於 claude.ai 重新連接 |
| Claude in Chrome | 安裝 Chrome 擴充功能，再逐站授予權限 |
| MCP server API 金鑰 | `~/.claude/mcp-configs/mcp-servers.json` 內建的是佔位符 — 從密碼管理器貼上真實金鑰。**絕不要提交真實金鑰，此 repo 是公開的** |

`~/.claude/projects/*/memory/` 下的專案記憶是以絕對專案路徑作為索引
（例如 `-Users-OLDNAME-Project`）。是否遷移為選用；若新機器的使用者名稱不同，
必須重新命名這些目錄以對應新路徑，否則 Claude Code 找不到它們。

---

## 驗證檢查清單

```bash
claude --version                 # Claude Code 已安裝
echo $ECC_HOOK_PROFILE           # -> standard
gemini --version                 # Gemini CLI 已安裝
ls ~/.claude/CLAUDE.md           # 全域指令已就位
ls ~/.claude/scripts/hooks/notification-permission-filter.js
ls ~/.claude/commands | head     # ECC 指令已安裝
ls ~/.claude/output-styles/owen-brief.md ~/.claude/skills/clean-review/SKILL.md
ls ~/.claude/agents/clean-*.md   # clean-reviewer、clean-spec-auditor、clean-skeptic
ls ~/.claude/templates/          # plan-template.md、pr-body-template.md
command -v ccstatusline          # 狀態列執行檔在 PATH 上
```

接著在 Claude Code 內確認：

- `/doctor` 沒有回報設定錯誤
- 狀態列顯示 `Model: … · <effort> | ctx N%`
- 回覆照 owen-brief（第一句是狀態，長回覆有 `**TL;DR**`）
- 指令清單有 `/clean-review`，`/agents` 看得到三個 `clean-*` agent
- `/plan` 可以解析 — 確認 ECC 指令已載入
- Claude 以繁體中文回覆 — 確認 `CLAUDE.md` 有被讀取

在終端機內確認：

- 輸入曾用過的指令時會出現藍色 highlight 的建議
- 游標在行尾時 `Tab` 會接受該建議；游標在行中時 `Tab` 仍正常做補全
