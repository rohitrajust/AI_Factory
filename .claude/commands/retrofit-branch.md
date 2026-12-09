---
description: Retrofit product-code changes from one branch onto another (two attached checkouts) — questions → plan Approved → conflict-free apply
argument-hint: "$ARGUMENTS"
model: opus
---
Arguments: $ARGUMENTS

# /retrofit-branch

## Objective
Retrofit product-code changes from a **source** checkout onto a **target** checkout of the same repository, where each checkout is on a different branch, **without ad-hoc inline prompting** and without leaving a conflict behind.

Three gates, in order. None can be skipped or self-approved.

1. **Gate 1 — Clarify.** Analyze both checkouts read-only. Ask the human only what the checkouts cannot answer. **STOP** for answers.
2. **Gate 2 — Plan.** Write a retrofit plan that pre-resolves every overlap. **STOP** for approval.
3. **Gate 3 — Implement.** Apply exactly the approved plan onto the target. Stop on anything the plan did not foresee.

Satellite command — **not** in the locked execute spine and not phase-changing.

## When to use
- A feature, fix, or release branch must be carried onto another long-lived branch of the same repo (client branch, release line, diverged mainline).
- Both branches changed since they diverged and a plain merge would conflict or silently break behavior.

Not for: sprint-cited diffs (`/apply-requirements`), ad-hoc bugs (`/fix-issue`), factory tooling (`.claude/**`), or two unrelated repositories.

## Example

```
/retrofit-branch
@source_checkout: ./orders-service-release-2.4
@target_checkout: ./orders-service-client-acme
Scope: everything on the source since the branches diverged
```

Both branches in one clone? Pass the same path for both, set `source_ref` and `target_ref`, and have the target already checked out on `target_ref`.

## Preconditions (Hard Stop)
- [ ] `@source_checkout` and `@target_checkout` supplied and readable (else **refuse** — Required input absent)
- [ ] Both are checkouts of the same repository with shared history. No shared history → **refuse**: two branches of one repo always share history, and the command does not guess a base or port by path
- [ ] The target is already checked out on `target_ref` (default: its current HEAD). The command never switches branches — a mismatch → **refuse**
- [ ] Target working tree clean: `git status --porcelain` is empty apart from this run's own `artifacts/retrofit/**` and `artifacts/audit/**` files

---

## Phase 1 — Analyze (read-only), then Gate 1

**Invariant until the plan is Approved:** no change to the target's working tree, index, branches, or git config. The source checkout is never written to in any phase.

change-agent (mode `retrofit`) follows `.claude/skills/branch-retrofit/SKILL.md`. It runs the skill's `retrofit.py analyze` (fails closed on every precondition above and proves the target was not changed) and, for a `cherry-pick` plan, `retrofit.py rehearse` (the exact conflict set per commit, in a throwaway clone). It records:

1. Identity — path, branch, and HEAD SHA of each checkout; merge-base; commits ahead on each side.
2. Product paths — from the target checkout's `.claude/config.yaml` (`modules.api`, `modules.ui`, `modules.openapi`). Absent → Gate 1 question.
3. Change inventory — changed paths per side, split into **in scope** (product paths) and **out of scope** (everything else, including `.claude/**`, `docs/harness/**`, CI workflows). Merge commits in the range, and commits already on the target as an equivalent patch, are listed — never silently re-applied.
4. Textual overlaps — dry-run only; nothing applied.
5. Semantic overlaps — changes that merge cleanly but still collide:

| Overlap class | Check |
|---------------|-------|
| Schema migrations | Same version on both sides; source migration ordered before a target migration already applied |
| API contract | Same operation or schema changed on both sides; breaking change |
| Build manifests | `pom.xml` / `package.json` changed on both sides; lockfiles (regenerate — never hand-merge) |
| Gate files | `pom.xml`, `**/jacoco.xml`, CI workflows; coverage floors can never be lowered |
| Tests | Target tests asserting behavior the source changes |
| Renames / deletes | File changed on one side and moved or deleted on the other |

Then fill the questionnaire (`retrofit-questionnaire-template.md`). Resolve-before-ask: a question whose answer is already in git, `config.yaml`, or the invocation is pre-filled with its source and **not asked**. Question groups:

| Group | Asked when unresolved |
|-------|-----------------------|
| Direction and identity | Which checkout is source, which is target; refs confirmed |
| Scope | All source changes since divergence, a commit range, or named features |
| Target customizations | Target-only behavior that must survive |
| Precedence | Default winner when both sides changed the same behavior |
| Migrations | Whether source or target migrations are already applied in a shared environment |
| Contract | Whether a breaking API or schema change is acceptable |
| Dependencies | Which side's versions win |
| History shape | Merge commits in the source range: skip (default — their content arrives through the commits they merged) or carry their own changes (`--mainline 1`) |
| Validation | **Blocking.** The commands that build and test the target. If none exist: accept an explicit "Unverified" row in the plan, or name a command |
| Commit shape | One merge commit, preserved source commits, or left staged for the human |
| Out-of-scope changes | Acknowledge the source changes that will not be carried |

### Human gate 1 — answers

Present the open questions. **STOP.**

| Human response | Action |
|----------------|--------|
| Answers all blocking questions | Log answers; continue to Phase 2 |
| Answers some | Log; ask the remainder; **STOP** again |
| Defers a question | Register Open DQ with owner. Blocking DQ open → do not write the plan |
| cancel | Write audit only |

---

## Phase 2 — Plan, then Gate 2

Write `artifacts/retrofit/<date>-<slug>-plan.md` from `retrofit-plan-template.md`, status **Proposed — Pending Approval**. When presenting it, record its hash (`retrofit.py plan-hash`) as `**Plan hash (sha256):**` in the Approval section — any edit after that point, including between presentation and approval, is detected. A revision means a new hash and a new presentation. Required sections:

1. Metadata — both checkouts (path, ref, SHA), merge-base, **rollback point** (target HEAD SHA).
2. Scope — in-scope changes to carry; commits already on the target (skipped); merge commits and the decision on each; out-of-scope source changes (listed, not applied).
3. Technique — one of:

| Technique | Use when |
|-----------|----------|
| `merge` | The whole source branch is carried **and** the source has no out-of-scope changes |
| `cherry-pick` | Only some commits are carried, **or** out-of-scope source changes exist |

   A merge that drops paths records them as merged and hides them from every later merge. Do not use `merge` when anything is left out. `cherry-pick` does not record the source as merged either: a later merge of the source meets the same overlaps again, so the plan says so.
4. **Overlap register** — one row per textual or semantic overlap: ID, path, class, source change, target change, resolution (`keep target` / `take source` / `combine`, with the resulting behavior described), provenance, human decision.
5. Gate-file changes — each listed separately for explicit approval.
6. Migration, contract, and dependency handling.
7. Validation plan — build, unit, regression; E2E when a user journey changes. A build or test result is required. With no build or test available, the plan carries an explicit "Unverified: no build or test available" row, and the approver must accept it.
8. Rollback steps.
9. Open DQ, `ASSUMPTION-<id>`, approval table.

### Human gate 2 — plan approval

Present the plan. Wait for explicit approval.

| Human response | Action |
|----------------|--------|
| approved / proceed / yes | Re-run `retrofit.py plan-hash`: it must equal the recorded hash, otherwise the plan changed since it was presented → present it again. Then record approver and date in the plan; status **Approved**; continue to Phase 3 |
| revise / change | Update plan; **STOP** again |
| cancel / no | Status **Rejected**; write audit only |

**Do not touch the target until Approved.**

---

## Phase 3 — Implement (after approval only)

1. `retrofit.py check-gate`: status **Approved**, no pending overlap row, the plan hash recorded at presentation matches the plan text, target HEAD equals the rollback point, tree clean. Otherwise the plan is stale or was changed after approval → return to Phase 1 / Gate 2.
2. For each carried commit, oldest first, `retrofit.py step`. It applies without committing, resolves the approved textual rows, and puts out-of-scope paths back. You commit afterwards.
3. **The conflict set must equal the overlap register.** `step` undoes itself and exits 20 on a conflict with no approved row; `verify` fails if a planned conflict never occurred → return to Gate 2. Never improvise a resolution.
4. Apply the approved non-textual resolutions (a migration version collision: carry the file under the next free version). Regenerate lockfiles. Add forward-only migrations instead of editing applied ones.
5. Gate-file changes approved in the plan are applied by **backend-agent** as a delegated step (`pom.xml` is denied to change-agent in `scope.yaml`).
6. `retrofit.py verify`: no conflict markers or unmerged paths; out-of-scope paths identical to the rollback point; migration versions unique; conflicts met equal the register. Also confirm no quality gate was lowered.
7. Run the plan's build and tests through **api-test-runner** and/or **ui-test-runner**. Failures → Refine, with fixes limited to the plan's scope. Never report the retrofit conflict-free without a build or test result, or the approver's accepted "Unverified" row.
8. Commit locally in the shape chosen at Gate 1. **Never push. Never force. Never rewrite target history.**
9. Fill the plan's execution log; status **Applied**. Write the audit.

## Runtime Inputs

### Required
- `@source_checkout` — path to the checkout that has the changes
- `@target_checkout` — path to the checkout that receives them

### Optional
- `source_ref` (default: the source checkout's HEAD); `target_ref` (default: the target's current HEAD; the target must already be on it)
- Scope: commit range or feature list
- Validation commands (default: `evals.test_commands` in the target's `config.yaml`)
- `artifact_root` (default: the target checkout)

## Use Agents
orchestrator-agent → change-agent (mode `retrofit`); backend-agent for approved gate-file changes only

## Delegate to Subagents
open-questions-cataloger → test-case-generator and br-coverage-validator (`pre-script`, only when a `combine` resolution needs a new or changed test) → api-test-runner, ui-test-runner → audit-trail-writer

## Enforce Rules
- `.claude/rules/29-branch-retrofit-governance.md`
- `.claude/rules/00-global-governance.md`
- `.claude/rules/02-security-and-compliance.md`
- `.claude/rules/07-testing-and-quality.md`
- `.claude/rules/09-agent-orchestration.md`
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/17-test-results-logging.md`
- `.claude/rules/22-behavior-provenance-and-anti-invention.md`
- `.claude/rules/03-backend-springboot.md` (backend)
- `.claude/rules/04-frontend-nextjs.md` (frontend)
- `.claude/rules/05-api-contracts.md` (if API touched)
- `.claude/rules/14-data-migration-integrity.md` (if migrations touched)

## Use Templates
`retrofit-questionnaire-template.md` (**required**), `retrofit-plan-template.md` (**required**), `plan-act-validate-refine-loop.md`, `audit-trail-template.md`, `test-results-template.md`, `code-generation-dos-donts.md`

When this command is attached to a chat without the factory tree, the tables in Phase 1 and the section list in Phase 2 are the required structure.

## Use Skills
`.claude/skills/branch-retrofit/SKILL.md`

## Required Output
- `artifacts/retrofit/<YYYY-MM-DD>-<slug>-questionnaire-log.md`
- `artifacts/retrofit/<YYYY-MM-DD>-<slug>-plan.md` (**Proposed — Pending Approval** → **Approved** → **Applied**, or **Rejected**)
- Retrofitted product code on the target checkout's current branch, committed locally
- `artifacts/test-results-<YYYY-MM-DD>.md`
- `artifacts/audit/<YYYY-MM-DD>-retrofit-branch-<slug>.md`

`<slug>` is `<source-branch>-onto-<target-branch>`, lower-case, non-alphanumerics as `-`.

## Command-Specific Hardening
- **Q&A allowed:** unlike execute-spine commands, a structured question round is **required** when the checkouts leave a blocking question open.
- Product code only. Never carry `.claude/**`, `docs/harness/**`, or other out-of-scope paths; list them in the plan instead.
- A `combine` resolution may only compose behavior that exists on one of the two branches. If intent conflicts and both branches are silent on which wins → `BLOCKED_CONFLICT`; the human decides (rule 22).
- Every overlap resolution carries provenance: `source_path`, `source_locator` (commit SHA and lines), `confidence`.
- Do not lower coverage floors or disable JaCoCo, whichever branch had the lower setting.
- Never write to the source checkout. Never push, force-push, rebase, or reset the target onto a remote ref.
- Use literal paths in git commands, not shell variables. `.claude/hooks/retrofit-guard.mjs` blocks git commands that change the target while the plan is Proposed, and `git push` while it is Proposed or Approved; `retrofit.py` enforces the same gate for the git it runs itself.
- Rollback is `git reset --hard <rollback SHA>` only when every commit above it was made by this run; see the skill.
- Run artifacts are never staged with the retrofit's product-code changes.
- Must NOT append to `docs/harness/decisions.md` or call harness-updater, except to record a human waiver.
- Do not add a `retrofit-agent` or `merge-agent` peer.

## Execution Policy
Plan → Act → Validate → Refine (max 3 ceiling). Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
Missing `@source_checkout` or `@target_checkout` → refuse (Required input). After read-only analysis and resolve-before-ask, **STOP** and ask every blocking question (Gate 1). After the plan is written, **STOP** and wait for approval (Gate 2). Non-blocking gaps → Open DQ with owner. Do not invent a base ref, a precedence, or a resolution.

## Artifact Persistence
Canonical paths above under `artifact_root`. Metadata: timestamp, iteration, validation summary, both HEAD SHAs. No secrets or PII in the questionnaire log, plan, or audit.

## Definition of Done
- [ ] Both checkouts identified; merge-base and rollback point recorded
- [ ] Questionnaire log written; every blocking question answered by the human
- [ ] Plan complete per template; every overlap has an approved resolution with provenance
- [ ] Human approved the plan before the target was touched; the hash recorded at presentation still matched and `check-gate` passed
- [ ] `retrofit.py verify` passed: conflict set equalled the overlap register; no conflict markers; migration versions unique
- [ ] Out-of-scope paths unchanged on the target
- [ ] No gate file lowered; approved gate-file changes applied by backend-agent
- [ ] Build and module regression pass (API and/or UI); E2E when a user journey changed — or the approver accepted the plan's "Unverified" row
- [ ] `artifacts/test-results-<date>.md` written with command, environment, counts
- [ ] Committed locally in the agreed shape; nothing pushed
- [ ] Plan execution log filled; status **Applied**
- [ ] `artifacts/audit/<date>-retrofit-branch-<slug>.md` written

## Next command

> ✅ `/retrofit-branch` complete.  
> **Next command:** `/review-changes`, then `/pr-assist` when ready to open a PR.

| Condition | Next command |
|-----------|--------------|
| Retrofit applied | `/review-changes` |
| Review clean; ready to open PR | `/pr-assist` |
| Retrofit exposed a defect that exists on the target alone | `/fix-issue` |
| Stopped at Gate 1 or Gate 2 | `/retrofit-branch` again with the answers or the approval |
