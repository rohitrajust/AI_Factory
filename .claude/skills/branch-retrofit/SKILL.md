---
name: branch-retrofit
description: Git recipe for /retrofit-branch — read-only divergence analysis of two checkouts of the same repo, dry-run overlap detection, technique selection, plan-driven apply onto the target, verification, and rollback. Use when carrying product-code changes from one branch onto another.
---

# Branch retrofit

Procedure for `/retrofit-branch` (change-agent mode `retrofit`). Governance is in [`29-branch-retrofit-governance.md`](../../rules/29-branch-retrofit-governance.md). This file is the how.

`SRC` = source checkout path, `TGT` = target checkout path. Run every command **from inside the target checkout** (not `git -C`), so the permission rules in `settings.json` apply. Never run a write command in `SRC`. Requires git 2.38 or later for `merge-tree --write-tree`.

## Phases

1. **Analyze** — read-only; produces the change inventory and overlap list.
2. **Ask** — questionnaire; only rows git and config could not answer.
3. **Plan** — technique + overlap register; **STOP** for approval.
4. **Apply** — exactly the approved plan; then verify, test, commit locally.

## 1. Analyze (read-only)

Nothing here changes the target's working tree, index, branches, or config. `FETCH_HEAD` and unreachable objects are the only things written.

```
git status --porcelain                                  # must be empty (precondition)
git fetch --no-tags <SRC> <source_ref|HEAD>             # into FETCH_HEAD only; no remote, no branch
git rev-parse HEAD FETCH_HEAD                           # target SHA (rollback point), source SHA
git merge-base HEAD <source_sha>                        # non-zero exit → no shared history
git rev-list --left-right --count HEAD...<source_sha>   # commits ahead: target, source
git log --oneline --reverse <base>..<source_sha>        # source commits, oldest first
git diff --name-status <base> <source_sha>              # source changes
git diff --name-status <base> HEAD                      # target changes
git merge-tree --write-tree --name-only HEAD <source_sha>   # dry-run merge; exit 1 = conflicts, paths listed
```

Then:

- **Scope split.** In scope = paths under `modules.api`, `modules.ui`, `modules.openapi` from the target's `.claude/config.yaml`. Everything else is out of scope.
- **Semantic overlaps.** Check each class in the command's overlap table. Migrations: compare the version prefixes of files each side **added** since the base; an equal version on both sides is an overlap even though the filenames differ and git reports no conflict.
- **No merge-base.** Do not pick a base. Ask (questionnaire row 3).

## 2. Technique

| Technique | Use when | Conflict rehearsal |
|-----------|----------|--------------------|
| `merge` | Whole source branch, nothing left out | `merge-tree` output above is exact |
| `cherry-pick` | Subset of commits, or out-of-scope source changes exist | Rehearse in a throwaway clone |
| `path-port` | No shared history | Every in-scope path that differs on both sides is an overlap |

`cherry-pick` and `path-port` do not record the source as merged. State this in the plan: a later merge of the source into the target meets the same overlaps again.

Rehearsal for `cherry-pick` — exact conflict set per commit, target untouched:

```
git clone <TGT> <temp dir outside both checkouts>
# in the clone:
git fetch --no-tags <SRC> <source_ref|HEAD>
git cherry-pick --no-commit <sha>                       # one commit at a time, oldest first
git diff --name-only --diff-filter=U                    # conflicts for this commit → overlap register rows
```

Leave the clone in the system temp directory. Never create it inside either checkout.

## 3. Apply (after Approved only)

Re-check first: `git rev-parse HEAD` equals the plan's rollback point and `git status --porcelain` shows nothing but this run's artifacts. If not, the plan is stale — return to Analyze.

### `merge`
```
git merge --no-commit --no-ff <source_sha>
git diff --name-only --diff-filter=U                    # must equal the register's textual rows
```

### `cherry-pick` (per carried commit, oldest first)
```
git cherry-pick --no-commit <sha>
git diff --name-only --diff-filter=U                    # each path must have an approved row
```

### Resolving an approved row
| Resolution | Action |
|------------|--------|
| `keep target` | `git checkout --ours -- <path>` then `git add <path>` |
| `take source` | `git checkout --theirs -- <path>` then `git add <path>` |
| `combine` | Edit to the plan's "Resulting behavior", then `git add <path>` |

During `merge` and `cherry-pick`, **ours is the target** and **theirs is the source**.

### After each apply step
- Out-of-scope paths back to the target's version: `git restore --source=HEAD --staged --worktree -- <paths>` (also removes files the source added).
- Semantic rows: apply as approved — for a migration version collision, `git mv` the carried file to the next free version; never edit an applied migration.
- Lockfiles: regenerate with the package manager; do not merge by hand.
- `git diff --cached --quiet` true → nothing in scope remains for this commit; skip it and note it in the execution log.
- Commit in the agreed shape: `git commit -C <sha>` per commit (preserved), or one commit at the end. Left staged → no commit.

### Conflict with no approved row
Stop. Do not resolve it.

```
git merge --abort                                       # merge
git restore --source=HEAD --staged --worktree -- .      # cherry-pick --no-commit (it has no --abort state)
```

If this run already made commits, return to the rollback point — only when `git merge-base --is-ancestor <rollback> HEAD` holds and every commit in `<rollback>..HEAD` is one this run made:

```
git reset --hard <rollback SHA>
```

Then go back to the plan gate.

## 4. Verify

| Check | Command | Expected |
|-------|---------|----------|
| No conflict markers | `git grep -n -e '^<<<<<<< ' -e '^>>>>>>> ' -- .` | no output |
| No unmerged paths | `git diff --name-only --diff-filter=U` | no output |
| Out-of-scope untouched | `git diff --name-only <rollback> HEAD -- <out-of-scope paths>` | no output |
| Only planned paths changed | `git diff --name-status <rollback> HEAD` | matches plan scope |
| Build and tests | plan's validation commands via the runners | pass |

Record commands, environment, and counts in `artifacts/test-results-<date>.md` (rule 17).

## Provenance

- Every carried behavior cites its source commit: `source_path`, `source_locator` (`<sha>:<lines>`), `confidence`.
- A `combine` result composes only behavior found on one of the two branches. Anything else is an `ASSUMPTION-<id>` and blocks approval.
- Intent unclear and both branches silent → `BLOCKED_CONFLICT`; the human decides.

## Never

- `git push`, `--force`, `git rebase`, `git commit --amend`, or `git reset` onto a remote ref.
- Any write in the source checkout.
- Adding a remote or a branch to the target for the analysis.
