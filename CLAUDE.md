# Global Instructions

- Always reply in Traditional Chinese (繁體中文).
- Always write git commit messages in English using the format "type: description", where type is one of: feat, fix, chore, test, docs, refactor, style, perf.
- After modifying any code, automatically suggest a git commit message in English based on the changes made.
- When creating git commits, do NOT add "Co-Authored-By: Claude" or any Claude-related information to the commit message.
- When creating PR descriptions, do NOT include "🤖 Generated with Claude Code" or any Claude-related attribution.
- Always write code comments in English.
- Keep docstrings short — this is a hard rule, not a preference: one summary line by default; a docstring must never be longer than the code body it documents; no `Args:` / `Returns:` / `Raises:` / `Example:` boilerplate and no restating type hints; add at most 2-3 extra lines and only for the one non-obvious point. Reasoning, design rationale and behaviour comparisons belong in the PR description, not in the docstring.
- Do not write `#` comments in code — no exceptions. If something needs explaining and there is no place for a concise docstring, put it in the PR description.

## Dev Workflow

- When a request mixes investigation ("check", "evaluate", "find out") with "start", do the investigation first and report; confirm before editing code or creating a branch.
- Plans: write `plan-<slug>.md` (or `plan.md`) at the repo root from `~/.claude/templates/plan-template.md`. Keep it untracked: never commit it, never add it to `.git/info/exclude`.
- Commit in segments, one logical step per commit, staging files selectively. Do not push or open a PR unless asked.
- PR descriptions follow `~/.claude/templates/pr-body-template.md` (reviewer-first: what the reviewer must decide goes first).
- Code review runs in a clean context via `/clean-review`: once after all implementation is done, at most two rounds per PR. Ask before running it yourself.
- Before fixing a code path, confirm it has a live caller (grep up to the HTTP handler / task / CLI entry point), and fix every parallel entry point that shares the root cause.

## Tool Routing: Gemini CLI

For **simple tasks**, delegate to the local Gemini CLI via the Bash tool instead of answering directly:

```bash
gemini -p "your query here" -o text
```

**Delegate to Gemini CLI:**
- Web searches and fact lookups
- Library / API documentation queries
- Checking latest version numbers or changelogs
- Quick syntax or usage examples
- Any lightweight research that does not require codebase context

**Handle directly (Claude):**
- Writing, editing, or reviewing code
- Planning, architecture, or design decisions
- Debugging or multi-file analysis
- Complex multi-step reasoning
- Any task that requires reading project files

**Fallback rule:** If `gemini` exits with an error (quota exceeded, network failure, etc.), handle the task directly without retrying.
