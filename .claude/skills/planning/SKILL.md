---
name: planner
description: Ingest story packs or an accepted BRD; emit governed/sprint plans whose execute rows are implement-* only.
---

# Planner skill

Use `.claude/skills/plan-as-input/SKILL.md` then `plan-as-input-protocol.md`. Never emit generate-backend as a plan step. Modes: governed (`/plan-governed-stories`), sprint (`/plan-sprint`), bounded-context (`/plan-bounded-context`). Gap analysis is an internal step of those commands, not a public slash.
