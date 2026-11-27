---
description: Cited-only surgical diffs with provenance, then tests
argument-hint: "$ARGUMENTS"
model: sonnet
---
Arguments: $ARGUMENTS

# /apply-requirements

## Objective
Cited-only surgical diffs with provenance, then tests. Same specialists as the execute spine, smaller scope — **not** a third pipeline style.

## Runtime Inputs

### Required
- Cited BR / wiki / story IDs (or `@governed_plan` step)

## Use Agents
orchestrator-agent → change-agent (mode cited) (+ backend-agent or frontend-agent per touch)

## Delegate to Subagents
test-case-generator, br-coverage-validator (`pre-script` then `post-change`), api-test-runner, ui-test-runner, audit-trail-writer

## Enforce Rules
- `.claude/rules/00-global-governance.md`
- `.claude/rules/02-security-and-compliance.md`
- `.claude/rules/03-backend-springboot.md`
- `.claude/rules/07-testing-and-quality.md`
- `.claude/rules/09-agent-orchestration.md`
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/22-behavior-provenance-and-anti-invention.md`
- `.claude/rules/23-test-generation.md`

## Use Templates
`incremental-change-plan-template.md`, `behavior-provenance-template.md`, `test-cases-template.md`, `test-cases-br-coverage-template.md`, `test-matrix-template.md`

## Command-Specific Hardening
No invention. Uncited behavior is out of scope. Cases md + matrix first; quality-agent → br-coverage-validator **PASS** before new scripts or runners. Implementers must not write `docs/test-cases-br-coverage.md`. When Java is touched, persist template vars and run `tools/templates/render_check.py` — controller style stays template-owned. Slice tests for **cited** rules run here (implement-like). Do not add a second human test-package gate on surgical apply. Ad-hoc bugs/gaps that are not cited sprint items use `/fix-issue`.

## Execution Policy
Plan → Act → Validate → Refine (max 3 ceiling). Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register Open DQ when cited BR / wiki / story IDs are missing. Uncited behavior is out of scope. Do not invent. Do not STOP for a clarification round except human gates. Still refuse when Required cited IDs are absent.

## Definition of Done
- [ ] Change plan with provenance
- [ ] Diffs limited to cited rules
- [ ] `docs/test-cases.md` + matrix for cited rules
- [ ] `docs/test-cases-br-coverage.md` **PASS** from br-coverage-validator before scripts/runs
- [ ] Tests for touched rules run
- [ ] `tools/templates/render_check.py` PASS when Java API/tests changed
- [ ] `artifacts/audit/<date>-apply-requirements-<task>.md` written

## Next command

> ✅ `/apply-requirements` complete.
> **Next command:** `/review-changes` if cited rules are covered; `/expand-test-coverage` if remaining FR/BR gaps. Review requires a `/run-eval` ledger — run `/run-eval` first when the slice has no prior ledger.
