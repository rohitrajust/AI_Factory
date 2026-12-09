---
name: branch-retrofit
description: Procedure for /retrofit-branch — read-only divergence analysis of two checkouts of the same repo, dry-run overlap detection, plan-hash approval gate, plan-driven apply onto the target through a tested helper script, verification, and rollback. Use when carrying product-code changes from one branch onto another.
---

# Branch retrofit

Procedure for `/retrofit-branch` (change-agent mode `retrofit`). Governance is in [`29-branch-retrofit-governance.md`](../../rules/29-branch-retrofit-governance.md). This file is the how.

The mechanical steps run through [`scripts/retrofit.py`](scripts/retrofit.py): deterministic, JSON output, defined exit codes (see its docstring), tested by `evals/factory/retrofit/`. Prefer it to re-deriving git commands. It needs Python 3.8+ and git 2.38+, and nothing else.

```
R="python3 .claude/skills/branch-retrofit/scripts/retrofit.py"
```

Rules for every command here: run from the repo that owns the target, use **literal paths** (not shell variables) so the retrofit guard hook can judge them, never write to the source checkout, never push.

## Phases

1. **Analyze** — read-only. `analyze`, then `rehearse` for a `cherry-pick` plan.
2. **Ask** — questionnaire; only rows git and config could not answer.
3. **Plan** — technique + overlap register; **STOP** for approval; record the plan hash.
4. **Apply** — `check-gate`, one `step` per commit, `verify`.

## 1. Analyze (read-only)

```
$R analyze --source <SRC path> --target <TGT path> [--source-ref <ref>] [--target-ref <ref>] [--product-paths a,b,c]
```

It refuses (exit 2) when: a path is not a git repo; the target is dirty (this command's own `artifacts/retrofit`, `artifacts/audit`, `artifacts/test-results*` files are ignored); the target is not already on `--target-ref` (the command never switches branches); there is no shared history (two branches of one repo always share history — anything else is the wrong input); a ref or commit id is shaped like a git option. It snapshots the target before and after and exits 3 if anything changed.

It reports: both SHAs, merge-base, commits ahead, product paths (from `--product-paths` or the target's `.claude/config.yaml` `modules.*`; missing → `needs_question`), then:

| Field | Meaning |
|-------|---------|
| `candidate_commits` | Source commits to carry, oldest first. Merge commits and commits already on the target as an equivalent patch are excluded; each lists its in-scope and out-of-scope paths |
| `already_on_target_skipped` | Equivalent patches found on the target; list them in the plan, do not re-apply |
| `merge_commits_in_range` | Merge commits; each needs a Gate 1 answer: skip (default — their content arrives through the commits they merged) or carry their own changes with `--mainline 1` |
| `textual_conflicts_whole_branch_merge` | Dry-run `git merge-tree`; exact for the `merge` technique |
| `migration_version_collisions`, `manifests_changed_both_sides`, `gate_files_changed`, `rename_or_delete_vs_change`, `paths_changed_both_sides` | Semantic overlaps that a clean merge would hide |

Not detected, so ask or test: source code that calls something the target renamed or removed. Only a build or test catches that — which is why the build/test command is a blocking question.

Rehearsal for `cherry-pick` — the exact conflict set per commit, target untouched:

```
$R rehearse --source <SRC> --target <TGT> --commits <sha1>,<sha2>,...
```

It works in a throwaway clone under the system temp directory and removes it afterwards. Conflicts are resolved with the source's version only so later commits can apply; treat the result as the set of conflicting **paths**.

## 2. Technique

| Technique | Use when |
|-----------|----------|
| `merge` | Whole source branch carried and nothing left out |
| `cherry-pick` | Only some commits, or out-of-scope source changes exist |

`cherry-pick` does not record the source as merged. State this in the plan: a later merge of the source into the target meets the same overlaps again.

## 3. Plan and approval

The plan follows `retrofit-plan-template.md`. **When presenting it for approval:**

```
$R plan-hash --plan <plan path>
```

Write the result into the plan's Approval section as `**Plan hash (sha256):** <hash>`. The hash covers the plan text from `## Checkouts` up to `## Execution log` (so the overlap register, scope, technique, rollback point and validation plan). Changing any of it afterwards — including between presentation and approval — invalidates it; changing only the status line, the approval row, or the execution log does not.

When the human approves, run `plan-hash` again. If it differs from the recorded hash the plan changed since it was presented: present it again. Otherwise record approver and date and set the status to **Approved**. A revision means a new hash and a new presentation.

## 4. Apply (after Approved only)

```
$R check-gate --target <TGT> --plan <plan path>
```

Exit 0 only when: status is **Approved**, no overlap row is pending, the hash recorded at presentation still matches, and target HEAD equals the plan's rollback point with a clean tree. Otherwise stop: 5 not approved, 6 hash missing or changed, 7 target moved or dirty → return to the plan gate.

For each carried commit, oldest first:

```
$R step --target <TGT> --plan <plan path> --sha <sha> --product-paths <a,b,c> [--mainline 1] [--technique merge]
```

`step` (needs the plan to be Approved and the hash to match, every time) cherry-picks without committing, then:

- resolves each conflict whose path has an approved textual row: `keep target` → ours, `take source` → theirs;
- **unplanned conflict** → undoes the step (`git reset --hard HEAD`: HEAD does not move), exits 20 → return to the plan gate;
- `combine` row → leaves conflict markers, exits 21 → edit to the row's "Resulting behavior", `git add` the file;
- puts out-of-scope paths back to the target's version;
- exits 10 when nothing in scope is left (skip the commit; note it in the execution log).

On exit 0 it has staged the result. Then apply any approved non-textual resolution yourself (for a migration version collision, `git mv` the carried file to the next free version — never edit an applied migration; regenerate lockfiles with the package manager), and commit in the agreed shape: `git commit -C <sha>` per commit (preserves the source author and message), one commit at the end, or leave staged. `step` never commits, so `git commit` stays a permission prompt.

Then:

```
$R verify --target <TGT> --plan <plan path> --product-paths <a,b,c>
```

| Check | Fails with |
|-------|-----------|
| No conflict markers; no unmerged paths; out-of-scope paths identical to the rollback point; migration versions unique | 8 |
| Conflicts met equal the plan's textual rows (none unplanned, none missing) | 4 |

`verify` proves the textual and structural part only. Run the plan's build and test commands through the runners next, and record them in `artifacts/test-results-<date>.md`. A retrofit is not reported conflict-free without a build or test result, or an approver's explicit acceptance of the plan's "Unverified" row.

## Rollback

Only when every commit in `<rollback>..HEAD` was made by this run and `git merge-base --is-ancestor <rollback> HEAD` holds:

```
git reset --hard <rollback SHA>
```

Never `reset --hard` onto a remote ref, never force-push.

## Provenance

- Every carried behavior cites its source commit: `source_path`, `source_locator` (`<sha>:<lines>`), `confidence`.
- A `combine` result composes only behavior found on one of the two branches. Anything else is an `ASSUMPTION-<id>` and blocks approval.
- Intent unclear and both branches silent → `BLOCKED_CONFLICT`; the human decides.

## Never

- `git push`, `--force`, `git rebase`, `git commit --amend`, or `git reset` onto a remote ref.
- Any write in the source checkout, or a remote or branch added to the target for the analysis.
- A git command that changes the target while the plan is Proposed (the guard hook blocks it; `retrofit.py` refuses it too).
