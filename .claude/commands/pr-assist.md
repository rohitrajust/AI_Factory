---
description: PR body from audits and test evidence
argument-hint: "$ARGUMENTS"
model: sonnet
---
Arguments: $ARGUMENTS

# /pr-assist

## Objective
PR body from audits and test evidence. Do not push unless asked.

## Runtime Inputs

### Required
- branch/base

### Optional


## Plan-as-input mode
When `governed_plan` or `sprint_governed_plan` is supplied, apply `.claude/templates/plan-as-input-protocol.md` before Clarification Protocol.

## Use Agents
orchestrator-agent → documentation-agent (mode pr)

## Delegate to Subagents
pr-summary-writer

## Enforce Rules
- `.claude/rules/08-documentation-traceability.md`
- `.claude/rules/10-audit-trail.md`

## Use Templates
pr-template.md

## Required Output
- PR markdown

## Command-Specific Hardening
Stay in scope.yaml. No secrets in artifacts. Ask back if required inputs missing.

## Execution Policy
Loop: Plan → Act → Validate → Refine. Max 3 is a ceiling. Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner. Do not invent. Do not STOP for a clarification round except human gates (BRD Accepted, plan Approved, `/fix-issue` proceed). Still refuse when a Required input is absent.

## Artifact Persistence
Canonical paths above plus `artifacts/audit/<date>-<command>-<task>.md`. Metadata: timestamp, iteration, validation summary.

## Definition of Done
- [ ] Test commands + results included
- [ ] no secrets
- [ ] `artifacts/audit/<YYYY-MM-DD>-pr-assist-<task>.md` written

## Next command

> ✅ command complete.
> **Next command:** await user (gh pr create)
