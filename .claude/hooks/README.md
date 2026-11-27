# `.claude/hooks/` — Claude Code guardrails

Exit `0` allow; exit `2` BLOCK (stderr returned to Claude). Wired in [`../settings.json`](../settings.json).

| File | Event | What |
|------|-------|------|
| `scaffold-from-command.mjs` | UserPromptSubmit | Sprint folders + manifest for implement-* / generate-* / plan-* / validate-* |
| `secret-guard.mjs` | PreToolUse Bash | Block rm -rf, force-push, curl\|sh, .env dumps |
| `verify-artifacts.mjs` | PreToolUse Bash | On git commit/push, run shared policy engine |
| `provenance-guard.mjs` | PostToolUse Write\|Edit | Block Ready docs with open ASSUMPTION / NEEDS_INPUT / `<INVENTED>` |

Same policy engine as git/CI: `lib/artifact-policy.mjs` + `tools/check-artifacts.mjs`.
