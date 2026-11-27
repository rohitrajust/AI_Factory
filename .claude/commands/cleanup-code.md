---
description: Behavior-preserving refactor
argument-hint: "$ARGUMENTS"
model: sonnet
---
Arguments: $ARGUMENTS

# /cleanup-code

## Objective
Behavior-preserving refactor.

## Runtime Inputs

### Required
- scope

### Optional


## Plan-as-input mode
When `governed_plan` or `sprint_governed_plan` is supplied, apply `.claude/templates/plan-as-input-protocol.md` before Clarification Protocol.

## Use Agents
orchestrator-agent → change-agent (mode cleanup)

## Delegate to Subagents
code-cleanup-analyzer

## Enforce Rules
- `.claude/rules/00-global-governance.md`
- `.claude/rules/07-testing-and-quality.md`
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/22-behavior-provenance-and-anti-invention.md`

## Use Templates
audit-trail-template.md

## Required Output
- small diffs
- regression checklist

## Command-Specific Hardening
Stay in scope.yaml. No secrets in artifacts. Ask back if required inputs missing.

## Execution Policy
Loop: Plan → Act → Validate → Refine. Max 3 is a ceiling. Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner. Do not invent. Do not STOP for a clarification round except human gates (BRD Accepted, plan Approved, `/fix-issue` proceed). Still refuse when a Required input is absent.

## Artifact Persistence
Canonical paths above plus `artifacts/audit/<date>-<command>-<task>.md`. Metadata: timestamp, iteration, validation summary.

## Definition of Done
- [ ] Tests green
- [ ] no silent semantic change
- [ ] `artifacts/audit/<YYYY-MM-DD>-cleanup-code-<task>.md` written

## Next command

> ✅ command complete.
> **Next command:** /review-code
