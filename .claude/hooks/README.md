# `.claude/hooks/` — Claude Code guardrails

Exit `0` allow; exit `2` BLOCK (stderr returned to Claude). Wired in [`../settings.json`](../settings.json).

| File | Event | What |
|------|-------|------|
| `scaffold-from-command.mjs` | UserPromptSubmit | Sprint folders + manifest for implement-* / generate-* / plan-* / validate-* |
| `secret-guard.mjs` | PreToolUse Bash | Block rm -rf, force-push, curl\|sh, .env dumps |
| `retrofit-guard.mjs` | PreToolUse Bash | `/retrofit-branch` (rule 29): newest `artifacts/retrofit/*-plan.md` Proposed → block git commands that change the repo; Proposed or Approved → block `git push`. Resolves `cd` and `git -C`. Does not see git run inside scripts — `retrofit.py` enforces the same gate itself |
| `verify-artifacts.mjs` | PreToolUse Bash | On git commit/push, run shared policy engine |
| `provenance-guard.mjs` | PostToolUse Write\|Edit | Block Ready docs with open ASSUMPTION / NEEDS_INPUT / `<INVENTED>` |

Same policy engine as git/CI: `lib/artifact-policy.mjs` + `tools/check-artifacts.mjs`.
