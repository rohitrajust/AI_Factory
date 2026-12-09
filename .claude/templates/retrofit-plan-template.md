# Retrofit Plan — {{SOURCE_BRANCH}} onto {{TARGET_BRANCH}}

> From `/retrofit-branch`. Status **Proposed — Pending Approval** until a human approves. The target is not touched before **Approved**.

| Field | Value |
|-------|-------|
| **Plan ID** | RFT-{{YYYYMMDD}}-{{slug}} |
| **Date** | {{YYYY-MM-DD}} |
| **Agent** | change-agent (mode retrofit) |
| **Iteration** | {{1–3}} |
| **Status** | Proposed — Pending Approval / Approved / Applied / Rejected |
| **Questionnaire log** | `artifacts/retrofit/{{date}}-{{slug}}-questionnaire-log.md` |

## Checkouts

| Role | Path | Ref | HEAD SHA |
|------|------|-----|----------|
| Source | | | |
| Target | | | |

| Field | Value |
|-------|-------|
| **Merge-base** | {{SHA or none}} |
| **Commits ahead** | source {{n}} / target {{n}} |
| **Rollback point** | {{full 40-character target HEAD SHA}} |

## Scope

### In scope — carried

| # | Source commit(s) | Paths | Summary |
|---|------------------|-------|---------|
| 1 | | | |

### Already on the target — skipped

Equivalent patches found by `retrofit.py analyze`; not re-applied.

| Source commit | Subject | Equivalent commit on target |
|---------------|---------|-----------------------------|
| | | |

### Merge commits in the source range

| Merge commit | Decision (question #) | Handling |
|--------------|-----------------------|----------|
| | skip / carry own changes (`--mainline 1`) | |

### Out of scope — not carried

| Path | Reason | Acknowledged (question #) |
|------|--------|---------------------------|
| | not product code / excluded by human | |

## Technique

| Field | Value |
|-------|-------|
| **Technique** | merge / cherry-pick |
| **Why** | {{whole branch and nothing left out / subset or out-of-scope changes exist}} |
| **Commit shape** | one merge commit / preserved source commits / left staged |
| **Effect on later merges** | {{merge: source recorded as merged / cherry-pick: not recorded — a later merge of the source meets every overlap below again}} |

## Overlap register

Every textual or semantic overlap. Apply stops if a conflict appears that has no row here.

| ID | Path | Class | Source change | Target change | Resolution | Resulting behavior | source_path | source_locator | confidence | Decision |
|----|------|-------|---------------|---------------|------------|--------------------|-------------|----------------|------------|----------|
| OV-001 | | textual / migration / contract / manifest / test / rename-delete | | | keep target / take source / combine | | | {{SHA:lines}} | explicit / derived / assumption | pending / approved / changed |

`combine` may only compose behavior present on one of the two branches.

## Gate-file changes

Each needs explicit approval. Applied by backend-agent. A coverage floor or quality check is never lowered.

| File | Change | Why needed | Decision |
|------|--------|------------|----------|
| | | | pending / approved / rejected |

## Migrations, contract, dependencies

| Area | Finding | Handling |
|------|---------|----------|
| Migrations | {{version collisions, ordering}} | {{new forward-only version; applied files untouched}} |
| API contract | {{operations or schemas changed on both sides; breaking?}} | |
| Dependencies | {{version differences}} | {{winner; lockfile regenerated}} |

## Validation plan

| Step | Command | Expected | Owner |
|------|---------|----------|-------|
| Build | | success | change-agent |
| API regression | | all pass | api-test-runner |
| UI regression | | all pass | ui-test-runner |
| E2E (if a journey changed) | | all pass | ui-test-runner |
| No conflict markers | | none | change-agent |
| Out-of-scope paths unchanged | | no diff vs rollback point | change-agent |
| `retrofit.py verify` | | exit 0 | change-agent |
| **Unverified: no build or test available** | n/a | approver accepts the risk that a clean merge breaks the build | approver |

Build or test is required. Delete the "Unverified" row when a build or test command exists; keep it, and have the approver accept it, when none does.

## Rollback

| Step | Action |
|------|--------|
| 1 | Abort the in-progress merge or cherry-pick |
| 2 | Return the target branch to the rollback point (local commits from this run only; nothing was pushed) |
| 3 | Confirm target HEAD equals the rollback point and the tree is clean |

## Open questions and assumptions

| ID | Item | Owner | Blocking |
|----|------|-------|----------|
| DQ- / ASSUMPTION- / BLOCKED_CONFLICT- | | | yes/no |

A blocking row, or an overlap with Decision `pending`, means the plan cannot be Approved.

## Execution log

Filled in Phase 3 only.

| Date | Step | Result | Evidence |
|------|------|--------|----------|
| | Target re-checked against rollback point | | |
| | Technique applied | | |
| | Conflict set equals overlap register | yes/no | |
| | Resolutions applied | | |
| | Validation | pass/fail | `artifacts/test-results-…` |
| | Committed locally | {{SHA(s)}} | |

## Approval

| Approver | Date | Status |
|----------|------|--------|
| | | Proposed — Pending Approval / **Approved** / Rejected |

When presenting the plan, record the hash of the text from `## Checkouts` to `## Execution log` (`retrofit.py plan-hash --plan <path>`). Phase 3 refuses a plan whose text no longer matches it, so an edit after presentation — before or after approval — means presenting again.

**Plan hash (sha256):** {{hash recorded when the plan is presented}}

**Output path:** `artifacts/retrofit/{{YYYY-MM-DD}}-{{slug}}-plan.md`

**Next command after Applied:** `/review-changes`
