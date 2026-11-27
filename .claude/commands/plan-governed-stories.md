---
description: Turn a story pack into a Proposed governed plan
argument-hint: "$ARGUMENTS"
model: opus
---
Arguments: $ARGUMENTS

# /plan-governed-stories

## Objective
Story pack → per-story governed plans with implement-* flow.

Cross-artifact gap analysis is an **internal step** of this command (former `/gap-analysis`). Do not advertise a public gap command.

## Runtime Inputs

### Required
- @story_artifact

### Optional
- sprint_number
- existing UX / OpenAPI / data paths (used by gap-identifier; do not invent if missing)

## Plan-as-input mode
When `governed_plan` or `sprint_governed_plan` is supplied, apply `.claude/templates/plan-as-input-protocol.md` before Clarification Protocol.

## Orchestration
| Phase | Role | Agent / Subagent |
|-------|------|------------------|
| 1 Gaps | Internal | gap-identifier (stories vs UX vs API vs data) |
| 2 Plan | Primary | planner-agent (mode `governed`) + requirement-traceability-mapper |

Critical gaps → story **Gated** with owner. Do not invent DDL/API to close a gap.

## Use Agents
orchestrator-agent → planner-agent (mode governed)

## Delegate to Subagents
gap-identifier, requirement-traceability-mapper

## Enforce Rules
- `.claude/rules/09-agent-orchestration.md`
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/11-intake-planning-governance.md`
- `.claude/rules/13-business-analysis-invest.md`
- `.claude/rules/22-behavior-provenance-and-anti-invention.md`

## Use Templates
governed-implementation-plan-template.md, sprint-unified-governed-plan-template.md, plan-as-input-protocol.md

## Use Skills
`.claude/skills/plan-as-input/SKILL.md`, `.claude/skills/planning/SKILL.md`

## Required Output
- `artifacts/sprints/<id>-gap-report.md`
- per-story plan
- unified plan

## Command-Specific Hardening
Do not emit generate-* execute steps. Status Proposed until user Approves.

## Execution Policy
Loop: Plan → Act → Validate → Refine. Max 3 is a ceiling. Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner. Do not invent. Do not STOP for a clarification round except human gates (BRD Accepted, plan Approved, `/fix-issue` proceed). Still refuse when a Required input is absent. Output remains **Proposed — Pending Approval**.

## Artifact Persistence
Canonical paths above plus `artifacts/audit/<date>-<command>-<task>.md`. Metadata: timestamp, iteration, validation summary.

## Definition of Done
- [ ] Ready or Gated
- [ ] Critical gaps owned (Gated + owner) or none
- [ ] command flow is implement-api → implement-ui → expand-test-coverage → [test-package Approved] → run-tests → run-eval → review-changes → application-summary
- [ ] no invented DDL
- [ ] `artifacts/audit/<date>-plan-governed-stories-<task>.md` written
- [ ] Harness updated (phase-changing)

## Next command

> ✅ command complete.
> **Next command:** /implement-api after the plan is Approved
