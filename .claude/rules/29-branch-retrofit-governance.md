---
description: Branch retrofit governance for /retrofit-branch — questions, approved plan, conflict-free apply
---
# Branch Retrofit Governance

Applies to `/retrofit-branch` and **change-agent** (mode `retrofit`): carrying product-code changes from a source checkout onto a target checkout of the same repository.

## Do

- **Analyze read-only first:** identity, merge-base, change inventory, textual and semantic overlaps — before asking and before planning.
- **Resolve before ask:** take answers from git history, `config.yaml`, and the invocation; ask the human only what remains.
- **Pre-resolve every overlap:** each one gets a row in the plan's overlap register with a resolution (`keep target` / `take source` / `combine`) and provenance (`source_path`, `source_locator`, `confidence`).
- **Record a rollback point:** the target HEAD SHA, in the plan, before anything is applied.
- **Apply exactly the plan:** the conflicts met during apply must equal the overlap register.
- **Stay in scope:** product paths from `config.yaml` (`modules.api`, `modules.ui`, `modules.openapi`). List everything else as out of scope.
- **Keep the stricter gate:** when the branches differ on a coverage floor or a quality check, the stricter one stands.
- **Test:** build and full module regression after apply; E2E when a user-facing journey changed.
- **Document:** questionnaire log, plan with execution log, test results, audit per `10-audit-trail.md`.

## Don't

- Change the target's working tree, index, branches, or git config before the plan is **Approved**.
- Write to the source checkout, in any phase.
- Resolve a conflict that has no approved row — abort, restore the rollback point, return to the plan gate.
- Compose behavior that exists on neither branch. Unclear intent is `BLOCKED_CONFLICT`, not a judgement call.
- Use `merge` when any source change is left out — a merge that drops paths hides them from every later merge.
- Push, force-push, rebase, amend, or otherwise rewrite the target's history; reset the target onto a remote ref.
- Hand-merge lockfiles, or edit **applied** migrations — regenerate, or add a new versioned file.
- Carry `.claude/**`, `docs/harness/**`, CI workflows, or secrets and environment files across.
- Stage run artifacts together with the retrofit's product-code changes.

## Human gates (hard stop)

1. **Blocking question open** → ask structured questions; do not write the plan.
2. **Plan written** → wait for explicit human approval before touching the target.
3. **Gate-file change** (`pom.xml`, `**/jacoco.xml`, CI workflow) → approved per file in the plan; applied by backend-agent.
4. **Breaking API or schema** → confirmed in the plan before implement.
5. **Unplanned conflict or stale plan** (target moved since approval) → stop; re-plan; approve again.

## Retrofit record (required)

Every `/retrofit-branch` run must produce or update:

- `artifacts/retrofit/<YYYY-MM-DD>-<slug>-questionnaire-log.md`
- `artifacts/retrofit/<YYYY-MM-DD>-<slug>-plan.md`
- `artifacts/audit/<YYYY-MM-DD>-retrofit-branch-<slug>.md`

Plan status values: **Proposed — Pending Approval** / **Approved** / **Applied** / **Rejected**. Agents cannot set **Approved**.
