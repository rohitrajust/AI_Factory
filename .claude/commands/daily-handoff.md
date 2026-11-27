---
description: Session-first daily handoff
argument-hint: "$ARGUMENTS"
model: sonnet
---
Arguments: $ARGUMENTS

# /daily-handoff

## Objective
Session-first daily handoff.

## Runtime Inputs

### Required


### Optional
- date label

## Plan-as-input mode
When `governed_plan` or `sprint_governed_plan` is supplied, apply `.claude/templates/plan-as-input-protocol.md` before Clarification Protocol.

## Use Agents
orchestrator-agent → handoff-agent (mode daily)

## Delegate to Subagents
none

## Enforce Rules
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/08-documentation-traceability.md`

## Use Templates
daily-handoff-template.md

## Required Output
- docs/handoffs/YYYY-MM-DD-handoff.md

## Command-Specific Hardening
Stay in scope.yaml. No secrets. Git is optional corroboration — do not invent work from git. Ask back if required inputs missing.

## Execution Policy
Loop: Plan → Act → Observe → Reflect. Max 3 is a ceiling. Iteration 1 Observe pass → stop. Reflect only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner. Do not invent. Do not STOP for a clarification round except human gates (BRD Accepted, plan Approved, `/fix-issue` proceed). Still refuse when a Required input is absent.

## Artifact Persistence
Canonical paths above plus `artifacts/audit/<date>-<command>-<task>.md`. Metadata: timestamp, iteration, validation summary.

## Definition of Done
- [ ] What/why/how
- [ ] no invented work
- [ ] `artifacts/audit/<YYYY-MM-DD>-daily-handoff-<task>.md` written

## Next command

> ✅ command complete.
> **Next command:** /sprint-handoff at sprint boundary
