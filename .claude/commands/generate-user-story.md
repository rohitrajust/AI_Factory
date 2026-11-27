---
description: Convert validated business rules, existing documents, or CSV sources into an enterprise techno-functional story pack for `/plan-governed-stories`
argument-hint: "$ARGUMENTS"
model: sonnet
---
Arguments: $ARGUMENTS

# /generate-user-story

## Objective
Convert validated business rules, existing documents, or CSV sources into an enterprise techno-functional story pack for `/plan-governed-stories`. Does **not** author a BRD from transcripts.

The engineering tech spec is an **internal step** of this command (former `/write-tech-spec`). business-analyst-agent does not write it.

## Orchestration
| Phase | Role | Agent / Subagent |
|-------|------|------------------|
| 1 Story pack | Primary | business-analyst-agent + gherkin-writer, invest-validator, gap-identifier |
| 2 Tech spec | Internal | documentation-agent (mode `tech-spec`) + tech-spec-formatter, nfr-checklist-builder |

documentation-agent writes `docs/specs/<slice>/tech-spec.md` from **cited** sources only. Silent NFR/rollback → gap rows in the spec. Do not invent.

## Use Agents
orchestrator-agent → business-analyst-agent, then documentation-agent (mode `tech-spec`)

## Runtime Inputs

### Required
- `business_rule_sources`: BR catalogs, reverse-engineering outputs, docs, **or CSV**

### Optional
- `feature_or_slice_name`, `story_scope_filter`, `sprint_number`, `existing_story_paths`

## CSV source pattern
When the source is a spreadsheet/CSV (sprint stories export):

| Column (any of) | Maps to |
|-----------------|---------|
| story_id / id | Story ID |
| title / name | Story title |
| description / narrative | User narrative |
| acceptance / ac | Acceptance criteria seeds |
| module / bounded_context | Module binding |
| priority | MoSCoW / rank |

Missing columns → gap rows + questions. Do not invent schema, endpoints, or UI labels from blank cells.

## Enforce Rules
- `.claude/rules/00-global-governance.md`
- `.claude/rules/01-project-context.md`
- `.claude/rules/13-business-analysis-invest.md`
- `.claude/rules/07-testing-and-quality.md`
- `.claude/rules/22-behavior-provenance-and-anti-invention.md`
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/09-agent-orchestration.md`
- `.claude/rules/28-techspec-and-doc-quality.md`
- `.claude/rules/31-untrusted-intake.md`

## Intake safety gate
Raw `business_rule_sources` (docs, CSV, catalogs) only — not an already-emitted story pack or sprint plan. Load `.claude/skills/intake-safety/SKILL.md`. Run `python3 scripts/intake-safety-scan.py` on those paths **before** spawning business-analyst-agent. Exit 2 → STOP. Exit 1 → STOP until redaction or waiver. Exit 0 → continue.

## Use Templates
`techno-functional-story-pack-template.md`, `gherkin-story-template.md`, `traceability-matrix-template.md`, `audit-trail-template.md`, `tech-spec-template.md`

## Clarification Protocol
Resolve-before-ask `sprint_number` from path/branch. Register Open DQ for remaining:
1. Which sources are authoritative
2. Draft vs signed/validated rules
3. Full catalog vs filter
4. CSV column mapping if headers are nonstandard

Do not invent. Do not STOP for a clarification round except human gates. Still refuse when Required sources are absent.

## Execution Policy
Plan → Act → Observe → Reflect with INVEST validate. Max 3.

## Command-Specific Hardening
- Trace every scenario to a rule ID.
- Do not invent columns when sources are silent — gap + question.
- Stop if rules are unvalidated without an SME path.
- TBD belongs only in the gaps table, not in story body.
- Tech spec: BA does not write `docs/specs/**`. Silent NFRs are gaps, not invented controls.

## Artifact Persistence
`docs/sprint<sprint_number>/userstory/<slice>-techno-functional-pack.md` + `docs/sprint<sprint_number>/manifest.json` + `docs/specs/<slice>/tech-spec.md` + `artifacts/audit/<date>-generate-user-story-<task>.md`

## Definition of Done
- [ ] Intake-safety scan exit 0, or exit 1 with recorded human redaction/waiver
- [ ] INVEST + five technical dimensions (DDL, API, UI, data, wiring) or gap rows
- [ ] Provenance table; no TBD in body (gaps table only)
- [ ] Manifest entry `kind: techno-functional-story-pack`
- [ ] Tech spec template complete; story/FR IDs traced; uncited NFRs listed as gaps
- [ ] `artifacts/audit/<date>-generate-user-story-<task>.md` written
- [ ] Harness updated (phase-changing)

## Next command

> ✅ `/generate-user-story` complete.
> **Next command:** `/plan-governed-stories` with `@story_artifact` pointing at the pack.
