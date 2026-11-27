---
name: eval-suite
description: Generate and run BRD/story evals, score coverage, emit completeness ledger and fix-queue for /close-eval-gaps. Use for /run-eval (incremental or full-sweep).
---

# Eval Suite

## Read first
- `evals/product/README.md` — layout, three-file format, status legend
- `evals/product/STATUS.md` — EXISTS / IMPROVED / NEW / MISSING / WAIVED
- `evals/product/templates/completeness-ledger.md` — required per run
- `.claude/config.yaml` → `evals:` — the only block that changes per product repo

## Completeness (enterprise bar)
1. Extract every `rule_id` from `evals.rule_source`.
2. Incremental = sprint_scope **union** always-on safety families: L1-04, L1-05, L1-08, L1-09, L4-03 **union** agent-result families (TCG completeness, coverage-gate honesty, `/run-tests` vs matrix, Playwright AC citations, intake-scan when untrusted inputs were used, defect-analysis completeness, coding gaps).
3. Write `evals/product/results/<date>-completeness-ledger.md`. Every in-scope rule, always-on family, and agent-result check gets a row.
4. A family with zero cases is `catalog_gap` / FAIL — not green. Silence is a finding.
5. Confidence `high` only when no in-scope P0/P1/safety row is NEW, MISSING, or red.
6. Cross-read existing security-agent artifacts when present; copy cited P0/P1 as `imported_finding`. Do not invent vulns. Do not run SAST/DAST (security-agent).

## Generate a case for an uncovered rule
1. Find the rule in `evals.rule_source`.
2. Place the case in the matching family (`wave-1/<family>/cases/`), not only L1-10.
3. If an existing test already asserts it, write a **pointer case** (`prompt.md` + `GRADING.md`, status EXISTS).
4. Otherwise write the three-file case (`evals/product/templates/case.three-file.README.md`).
5. Safety families need a positive case and a mandatory-negative case (or pointers to tests that already do).

## Run
Reuse suites from `evals.test_commands` in config. Never invent a new runner. Run every ledger row, not only pre-existing cases.

## Sanity vs verdict
- **Sanity failure** — grader broken. Fix the eval; not a product signal.
- **Verdict failure** — grader ran; product failed. This goes to the fix-queue.
- Do not report a product pass while any in-scope row is NEW/MISSING or a grader has an unresolved sanity error.

## Failure report
Write results md/json, completeness ledger, `fix-queue.json` (with `severity`), `fix-log.md`. Do not complete `/run-eval` while `auto_fix: true` items are open. Walk via `/close-eval-gaps` (max 3 per item; stop when the item is green). P0/P1 security and imported findings stay `auto_fix: false`. `/expand-test-coverage` and `/review-changes` do **not** run eval-agent.

## Loop
Plan → Act → Validate → Refine (max 3 ceiling). Iteration 1 Validate pass → stop. Refine only from findings.

## Gates
Reuse `quality_gates` coverage floors. Do not define a second competing bar. Cannot lower gates. Cannot waive P0/P1.

## Subagent
`.claude/subagents/eval-agent.md`
