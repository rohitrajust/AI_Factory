---
description: Production Python from requirements
argument-hint: "$ARGUMENTS"
model: sonnet
---
Arguments: $ARGUMENTS

# /generate-python-module

## Objective
Production Python from requirements.

## Runtime Inputs

### Required
- requirements

### Optional
- governed_plan

## Plan-as-input mode
When `governed_plan` or `sprint_governed_plan` is supplied, apply `.claude/templates/plan-as-input-protocol.md` before Clarification Protocol.

## Use Agents
orchestrator-agent → backend-agent (mode python)

## Delegate to Subagents
test-case-generator, br-coverage-validator (`pre-script`), python-code-generator

## Enforce Rules
- `.claude/rules/27-python-engineering.md`
- `.claude/rules/02-security-and-compliance.md`
- `.claude/rules/07-testing-and-quality.md`
- `.claude/rules/10-audit-trail.md`

## Use Templates
`audit-trail-template.md`, `test-cases-template.md`, `test-cases-br-coverage-template.md`, `test-matrix-template.md`

## Required Output
- python module + tests

## Command-Specific Hardening
Stay in scope.yaml. No secrets in artifacts. Cases md + matrix first; quality-agent → br-coverage-validator **PASS** before Python test scripts. Implementers must not write `docs/test-cases-br-coverage.md`.

## Execution Policy
Loop: Plan → Act → Validate → Refine. Max 3 is a ceiling. Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner. Do not invent. Do not STOP for a clarification round except human gates (BRD Accepted, plan Approved, `/fix-issue` proceed). Still refuse when a Required input is absent.

## Artifact Persistence
Canonical paths above plus `artifacts/audit/<date>-<command>-<task>.md`. Metadata: timestamp, iteration, validation summary.

## Definition of Done
- [ ] `docs/test-cases.md` + matrix for in-scope FR/BR
- [ ] `docs/test-cases-br-coverage.md` **PASS** from br-coverage-validator before test scripts
- [ ] Tests on critical logic
- [ ] `artifacts/audit/<YYYY-MM-DD>-generate-python-module-<task>.md` written

## Next command

> ✅ command complete.
> **Next command:** /expand-test-coverage
