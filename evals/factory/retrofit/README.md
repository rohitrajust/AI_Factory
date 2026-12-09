# /retrofit-branch regression suite

Tests for `.claude/skills/branch-retrofit/scripts/retrofit.py` and `.claude/hooks/retrofit-guard.mjs`.
Python 3 standard library, `git` 2.38+, and `node` only. Each test builds a throwaway repo with a source branch
(`release`) and a target branch (`client`) in the system temp directory and removes it afterwards.

```bash
python3 -m unittest discover -s evals/factory/retrofit -v
```

| File | Covers |
|------|--------|
| `test_retrofit.py` | `analyze` (read-only proof, dirty target, wrong `target_ref`, unrelated history, option-shaped input, patch-equivalent and merge commits, manifest / gate-file / rename overlaps), `rehearse`, `check-gate` (Proposed, pending row, missing or stale hash, moved target), `step` (full apply, unplanned conflict undone, `combine`, merge technique, merge commits with `--mainline`), `verify` (duplicate migration, planned conflict that never happened) |
| `test_retrofit_guard.py` | The hook: Proposed blocks target mutation, read-only analysis allowed, Approved allows apply but not push, Applied / Rejected / no plan unrestricted, `cd` and `git -C` resolution, rehearsal in a fresh clone, malformed input, registration in `settings.json` |

Set `RETROFIT_SCRIPT` or `RETROFIT_HOOK` to run the suite against a modified copy (used for mutation checks: a broken copy must fail at least one test).

What this suite does not cover: an agent following the command contract end to end. That needs a model run; see the command's Definition of Done.
