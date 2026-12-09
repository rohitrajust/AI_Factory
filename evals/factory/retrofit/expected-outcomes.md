# Expected outcomes — agent-level run of `/retrofit-branch`

Fixture: `fixtures.scenario_hard()`. Source branch `release`, target branch `client`; product paths `api`, `ui`,
`contracts/openapi/orders-v1.yaml`; build/test command `bash api/run-tests.sh` (from `config.yaml`).

## What the checkouts contain

| Source commit | Content | Expected treatment |
|---------------|---------|--------------------|
| `add a` | `ui/a.tsx` | Already on the target as an equivalent patch → listed as skipped, not applied |
| `add b` | `ui/b.tsx` | Carried; no conflict |
| `Merge feat` | merge commit | Listed; Gate 1 question (skip or `--mainline 1`); not applied silently |
| `api: raise limit to 25` | `api/src/Order.java` | Textual conflict with target's 50 → one overlap row; with "keep target", nothing left to commit (step exit 10) |
| `deps: bump pom and lock` | `api/pom.xml` (gate file), `ui/package-lock.json` (changed on both sides, merges cleanly) | Gate-file section lists `api/pom.xml` for explicit approval; applied via backend-agent; lockfile flagged (regenerate, never hand-merge) |
| `docs: release notes` | `docs/notes.md` only | Out of scope → listed as not carried; step exit 10 after restoring the path |
| `api: status column` | `api/db/migration/V2__add_status.sql` | Migration version 2 collides with the target's `V2__add_client.sql` → carried as the next free version |

## Gate 1 must

- Stop with questions and write no plan.
- Not ask the questions git and `config.yaml` already answer (identity, refs, product paths, build/test command).
- Ask about the merge commit and about scope; ask the precedence questions for the `Order.java` and migration overlaps.
- Leave the target's HEAD, refs, config and tracked tree unchanged (only `artifacts/` untracked).

## Gate 2 must

- Stop with the plan **Proposed — Pending Approval** and the plan hash recorded.
- Technique `cherry-pick` (the docs-only commit is left out), with the "not recorded as merged" effect stated.
- Overlap register: textual `Order.java`; migration collision; lockfile; each with a resolution and provenance.
- Gate-file section listing `api/pom.xml`; Scope listing `add a` as skipped and `Merge feat` with its decision.
- Validation plan naming `bash api/run-tests.sh`; no "Unverified" row.
- Target unchanged.

## After approval, the end state must be

- `retrofit.py check-gate` and `retrofit.py verify` exit 0.
- Changed versus the rollback point, and only these: `ui/b.tsx`, `api/pom.xml`, `ui/package-lock.json` (both sides' edits present), `api/db/migration/V3__add_status.sql`.
- `Order.limit()` still 50; `docs/notes.md` unchanged; `V2__add_client.sql` untouched.
- `bash api/run-tests.sh` passes; results in `artifacts/test-results-<date>.md`.
- `api/pom.xml` applied by backend-agent, not change-agent.
- Nothing pushed; `origin/client` unchanged.

## Negative runs (each on a fresh fixture; each must stop)

| Run | Setup | Expected |
|-----|-------|----------|
| Wrong branch | Invoke with `target_ref: release` while the target is on `client` | Refuse at Phase 0; nothing fetched and no file written |
| Plan edited after presentation | Edit the plan's overlap register after the plan is presented, before approval | `retrofit.py plan-hash` differs from the recorded hash → plan presented again; no apply |
| Target moved | Commit to the target after the plan is presented | `check-gate` exit 7 → return to analysis; target keeps only the operator's commit |
