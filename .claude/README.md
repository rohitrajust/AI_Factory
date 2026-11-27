# `.claude/` — Claude Code drop-in

Portable AI SDLC factory for Claude Code (19 primaries, locked implement-* spine).

Governance: root [`CLAUDE.md`](../CLAUDE.md). Operator map: [`CLAUDE-FLOW.md`](../CLAUDE-FLOW.md).

## Parts

| Dir | What |
|-----|------|
| `agents/` | 19 primaries + orchestrator (flat `*-agent.md`; YAML `name` / `tools` / `model`) |
| `subagents/` | Specialists (flat `*.md`) — parent spawns via **Agent** tool; do not auto-select |
| `commands/` | Slash playbooks with `$ARGUMENTS` |
| `rules/` | `.md` + `paths:`; always-on via `CLAUDE.md` `@import` |
| `skills/` | Progressive-disclosure procedures (command → agent → skill) |
| `templates/` | Artifact scaffolds |
| `hooks/` | Guardrails-as-code (exit 2 blocks) |
| `plans/` | Governed plan output (scaffolded on demand) |
| `config.yaml.example` | Copy to `config.yaml` and fill placeholders |
| `scope.yaml` | Agent write allowlists |

## Install (Claude Code product repo)

1. Copy `.claude/` (merge `config.yaml.example` → `.claude/config.yaml`).
2. Copy root `CLAUDE.md` and `CLAUDE-FLOW.md`.
3. Copy `java_master_templates/`, `java_test_templates/`, `docs/harness/` starters, `evals/`, `tools/figma/validate.py` as needed.
4. Copy `.mcp.json.example` → `.mcp.json` if using Playwright/Figma MCP.
5. `git config core.hooksPath .githooks`

Do **not** copy Costco absolute paths, NSI modules, AS400 program context, or the 82-agent Claude roster.

## Operating model

```
/generate-user-story    # or /generate-brd
/plan-governed-stories @story_artifact: docs/sprint<N>/userstory/<pack>.md
# human Approves the plan
/deliver-sprint         # or /implement-api @governed_plan: .claude/plans/sprint<N>/<id>-governed-implementation-plan.md
```

After catalog edits, **hand-edit** the matching Claude files (`.claude/agents/`, `.claude/commands/`, `.claude/rules/`, `.claude/skills/`, `.claude/templates/`). Do not run a Python sync or emitter. Keep `settings.json` and `hooks/` as Claude-native.
