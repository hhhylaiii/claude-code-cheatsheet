#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: ./install.sh [--link] [--dry-run] [--with-ccstatusline]

Installs the personal Claude Code setup from this repo into ~/.claude:
  output-styles/owen-brief.md        -> ~/.claude/output-styles/
  review-harness/skills/clean-review -> ~/.claude/skills/clean-review
  skills/remix                       -> ~/.claude/skills/remix
  review-harness/agents/*.md         -> ~/.claude/agents/
  habits/templates/*.md              -> ~/.claude/templates/

  --link               symlink instead of copy, so `git pull` updates the install
  --dry-run            print what would happen, change nothing
  --with-ccstatusline  also copy ccstatusline/settings.json to ~/.config/ccstatusline/

Existing files that differ are moved to ~/.claude/backups/cheatsheet-<timestamp>/<original path>,
so a stale copy is never left where Claude Code would load it as a second skill or agent.
settings.json and CLAUDE.md are never touched; merge those by hand (see MIGRATION.md).
EOF
}

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
MODE="copy"
DRY_RUN=0
WITH_CCSTATUSLINE=0
STAMP="$(date +%Y%m%d%H%M%S)"
BACKUP_DIR="$CLAUDE_DIR/backups/cheatsheet-$STAMP"

for arg in "$@"; do
  case "$arg" in
    --link) MODE="link" ;;
    --dry-run) DRY_RUN=1 ;;
    --with-ccstatusline) WITH_CCSTATUSLINE=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; usage >&2; exit 2 ;;
  esac
done

run() {
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "[dry-run] $*"
  else
    "$@"
  fi
}

say() {
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "[dry-run] would: $*"
  else
    echo "$*"
  fi
}

same_target() {
  local src="$1" dest="$2"
  if [ "$MODE" = link ] && [ -L "$dest" ] && [ "$(readlink "$dest")" = "$src" ]; then
    return 0
  fi
  if [ "$MODE" = copy ] && [ -e "$dest" ] && ! [ -L "$dest" ] && diff -rq "$src" "$dest" >/dev/null 2>&1; then
    return 0
  fi
  return 1
}

place() {
  local src="$1" dest="$2"
  run mkdir -p "$(dirname "$dest")"
  if same_target "$src" "$dest"; then
    say "unchanged  $dest"
    return
  fi
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    run mkdir -p "$(dirname "$BACKUP_DIR$dest")"
    run mv "$dest" "$BACKUP_DIR$dest"
    say "back up    $dest -> $BACKUP_DIR$dest"
  fi
  if [ "$MODE" = link ]; then
    run ln -s "$src" "$dest"
  else
    run cp -R "$src" "$dest"
  fi
  say "install    $dest ($MODE)"
}

place "$REPO_DIR/output-styles/owen-brief.md" "$CLAUDE_DIR/output-styles/owen-brief.md"
place "$REPO_DIR/review-harness/skills/clean-review" "$CLAUDE_DIR/skills/clean-review"
place "$REPO_DIR/skills/remix" "$CLAUDE_DIR/skills/remix"
for agent in "$REPO_DIR"/review-harness/agents/*.md; do
  place "$agent" "$CLAUDE_DIR/agents/$(basename "$agent")"
done
for template in "$REPO_DIR"/habits/templates/*.md; do
  place "$template" "$CLAUDE_DIR/templates/$(basename "$template")"
done

if [ "$WITH_CCSTATUSLINE" -eq 1 ]; then
  place "$REPO_DIR/ccstatusline/settings.json" "$HOME/.config/ccstatusline/settings.json"
fi

cat <<EOF

Done. Still manual (see MIGRATION.md, Phase 5):
  1. Merge the settings.json keys from my-config.md into $CLAUDE_DIR/settings.json
     ("outputStyle": "owen-brief", "statusLine": ccstatusline, "attribution", ...).
  2. Copy CLAUDE.md to $CLAUDE_DIR/CLAUDE.md if you have not customised it.
  3. Restart Claude Code, then check: /clean-review shows up, replies follow owen-brief.
EOF
