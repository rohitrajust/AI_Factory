---
description: Sprint evidence vs controls using unified plan
argument-hint: "$ARGUMENTS"
model: opus
---
Arguments: $ARGUMENTS

# /compliance-check

## Objective
Sprint evidence vs controls using unified plan.

## Runtime Inputs

### Required
- @sprint_governed_plan or sprint id

### Optional


## Plan-as-input mode
When `governed_plan` or `sprint_governed_plan` is supplied, apply `.claude/templates/plan-as-input-protocol.md` before Clarification Protocol.

## Use Agents
orchestrator-agent → security-agent (mode compliance)

## Delegate to Subagents
pii-control-checker

## Enforce Rules
- `.claude/rules/02-security-and-compliance.md`
- `.claude/rules/08-documentation-traceability.md`
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/15-release-readiness.md`
- `.claude/rules/18-compliance-and-audit.md`

## Use Templates
compliance-evidence-template.md

## Use Skills
`.claude/skills/plan-as-input/SKILL.md`

## Required Output
- docs/compliance/

## Command-Specific Hardening
Stay in scope.yaml. No secrets in artifacts. Ask back if required inputs missing.

## Execution Policy
Loop: Plan → Act → Validate → Refine. Max 3 is a ceiling. Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner. Do not invent. Do not STOP for a clarification round except human gates (BRD Accepted, plan Approved, `/fix-issue` proceed). Still refuse when a Required input is absent.

## Artifact Persistence
Canonical paths above plus `artifacts/audit/<date>-<command>-<task>.md`. Metadata: timestamp, iteration, validation summary.

## Definition of Done
- [ ] Each in-scope control mapped to cited production evidence (rule 18)
- [ ] Critical privacy/audit gaps escalated
- [ ] `artifacts/audit/<YYYY-MM-DD>-compliance-check-<task>.md` written

## Next command

> ✅ command complete.
> **Next command:** /sprint-handoff
