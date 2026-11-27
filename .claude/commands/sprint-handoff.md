---
description: Sprint narrative from plans and dailies
argument-hint: "$ARGUMENTS"
model: sonnet
---
Arguments: $ARGUMENTS

# /sprint-handoff

## Objective
Sprint narrative from plans and dailies.

## Runtime Inputs

### Required
- @sprint_governed_plan or sprint id

### Optional


## Plan-as-input mode
When `governed_plan` or `sprint_governed_plan` is supplied, apply `.claude/templates/plan-as-input-protocol.md` before Clarification Protocol.

## Use Agents
orchestrator-agent → handoff-agent (mode sprint)

## Delegate to Subagents
none

## Enforce Rules
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/08-documentation-traceability.md`
- `.claude/rules/11-intake-planning-governance.md`

## Use Templates
sprint-handoff-template.md

## Required Output
- docs/handoffs/sprint-<N>-handoff.md

## Command-Specific Hardening
Stay in scope.yaml. No secrets. Git mining is not source of truth. Ask back if required inputs missing.

## Execution Policy
Loop: Plan → Act → Observe → Reflect. Max 3 is a ceiling. Iteration 1 Observe pass → stop. Reflect only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner. Do not invent. Do not STOP for a clarification round except human gates (BRD Accepted, plan Approved, `/fix-issue` proceed). Still refuse when a Required input is absent.

## Artifact Persistence
Canonical paths above plus `artifacts/audit/<date>-<command>-<task>.md`. Metadata: timestamp, iteration, validation summary.

## Definition of Done
- [ ] Planned vs delivered
- [ ] `artifacts/audit/<YYYY-MM-DD>-sprint-handoff-<task>.md` written

## Next command

> ✅ command complete.
> **Next command:** await next sprint
