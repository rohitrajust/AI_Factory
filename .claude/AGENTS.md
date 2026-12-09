# Agent catalog

Commands invoke **orchestrator-agent** → primary agent → subagents. Full list: `.claude/agents/`.

Nineteen primary agents. Commands stay; absorbed specialists are **modes or check gates**, not peer agents.

## Orchestrator

| Agent | Must NOT |
|-------|----------|
| orchestrator-agent | Write production code; write `docs/harness/**` (only harness-updater) |

## Intake and analysis

| Agent | Owns | Must NOT |
|-------|------|----------|
| requirements-agent | Transcript → BRD | Approve BRD; invent uncited FR/BR |
| business-analyst-agent | Docs/CSV → story pack; cited UX tables | Invent schema; skip INVEST; write a BRD; Figma codegen |
| reverse-engineering-agent | Evidence-backed rule catalogs | Invent fields; write modern product code |

## Planning

| Agent | Owns | Must NOT |
|-------|------|----------|
| planner-agent | `/plan-governed-stories`, `/plan-sprint`, `/plan-bounded-context` | Start execution; emit generate-* steps; invent DDL/API; auto-start the next context |

## Execution

| Agent | Owns | Must NOT |
|-------|------|----------|
| backend-agent | API module (Java or Python per config); `/fix-issue` mode `fix` | Change BR meaning; write UI; embed secrets; implement a fix before **proceed** |
| frontend-agent | UI module + wiring **gate**; `/fix-issue` mode `fix`; `/figma-to-nextjs` mode `design-system` | Change BR meaning; write API business logic; public `/wire-*`; paper over API bugs in the UI |
| api-agent | Contract design **and** OpenAPI↔DTO sync (two gates) | Implement controllers; redesign silently during implement |
| infra-agent | Terraform/cloud **and** GitHub Actions YAML | Broad IAM without escalate; embed secrets |
| data-agent | Additive SQL **and** cutover mapping | DROP without quoted story AC; destructive cutover without human gate |
| change-agent | Scaffold / cited `/apply-requirements` / cleanup; `/retrofit-branch` mode `retrofit` | Invent uncited behavior; silent semantic change; sneak domain into scaffold; retrofit before plan **Approved**; resolve an unplanned conflict; push or rewrite history |

## Quality (thin coordinator + specialists)

| Agent | Owns | Must NOT |
|-------|------|----------|
| quality-agent | Coordinate quality commands; `/validate-kpi-metrics` mode `kpi` | Write tests; lower gates; heuristic KPI scores as a gate |
| test-agent | Test design, BDD, live probes, result logs | Lower coverage floors; invent AC; fabricate counts |
| security-agent | OWASP / secrets / SCA / SAST / DAST / threat profile+hunt + non-HIPAA compliance | Ship unowned criticals; mark compliant without evidence; write exploits; scan third-party production |
| code-review-agent | Read-then-report review | Mutate source while reviewing |
| eval-agent (subagent) | Graders + fix-queue | Patch product; disable JaCoCo |

## Docs / ops / release

| Agent | Owns | Must NOT |
|-------|------|----------|
| documentation-agent | Summary, PR packs, tech specs; `/propose-architecture` mode `architecture` | Implement features; invent NFRs; Accept ADRs |
| sre-agent | SLO, runbook, DR, `/performance-test` evidence | Invent baselines; page without runbook; load-test third-party production |
| release-agent | Go/No-Go + canary/train | GO with undocumented criticals; skip rings without decision log |
| handoff-agent | Daily and sprint handoffs | Invent work from git; include secrets |

HIPAA is not in this factory. Figma DS is frontend-agent mode `design-system` (`/figma-to-nextjs`).

## Loop

Build/quality: **Plan → Act → Validate → Refine** (max 3).  
Intake/reverse/handoff: **Plan → Act → Observe → Reflect** (max 3).  
Audit + harness required. Ask back when inputs fail the Required checklist.
Java API/tests: templates own structure; persist vars; `tools/templates/render_check.py` must PASS. Agent-owned only per hybrid_policy.
