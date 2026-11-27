---
description: Phased cutover + rollback
argument-hint: "$ARGUMENTS"
model: sonnet
---
Arguments: $ARGUMENTS

# /prepare-cutover

## Objective
Phased cutover + rollback.

## Runtime Inputs

### Required
- mapping artifacts

### Optional


## Plan-as-input mode
When `governed_plan` or `sprint_governed_plan` is supplied, apply `.claude/templates/plan-as-input-protocol.md` before Clarification Protocol.

## Use Agents
orchestrator-agent → data-agent (mode cutover)

## Delegate to Subagents
migration-planner

## Enforce Rules
- `.claude/rules/02-security-and-compliance.md`
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/14-data-migration-integrity.md`
- `.claude/rules/15-release-readiness.md`

## Use Templates
cutover-plan-template.md

## Use Skills
`.claude/skills/migration/SKILL.md`

## Required Output
- cutover plan

## Command-Specific Hardening
Human gate before production cutover.

## Execution Policy
Loop: Plan → Act → Validate → Refine. Max 3 is a ceiling. Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner. Do not invent. Do not STOP for a clarification round except human gates (BRD Accepted, plan Approved, `/fix-issue` proceed, data-owner cutover sign-off). Still refuse when a Required input is absent.

## Artifact Persistence
Canonical paths above plus `artifacts/audit/<date>-<command>-<task>.md`. Metadata: timestamp, iteration, validation summary.

## Definition of Done
- [ ] Rollback owner named
- [ ] `artifacts/audit/<YYYY-MM-DD>-prepare-cutover-<task>.md` written

## Next command

> ✅ command complete.
> **Next command:** /compliance-check
