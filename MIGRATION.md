# Migrating This Setup to a New Mac

Rebuilds this Claude Code environment on a fresh macOS machine, including the
terminal setup it depends on.

Exact contents of every file referenced here are documented in
[my-config.md](my-config.md).

---

## Before you begin — human bootstrap

An agent cannot install or authenticate the tool it is running inside, so do
these three by hand first, then hand off:

```bash
# 1. Install Claude Code (Phase 3)
curl -fsSL https://claude.ai/install.sh | bash

# 2. Clone this repo
git clone https://github.com/hhhylaiii/claude-code-cheatsheet.git

# 3. Start Claude Code and log in
cd claude-code-cheatsheet && claude      # then run /login
```

Then point the agent at this file. Expect a lot of permission prompts on a fresh
machine — there is no allowlist yet. Consider a more permissive permission mode
for the session, and stay nearby: roughly six steps need you personally.

---

## For the Claude Code agent reading this

If you are Claude Code running on the new machine and the user pointed you at
this file, this is your task list:

1. **Phase 3 and the login half of Phase 6 are already done** — the user did
   them to get you running. Verify with `claude --version` and move on. You
   cannot install or authenticate yourself.
2. Your scope is Phases 1, 2, 4, 5, and the non-login parts of Phase 6.
3. Work through them **in order** — Phase 5 must come after Phase 4, because the
   ECC installer rewrites `~/.claude/settings.json`.
4. Before each install step, check whether the tool is already present
   (`which brew`, `which gemini`, …) and skip what is already done.
5. **Hand these back to the user** — you cannot complete them:
   `xcode-select --install` (GUI dialog), the Homebrew installer (sudo
   password), the oh-my-zsh installer (interactive, and it overwrites
   `~/.zshrc` — back up any existing one first), `gemini` first-run login
   (browser OAuth), the Chrome extension and its per-site permissions,
   re-connecting claude.ai connectors, and pasting real API keys. Never invent
   credentials.
6. Remember that **shell state does not persist between your Bash calls**.
   Exporting `ECC_HOOK_PROFILE` in one call does not carry to the next — write
   it into `~/.zshrc` and verify by reading the file, not by echoing the
   variable.
7. Finish by running the verification checklist at the bottom, reporting which
   items passed, and telling the user to **restart Claude Code**. `CLAUDE.md`,
   `settings.json`, and the ECC hooks are all read at session start, so none of
   what you just installed is active in your own session.

---

## What travels and what doesn't

| Category | Items | Action |
|----------|-------|--------|
| **Copy from this repo** | `CLAUDE.md`, `notification-permission-filter.js`, `ccstatusline/settings.json`, the `settings.json` fragments and `.zshrc` snippets in `my-config.md` | Copy by hand into place |
| **Installed by this repo's `install.sh`** | `output-styles/owen-brief.md`, the `/clean-review` skill, the `clean-*` agents, `habits/templates/*.md` | `./install.sh --link` (after ECC) |
| **Rebuilt by installer** | `~/.claude/rules/`, `agents/`, `commands/`, `skills/`, `hooks/`, `scripts/`, ECC's hooks in `settings.json`, `mcp-configs/mcp-servers.json` | Re-run ECC `install.sh`; never hand-copy |
| **Never copy** | `~/.claude.json`, `history.jsonl`, `session-data/`, `sessions/`, `session-env/`, `telemetry/`, `cache/`, `backups/`, `file-history/`, `paste-cache/`, `shell-snapshots/`, `bash-commands.log`, `cost-tracker.log` | Leave behind — machine-local state |

`~/.claude.json` is the critical one: it holds the OAuth session, `userID`, and
`machineID` of the **old account**. Copying it to a machine that will log in with
a different account causes login conflicts. Let Claude Code regenerate it.

---

## Phase 1 — System prerequisites

```bash
# Xcode Command Line Tools
xcode-select --install

# Homebrew
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Node.js (required by ECC hooks and ccstatusline)
brew install node

# bun (optional — only if you want the $BUN_INSTALL PATH entry to resolve)
curl -fsSL https://bun.sh/install | bash
```

---

## Phase 2 — Shell environment

```bash
# oh-my-zsh
sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"

# zsh-autosuggestions (Homebrew — NOT an oh-my-zsh plugin)
brew install zsh-autosuggestions

# oh-my-zsh custom plugins
git clone https://github.com/zsh-users/zsh-syntax-highlighting.git \
  ${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins/zsh-syntax-highlighting
git clone https://github.com/paulirish/git-open.git \
  ${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins/git-open
```

Then apply the `~/.zshrc` block from
[my-config.md → Terminal / Shell Setup](my-config.md#terminal--shell-setup):
theme, `plugins=(...)`, `DEFAULT_USER`, the autosuggestion highlight style and
`source` line, the `_my_tab_behavior` Tab binding, and `ECC_HOOK_PROFILE`.

```bash
source ~/.zshrc
```

> Skip the `Added by Antigravity` PATH lines from the old machine — they point at
> a locally installed IDE and are re-added by that IDE if you install it.

---

## Phase 3 — Claude Code

> Already done if you followed the bootstrap section above — just verify.

```bash
# Native install (installs to ~/.local/share/claude, symlinked at ~/.local/bin/claude)
curl -fsSL https://claude.ai/install.sh | bash

# Ensure ~/.local/bin is on PATH (already in the .zshrc block from Phase 2)
claude --version
```

Also install the Gemini CLI used by the tool-routing rule in `CLAUDE.md`:

```bash
brew install gemini-cli
gemini            # first run requires an interactive login
```

---

## Phase 4 — ECC (everything-claude-code)

Installs the rules, agents, commands, skills, and hooks referenced throughout
[README.md](README.md).

```bash
git clone https://github.com/affaan-m/everything-claude-code.git
cd everything-claude-code
npm install
./install.sh --profile full
```

`ECC_HOOK_PROFILE="standard"` must already be exported (Phase 2) or the hooks
install but never fire.

---

## Phase 5 — Personal config from this repo

Run this **after** Phase 4 — `install.sh` writes `~/.claude/settings.json`, so
personal keys merged in earlier would be lost.

```bash
git clone https://github.com/hhhylaiii/claude-code-cheatsheet.git
cd claude-code-cheatsheet

# Global instructions
cp CLAUDE.md ~/.claude/CLAUDE.md

# Output style, /clean-review harness, plan and PR templates
./install.sh --dry-run
./install.sh --link

# Status line
npm install -g ccstatusline@2.2.30
mkdir -p ~/.config/ccstatusline
cp ccstatusline/settings.json ~/.config/ccstatusline/settings.json

# Notification filter hook
mkdir -p ~/.claude/scripts/hooks
cp notification-permission-filter.js ~/.claude/scripts/hooks/
```

Then merge the personal keys from
[my-config.md → `~/.claude/settings.json`](my-config.md#claudesettingsjson)
into the existing `~/.claude/settings.json`: `model`, `outputStyle`,
`attribution`, `modelSettings`, `statusLine`, `theme`, `tui`, `showTurnDuration`,
and the `Notification` hook. Leave every ECC-generated hook alone.

> `install.sh` must run after ECC: the `clean-` prefix keeps the review agents from
> colliding with ECC's own `code-reviewer`, but ECC's installer still owns
> `~/.claude/agents/` and `skills/`. Re-run `./install.sh --link` after any ECC reinstall.
> The two-line ccstatusline layout with usage quotas is optional — see
> [my-config.md → ccstatusline](my-config.md#ccstatusline).

> `~` does not expand inside JSON. Absolute paths in `settings.json` must be
> written out in full, with `YOUR_USERNAME` replaced by the new account's
> short username (check with `whoami` — it may differ from the old machine).

---

## Phase 6 — Account-level setup

These follow the **Claude account**, not the machine, so a different account
means setting them up again from scratch:

```bash
claude          # then run /login and complete the OAuth flow
```

| Item | How |
|------|-----|
| Login | `/login` inside Claude Code |
| Model / effort defaults | `/model` and `/effort`, or the `settings.json` keys from Phase 5 |
| claude.ai connectors (Google Drive, Notion, …) | Re-connect under the new account at claude.ai |
| Claude in Chrome | Install the Chrome extension, then grant per-site permissions |
| MCP server API keys | `~/.claude/mcp-configs/mcp-servers.json` ships with placeholders — paste real keys from your password manager. Never commit real keys; this repo is public |

Project memories under `~/.claude/projects/*/memory/` are keyed by absolute
project path (e.g. `-Users-OLDNAME-Project`). They are optional to migrate, and
if the new machine's username differs the directory names must be renamed to
match or Claude Code will not find them.

---

## Verification checklist

```bash
claude --version                 # Claude Code installed
echo $ECC_HOOK_PROFILE           # -> standard
gemini --version                 # Gemini CLI installed
ls ~/.claude/CLAUDE.md           # global instructions in place
ls ~/.claude/scripts/hooks/notification-permission-filter.js
ls ~/.claude/commands | head     # ECC commands installed
ls ~/.claude/output-styles/owen-brief.md ~/.claude/skills/clean-review/SKILL.md
ls ~/.claude/agents/clean-*.md   # clean-reviewer, clean-spec-auditor, clean-skeptic
ls ~/.claude/templates/          # plan-template.md, pr-body-template.md
command -v ccstatusline          # status line binary on PATH
```

Then inside Claude Code:

- `/doctor` reports no configuration errors
- The status line renders `Model: … · <effort> | ctx N%`
- Replies follow owen-brief (status first, `**TL;DR**` on long answers)
- `/clean-review` is listed, and `/agents` shows the three `clean-*` agents
- `/plan` resolves — confirms ECC commands loaded
- Claude replies in Traditional Chinese — confirms `CLAUDE.md` is being read

In the terminal:

- Typing a previously used command shows a blue-highlighted suggestion
- `Tab` at end-of-line accepts that suggestion; `Tab` mid-line still completes normally
