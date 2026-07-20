# 遷移至新 Mac (Migrating to a New Mac)

在全新的 macOS 機器上重建此 Claude Code 環境，包含它所依賴的終端機設定。

此處引用的每個檔案的完整內容，皆記錄於 [my-config.md](my-config.md)。

---

## 給讀到這份文件的 Claude Code agent

如果你是在新機器上執行的 Claude Code，而使用者要你看這份文件，以下是你的任務清單：

1. **依序**執行下方各階段 — 階段 5 必須在階段 4 之後，因為 ECC 安裝程式會覆寫
   `~/.claude/settings.json`。
2. 每個安裝步驟前，先檢查工具是否已存在（`which brew`、`claude --version`…），
   已完成的就跳過。
3. 遇到任何需要互動的環節請停下來詢問使用者：shell 登入、OAuth 流程、API 金鑰、
   瀏覽器擴充功能權限。不要自行編造憑證。
4. 最後執行底部的驗證檢查清單，並回報哪些項目通過。

---

## 哪些要搬，哪些不要搬

| 類別 | 項目 | 動作 |
|------|------|------|
| **從此 repo 複製** | `CLAUDE.md`、`statusline-command.sh`、`notification-permission-filter.js`，以及 `my-config.md` 中的 `settings.json` 片段與 `.zshrc` 片段 | 手動複製到對應位置 |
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

# Node.js（ECC hooks 是 Node 腳本，必裝）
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

# 狀態列腳本
cp statusline-command.sh ~/.claude/statusline-command.sh
chmod +x ~/.claude/statusline-command.sh

# 通知過濾 hook
mkdir -p ~/.claude/scripts/hooks
cp notification-permission-filter.js ~/.claude/scripts/hooks/
```

接著把 [my-config.md → `~/.claude/settings.json`](my-config.md#claudesettingsjson)
中的個人設定合併進既有的 `~/.claude/settings.json`：`model`、`effortLevel`、
`statusLine` 以及 `Notification` hook。ECC 產生的 hooks 一律不要動。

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
```

接著在 Claude Code 內確認：

- `/doctor` 沒有回報設定錯誤
- 自訂狀態列有正常顯示（context % 與用量進度條）
- `/plan` 可以解析 — 確認 ECC 指令已載入
- Claude 以繁體中文回覆 — 確認 `CLAUDE.md` 有被讀取

在終端機內確認：

- 輸入曾用過的指令時會出現藍色 highlight 的建議
- 游標在行尾時 `Tab` 會接受該建議；游標在行中時 `Tab` 仍正常做補全
