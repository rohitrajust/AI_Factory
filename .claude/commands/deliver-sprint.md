---
description: Batch locked execute spine; STOP after expand Pending Approval
argument-hint: "$ARGUMENTS"
model: opus
---
Arguments: $ARGUMENTS

# /deliver-sprint

## Objective

Batch Option B: after plan **Approved**, run the locked execute spine. Orchestrator does not write product code. **STOP** after `/expand-test-coverage` Pending Approval; do not auto-run `/run-tests` until a human sets test-package **Approved**.

## Execution order (locked)

1. `/implement-api`
2. `/implement-ui`
3. `/expand-test-coverage` — **STOP** here until `docs/quality/test-package-review.md` Approval = **Approved**
4. `/run-tests` (after human Approved)
5. `/run-eval`
6. `/review-changes`
7. `/application-summary`

Skip a child only when the plan marks that row N/A with reason (e.g. API-only item skips UI).

## Runtime Inputs

### Required

- Approved sprint plan or unified governed plan

## Plan-as-input mode

Apply `.claude/templates/plan-as-input-protocol.md`. Resolve module roots and contracts from the plan.

## Use Agents

orchestrator-agent (coordinates child commands)

## Enforce Rules

- `.claude/rules/09-agent-orchestration.md`
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/11-intake-planning-governance.md`

## Use Templates

`plan-act-validate-refine-loop.md`, `audit-trail-template.md`, `parallel-agent-file-ownership.md`

## Use Skills

`.claude/skills/plan-as-input/SKILL.md`

## Command-Specific Hardening

- Refuse unless the sprint/governed plan status is **Approved**. **Proposed — Pending Approval** is not enough. Do not run implement-* batch until Approved.
- Parallel slices must not edit shared files (MENU-AGENT-CONTRACT / `parallel-agent-file-ownership.md`).
- After expand: **STOP** for human test-package approval. Do not invoke `/run-tests` while Approval is missing or Pending Approval.
- Resume `/run-tests` → `/run-eval` → `/review-changes` → `/application-summary` only after Approved (or a dated waiver in `docs/harness/decisions.md`).
- Walk eval fix-queue via `/close-eval-gaps` (inner of `/run-eval`) when auto_fix items are open.

## Execution Policy

Plan → Act → Validate → Refine (max 3 ceiling). Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol

After resolve-before-ask, if the Approved plan path is missing, register Open DQ and **refuse** (human gate: plan Approved). Do not invent execute rows. STOP for plan Approved and test-package Approved. Still refuse `/run-tests` until the package is Approved.

## Definition of Done

- [ ] Each in-scope child command DoD met (or batch paused at expand Pending Approval, documented in audit)
- [ ] Human gates not skipped (plan Approved; test-package Approved before run-tests)
- [ ] `artifacts/audit/<date>-deliver-sprint-<task>.md` written (orchestrator)
- [ ] Harness updated via harness-updater (`docs/harness/progress.md` shows Delivered, Blocked with owners, or Waiting — test-package)

## Next command

When paused at expand:

```
✅ /deliver-sprint paused.
**Next command:** human sets docs/quality/test-package-review.md Approval = Approved, then /run-tests (or resume /deliver-sprint)
```

When the full spine finished:

```
✅ /deliver-sprint complete.
**Next command:** /pr-assist
```
