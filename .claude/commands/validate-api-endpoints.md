---
description: Live REST/GraphQL matrix + redacted curl evidence
argument-hint: "$ARGUMENTS"
model: sonnet
---
Arguments: $ARGUMENTS

# /validate-api-endpoints

## Objective
Live REST/GraphQL matrix + redacted curl evidence.

## Runtime Inputs

### Required
- service URL
- contracts

### Optional
- governed_plan

## Plan-as-input mode
When `governed_plan` or `sprint_governed_plan` is supplied, apply `.claude/templates/plan-as-input-protocol.md` before Clarification Protocol.

## Use Agents
orchestrator-agent → test-agent (mode live)

## Delegate to Subagents
test-case-generator (if cases missing for the contract ops), br-coverage-validator (`pre-script`), rest-api-endpoint-tester, graphql-api-endpoint-tester

## Enforce Rules
- `.claude/rules/21-api-endpoint-validation.md`
- `.claude/rules/05-api-contracts.md`
- `.claude/rules/07-testing-and-quality.md`
- `.claude/rules/10-audit-trail.md`

## Use Templates
`api-validation-template.md`, `test-cases-template.md`, `test-cases-br-coverage-template.md`, `test-matrix-template.md`

## Required Output
- docs/quality/api-validation/

## Command-Specific Hardening
Stay in scope.yaml. No secrets in artifacts. Live probes run only for case_ids that already have br-coverage-validator **PASS**. If cases are missing, design them first; do not probe to invent coverage.

## Execution Policy
Loop: Plan → Act → Validate → Refine. Max 3 is a ceiling. Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner. Do not invent. Do not STOP for a clarification round except human gates (BRD Accepted, plan Approved, `/fix-issue` proceed). Still refuse when a Required input is absent.

## Artifact Persistence
Canonical paths above plus `artifacts/audit/<date>-<command>-<task>.md`. Metadata: timestamp, iteration, validation summary.

## Definition of Done
- [ ] `docs/test-cases.md` covers the probed operations
- [ ] `docs/test-cases-br-coverage.md` **PASS** from br-coverage-validator before live probes
- [ ] Pos+neg evidenced
- [ ] verdict recorded
- [ ] `artifacts/audit/<YYYY-MM-DD>-validate-api-endpoints-<task>.md` written

## Next command

> ✅ command complete.
> **Next command:** /review-changes or /expand-test-coverage
