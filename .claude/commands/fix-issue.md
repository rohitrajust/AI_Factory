---
description: Triage, analyze, and fix a reported bug, gap, or enhancement **without ad-hoc inline prompting**
argument-hint: "$ARGUMENTS"
model: opus
---
Arguments: $ARGUMENTS

# /fix-issue

## Objective
Triage, analyze, and fix a reported bug, gap, or enhancement **without ad-hoc inline prompting**.
Classification and routing happen **in this command** (no triage agent, no `*-fix-agent` peers).
Wait for human approval on the fix plan before writing production code.
Run unit + regression tests and produce a complete issue log.

Sprint-cited diffs use `/apply-requirements`. This command is for issues **not** already an approved SP item.

## When to use
- Ad-hoc bug, gap, or enhancement found in dev, QA, or review
- User wants a production-grade fix with test evidence — not a workaround

## Example

```
/fix-issue
Issue: Search by record ID returns empty when a location filter is set
Steps: Open search → enter id 12345 → select location → submit
Expected: matching row
Actual: empty grid, no error
Severity: High
```

## Preconditions (Hard Stop)
- [ ] User provided issue description (what, steps, expected vs actual — or agent asks and **STOPS**)
- [ ] If severity is Critical and production-impacting → confirm environment scope before implement

---

## Phase 0 — Classification (embedded triage; no triage agent)

The **orchestrator** classifies using the rules below, records rationale in the orchestrator audit, then delegates.
Do **not** write production code in this phase. Do **not** have the orchestrator write `artifacts/issues/**` (`scope.yaml` audit-only). The primary agent writes the issue log, copying the orchestrator's classification.

### Required inputs (refuse Phase 0 if missing)

| Field | Required | Notes |
|-------|----------|-------|
| Issue summary | Yes | One-line what is wrong |
| Steps to reproduce | Yes for bugs | Skip only for pure doc/config asks |
| Expected behavior | Yes | |
| Actual behavior | Yes for bugs | |
| Severity | Preferred | Critical / High / Medium / Low |

If any required field is missing → **refuse Phase 0** (Required input absent). Register Open DQ. Do not run a numbered clarification round. Do not invent classification.

### Classification rules

Evaluate signals in order; first strong match wins. When multiple apply, use **full-stack** order (backend first, then frontend).

| Classification | Route to | Signals (any strong match) |
|----------------|----------|----------------------------|
| **backend** | **backend-agent** (mode `fix`) | Stack trace in `modules.api`; HTTP 4xx/5xx from API; wrong/missing DB data; Flyway/migration; service/repository/validator; OpenAPI/DTO mismatch; auth/filter on API |
| **frontend** | **frontend-agent** (mode `fix`) | UI layout/state/routing only; client-side validation; page/component; API call wrong from UI but API correct in Postman/curl; proxy `/api` config in UI |
| **full-stack** | **backend-agent** then **frontend-agent** (both mode `fix`) | Contract mismatch (UI sends payload API rejects); end-to-end flow broken across both; shared field semantics unclear |
| **config-env** | **backend-agent** (mode `fix`) or human | Local env (JDK, DB, proxy, `JAVA_HOME`); not application logic — document fix in issue log; minimal or no code |
| **needs-clarification** | **STOP — ask human** | Cannot reproduce; expected behavior contradicts BRD; ambiguous whether bug or enhancement; missing acceptance criteria |

### Context to load before routing

| Source | Purpose |
|--------|---------|
| `config.yaml` `brd_drafts` / accepted BRD | Business intent |
| `modules.openapi` | API contract |
| `docs.feature_notes` | Feature notes |
| Related code (grep / code search) | Root-cause hints |
| `artifacts/audit/*` | Recent related changes |

### Classification output (issue log, written by primary agent)

Record in `artifacts/issues/<date>-<slug>.md`:

- **Classification:** backend | frontend | full-stack | config-env
- **Rationale:** 1–3 sentences citing signals
- **Primary agent:** backend-agent and/or frontend-agent (mode `fix`)

---

## Phase 1 — Analyze (fix mode; no code yet)

| Classification | Agent |
|----------------|-------|
| backend | **backend-agent** (mode `fix`) |
| frontend | **frontend-agent** (mode `fix`) |
| full-stack | **backend-agent** → then **frontend-agent** (sequential, both mode `fix`) |
| config-env | **backend-agent** (doc/env) or escalate to human |

Fix agent must:

1. Reproduce or trace the issue in code/tests/logs
2. Document **root cause** (not symptom only)
3. Produce **impact analysis** (files, endpoints, schema, UI routes, tests at risk)
4. Produce **fix plan** — production-grade, reuse existing patterns, no workarounds
5. Flag BRD/OpenAPI interpretation changes → **STOP for PO confirmation** (do not implement)
6. Flag breaking API/schema changes → **STOP for architect confirmation**

Update issue log with analysis sections. Then **STOP**.

### Human gate — fix plan approval

Present fix plan to human. Wait for explicit **"proceed"** (or equivalent approval).

| Human response | Action |
|----------------|--------|
| proceed / approved / yes | Continue to Phase 2 |
| revise / change plan | Update plan; **STOP** again for approval |
| cancel / no | Close issue log as cancelled; write audit only |

**Do not implement until approved.**

---

## Phase 2 — Implement (after approval only)

| Area | Agent | Subagents |
|------|-------|-----------|
| Backend | **backend-agent** (mode `fix`) | api-agent gate 2 (verify/update); schema-migration-generator (if DB); spring-module-generator; test-case-generator; quality-agent → br-coverage-validator (`pre-script`); **api-test-runner** |
| Frontend | **frontend-agent** (mode `fix`) | mockup-to-component (if layout); next-component-generator; test-case-generator; e2e-scenario-writer (if journey changed); quality-agent → br-coverage-validator (`pre-script`); **ui-test-runner** |

Follow `.claude/rules/30-production-fix-governance.md` — minimal diff, no reinvention, no applied Flyway edits.
`validation-chain-generator` when cited validation BRs change.

---

## Phase 3 — Validate & close

| Check | Command / agent |
|-------|-----------------|
| New/changed unit tests | test-case-generator output |
| API regression | **api-test-runner** |
| UI regression | **ui-test-runner** |
| E2E (if user-facing flow changed) | ui-test-runner / Playwright skill |
| Issue log complete | `artifacts/issues/<date>-<slug>.md` |
| Audit | `artifacts/audit/<date>-fix-issue-<slug>.md` |

If API contract, schema, or security surface changed → recommend `/review-changes`.

## Runtime Inputs

### Required
- Issue summary
- Expected behavior
- Steps to reproduce and actual behavior (bugs)

### Optional
- Severity
- BR / OpenAPI / story IDs
- Environment notes

## Use Agents
orchestrator-agent → backend-agent and/or frontend-agent (mode `fix`) per Phase 0 classification

## Enforce Rules
- `.claude/rules/30-production-fix-governance.md`
- `.claude/rules/09-agent-orchestration.md`
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/07-testing-and-quality.md`
- `.claude/rules/03-backend-springboot.md` (backend)
- `.claude/rules/04-frontend-nextjs.md` (frontend)
- `.claude/rules/05-api-contracts.md` (if API touched)
- `.claude/rules/22-behavior-provenance-and-anti-invention.md`
- `.claude/rules/23-test-generation.md`

## Use Templates
`issue-log-template.md` (**required**), `plan-act-validate-refine-loop.md`, `audit-trail-template.md`, `test-cases-template.md`, `test-cases-br-coverage-template.md`, `test-matrix-template.md`, `test-results-template.md`

## Use Skills
`.claude/skills/jacoco-coverage/SKILL.md` (backend), `.claude/skills/playwright-e2e/SKILL.md` (UI E2E if needed)

## Command-Specific Hardening
- Classification is in this command — do not invent a triage agent.
- Do not add `backend-fix-agent` / `frontend-fix-agent` peers.
- Distinct from `/apply-requirements` (cited sprint diffs) and from `/implement-api` / `/implement-ui` (approved SP items).
- Stay in `scope.yaml` write allowlists.
- After **proceed**: write/update `docs/test-cases.md` for the fix’s cited FR/BR/AC, then quality-agent → br-coverage-validator **PASS**, then scripts and runners. Implementers must not write the coverage file.
- After **proceed** on Java: persist `artifacts/templates/<resource>-vars.yaml` and run `tools/templates/render_check.py`. Do not rewrite controller style.

## Execution Policy
Plan → Act → Validate → Refine (max 3 ceiling). Iteration 1 Validate pass → stop. Refine only from findings. Escalate with owners after iteration 3.

## Clarification Protocol
Missing issue summary, expected behavior, or bug repro fields (Phase 0) → register Open DQ and refuse (Required input). Do not invent classification. After analysis, **STOP** and wait for human **proceed** before Phase 2. Do not implement before **proceed**.

## Definition of Done
- [ ] Classification recorded with rationale (Phase 0)
- [ ] Root cause + impact + fix plan documented
- [ ] Human approved fix plan before implementation
- [ ] Production-grade fix (no workarounds per rule 30)
- [ ] `docs/test-cases.md` + matrix for the fix’s cited rules
- [ ] `docs/test-cases-br-coverage.md` **PASS** from br-coverage-validator before scripts
- [ ] Unit tests for new/changed behavior
- [ ] `tools/templates/render_check.py` PASS when Java API/tests changed
- [ ] Module regression pass (API and/or UI)
- [ ] `artifacts/issues/<date>-<slug>.md` complete
- [ ] `artifacts/audit/<date>-fix-issue-<slug>.md` written
- [ ] `artifacts/test-results-<date>.md` updated if tests ran
- [ ] Harness updated (phase-changing)

## Outputs
- Code fixes under `modules.api` and/or `modules.ui`
- `artifacts/issues/<date>-<slug>.md`
- `artifacts/audit/<date>-fix-issue-<slug>.md`
- `artifacts/test-results-<date>.md` (when tests run)
- `artifacts/e2e-test-results-*.md` (if E2E ran)
- Forward-only SQL / OpenAPI updates only when plan approved and needed

## Next command

> ✅ `/fix-issue` complete.  
> **Next command:** `/review-changes` if API/schema/security impact; otherwise `/pr-assist` when ready to open a PR.

| Condition | Next command |
|-----------|--------------|
| API, schema, auth, or security surface changed | `/review-changes` |
| Ready to open PR | `/pr-assist` |
| Another unrelated issue | `/fix-issue` with new description |
| Fix reveals sprint-sized scope | `/plan-sprint` or `/plan-governed-stories` |
