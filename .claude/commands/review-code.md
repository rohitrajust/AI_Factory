---
description: On-demand severity-ranked review (same agent as /review-changes without full-sweep unless asked)
argument-hint: "$ARGUMENTS"
model: opus
---
Arguments: $ARGUMENTS

# /review-code

## Objective
On-demand severity-ranked review (same agent as /review-changes without full-sweep unless asked).

## Runtime Inputs

### Required
- diff/scope

### Optional
- full_sweep=false

## Plan-as-input mode
When `governed_plan` or `sprint_governed_plan` is supplied, apply `.claude/templates/plan-as-input-protocol.md` before Clarification Protocol.

## Use Agents
orchestrator-agent → code-review-agent

## Delegate to Subagents
security-reviewer

## Enforce Rules
- `.claude/rules/02-security-and-compliance.md`
- `.claude/rules/07-testing-and-quality.md`
- `.claude/rules/10-audit-trail.md`

## Use Templates
code-review-template.md

## Required Output
- docs/quality/<id>/code-review.md

## Command-Specific Hardening
Stay in scope.yaml. No secrets in artifacts. Ask back if required inputs missing.

## Execution Policy
Loop: Plan → Act → Validate → Refine. Max 3 is a ceiling. Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner. Do not invent. Do not STOP for a clarification round except human gates (BRD Accepted, plan Approved, `/fix-issue` proceed). Still refuse when a Required input is absent.

## Artifact Persistence
Canonical paths above plus `artifacts/audit/<date>-<command>-<task>.md`. Metadata: timestamp, iteration, validation summary.

## Definition of Done
- [ ] Blocking items actionable
- [ ] read-only
- [ ] `artifacts/audit/<YYYY-MM-DD>-review-code-<task>.md` written

## Next command

> ✅ command complete.
> **Next command:** /cleanup-code or /apply-requirements
