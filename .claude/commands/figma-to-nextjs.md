---
description: Figma Design System **file URL** (`node-id` required) → Next
argument-hint: "$ARGUMENTS"
model: sonnet
---
Arguments: $ARGUMENTS

# /figma-to-nextjs

## Objective
Figma Design System **file URL** (`node-id` required) → Next.js + MUI theme/components with a validation loop. Not a requirements author. Not screenshot ingest.

## Distinct from
| Input | Command |
|-------|---------|
| Figma DS file URL with node-id | **this command** |
| Screen mockup / screenshot / Figma node image | `/ingest-figma-sketch` |
| Whiteboard / process flowchart | whiteboard skill |

## Runtime Inputs

### Required
- `figma_url` with `node-id`
- `project_name`

### Optional
- `governed_plan`

## Use Agents
orchestrator-agent → frontend-agent (mode `design-system`)

## Delegate to Subagents
figma-design-extractor → theme-builder → mui-component-generator → page-assembler → project-validator → refinement-agent

## Enforce Rules
- `.claude/rules/25-figma-to-nextjs-mui.md`
- `.claude/rules/04-frontend-nextjs.md`
- `.claude/rules/10-audit-trail.md`
- `.claude/rules/22-behavior-provenance-and-anti-invention.md`

## Use Templates
`plan-act-validate-refine-loop.md`, `figma-design-system-spec-template.md`, `figma-component-spec-template.md`, `figma-validation-report-template.md`

## Use Skills
`.claude/skills/figma-design-system/SKILL.md`

## Execution Policy
Plan → Act → Validate → Refine (max 3). Use `plan-act-validate-refine-loop.md`.
Act (ordered substeps, not a separate loop): Extract → Theme → Generate → Assemble.
Validate: `tsc` must pass; run `tools/figma/validate.py --root <project>` (not heuristic agent scoring). Score ≥ 7.0 and zero criticals, or escalate.
Refine from validator findings; increment iteration.

## Command-Specific Hardening
- If the URL lacks `node-id`, or the file is a screen mockup, register Open DQ and route mockups to `/ingest-figma-sketch`. Do not STOP for a clarification round except human gates. Still refuse when Required `figma_url` / `project_name` is absent.
- Do not copy a reference app. No raw CSS beyond globals. Typed props.
- Run `tools/figma/validate.py --root <project>` (not heuristic agent scoring).

## Clarification Protocol
After resolve-before-ask, register remaining gaps as Open DQ with owner when `figma_url` lacks `node-id`, `project_name` is missing, or the file is a screen mockup (then `/ingest-figma-sketch`). Do not invent tokens or components. Do not STOP for a clarification round except human gates. Still refuse when Required inputs are absent.

## Definition of Done
- [ ] Theme + atomic components + pages
- [ ] `validator/results` JSON
- [ ] No raw CSS beyond globals; typed props
- [ ] tsc pass; score ≥ 7 or escalated
- [ ] `artifacts/audit/<date>-figma-to-nextjs-<task>.md` written

## Next command

> ✅ `/figma-to-nextjs` complete.
> **Next command:** `/implement-ui` to wire the DS into the product app — or stop if this run created a standalone DS project.
