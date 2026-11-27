---
description: Unified documentation pack after implementation
argument-hint: "$ARGUMENTS"
model: sonnet
---
Arguments: $ARGUMENTS

# /generate-docs

## Objective
Unified documentation pack after implementation.

## Runtime Inputs

### Required
- slice id

### Optional
- doc_scope

## Plan-as-input mode
When `governed_plan` or `sprint_governed_plan` is supplied, apply `.claude/templates/plan-as-input-protocol.md` before Clarification Protocol.

## Use Agents
orchestrator-agent → documentation-agent

## Delegate to Subagents
doc-structure-planner

## Enforce Rules
- `.claude/rules/08-documentation-traceability.md`
- `.claude/rules/10-audit-trail.md`

## Use Templates
audit-trail-template.md

## Required Output
- docs/documentation/<id>-documentation-pack.md

## Command-Specific Hardening
Stay in scope.yaml. No secrets in artifacts. Ask back if required inputs missing.

## Execution Policy
Loop: Plan → Act → Validate → Refine. Max 3 is a ceiling. Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner. Do not invent. Do not STOP for a clarification round except human gates (BRD Accepted, plan Approved, `/fix-issue` proceed). Still refuse when a Required input is absent.

## Artifact Persistence
Canonical paths above plus `artifacts/audit/<date>-<command>-<task>.md`. Metadata: timestamp, iteration, validation summary.

## Definition of Done
- [ ] Traceability current
- [ ] `artifacts/audit/<YYYY-MM-DD>-generate-docs-<task>.md` written

## Next command

> ✅ command complete.
> **Next command:** /pr-assist
