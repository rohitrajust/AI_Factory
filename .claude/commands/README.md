# Commands

Intake: `/generate-user-story`, `/generate-brd`, `/ingest-figma-sketch`, `/figma-to-nextjs`. Raw-source commands run `scripts/intake-safety-scan.py` first (rule 31). Not `/plan-sprint` or execute.
Plan: `/plan-governed-stories`, `/plan-sprint`, `/plan-bounded-context`
Execute (locked): `/implement-api` → `/implement-ui` → `/expand-test-coverage` → **[human: test-package Approved]** → `/run-tests` → `/run-eval` → `/review-changes` → `/application-summary`
Batch: `/deliver-sprint` (same spine; **STOP** after expand Pending Approval). Surgical: `/apply-requirements`. Reactive: `/fix-issue`. Retrofit: `/retrofit-branch` (two checkouts; **STOP** for answers, **STOP** for plan Approved).
Quality scorecards: `/validate-kpi-metrics`. Perf: `/performance-test`. Security satellites: `/sast-scan`, `/dast-scan`, `/threat-profile`. Cutover: `/prepare-cutover`.
Inner: `/close-eval-gaps` (only from `/run-eval`).
Do **not** add generate-backend/frontend/wire as public execute commands.
Do **not** add Enterprise `/phase-*` wrappers.
Do **not** add public `/write-tech-spec` or `/gap-analysis` — they are internal steps of `/generate-user-story` and the plan commands.
Do **not** add `backend-fix-agent` / `frontend-fix-agent` / `figma-design-system-agent` peers.

Full map: repository `CLAUDE-FLOW.md`.
