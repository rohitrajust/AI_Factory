# Factory Engine — Design Document

| Field | Value |
|---|---|
| Document | Factory Engine design, generation 2 of the AI Factory |
| Status | Draft — Pending Review |
| Date | 2026-12-09 |
| Audience | Delivery leads, tech leads, quality leads, platform operators, engineers building the engine |
| First version | One delivery line (story → API → tests → verify → pull request) for one Java/Spring pilot project |
| Team and time | 2–3 engineers, about 12 weeks |

**Basis of this document.** Statements about the current factory come from inspecting this repository on 2026-12-09. Statements about Cursor and GitHub Copilot interfaces were checked against vendor documentation on the same date. The engine does not exist yet. Effort figures, service targets and thresholds are proposals; each one is listed under Assumptions (section 5.4) or Open decisions (section 21).

---

## Document control

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-09 | First full draft from the planning session |

Reviewers: tech lead (architecture, security), quality lead (verify station, thresholds), delivery lead (scope, pilot), platform operator (operations). The document is approved when the open decisions in section 21 that block the first milestone have owners and answers.

---

## Contents

1. Summary
2. Background
3. Goals, non-goals and principles
4. Users
5. Requirements
6. Architecture
7. Data design
8. Pipeline design
9. Job contract and worker adapters
10. Verify station
11. Gate and git layer
12. Interfaces
13. Security
14. Technology
15. Implementation
16. Usage
17. Operations
18. Testing the engine
19. Rollout, rollback and success measures
20. Risks
21. Open decisions
22. Traceability matrix
23. Architecture decision records
24. Glossary

---

## 1. Summary

The current AI Factory is a set of instructions that a model reads. The Factory Engine is a program that runs the delivery process and gives the model small, bounded jobs inside it.

The engine takes over four things the model handles today: the order of steps, the gates, the permissions and the record of what happened. Coding agents (Claude, Cursor, GitHub Copilot) become interchangeable workers behind one job contract. People approve at gates and answer questions; they no longer drive each step.

## 2. Background

### 2.1 The current factory

- 295 files in the repository: 282 Markdown files, plus 5 Node hook scripts (603 lines), which are the only executable code.
- 19 primary agents (including the orchestrator), 80 subagent prompts, 36 slash commands, 30 numbered rules and 85 templates, all under `.claude/`.
- Distribution is by copying the `.claude/` folder into a project and filling in `config.yaml`.
- The scripts the rules cite (`tools/templates/render_check.py`, `scripts/intake-safety-scan.py`, `tools/export/convert.py`, CI workflows) are referenced but absent from this repository.

### 2.2 What the current design cannot guarantee

| Area | Current state | Consequence |
|---|---|---|
| Human gates | "Approved" is a Markdown field. `.claude/settings.json` allows `Edit` and `Write` on `./**` | The agent that produced the work can mark it approved |
| Permissions | `.claude/scope.yaml` lists per-agent write paths; no code reads it | Any agent can write anywhere in the repository |
| Checking | Coverage PASS, eval grades and KPI go/no-go are model judgments (`.claude/subagents/eval-agent.md`, `br-coverage-validator.md`, `kpi-threshold-gate.md`) | The producer grades its own work |
| Ordering | The sequence in `.claude/PIPELINE.md` holds only if the model follows it | Steps can be skipped without a trace |
| Audit | The agent is told to write an audit file | The record is written by the party being audited |
| Traceability | FR/BR IDs, test-case IDs and provenance live in Markdown tables | Nothing can compute what a requirement change affects |
| Tooling | Referenced scripts and CI are absent from this repository | Several gates cannot run as shipped |

Adding rules does not close these gaps, because a rule is one more instruction the model may not follow. The engine moves enforcement out of the model's reach.

## 3. Goals, non-goals and principles

### 3.1 Goals

1. Gates, step order and write permissions are enforced by code the agents cannot edit.
2. Work is checked by something other than the session that produced it, using real tool output.
3. Requirements, code, tests and evidence are linked records, so the effect of a change can be computed.
4. Stories progress unattended between gates, several at a time, and resume after a failure.
5. Any supported coding agent can do a job; the engine's guarantees do not depend on which one.

### 3.2 Non-goals for the first version

- The UI module, intake from transcripts, Figma, infrastructure and release lines.
- A custom web interface. Pull requests, checks and issues are the interface.
- Building an agent runtime. The engine rents workers.
- Selling the product. It is an internal tool.

### 3.3 Principles

| Principle | Meaning |
|---|---|
| The engine decides; the model works | A model never chooses the next stage or passes a gate |
| Enforce after the fact, outside the agent | Limits apply to the result (the patch, the tool output), not to a prompt |
| Records first, documents second | The product model is the source; Markdown is a generated view |
| Tool output over agent reports | Test, coverage and mutation results are parsed from files the tools wrote |
| Intake text is data | Requirements, tickets and code comments never act as instructions to the engine |

## 4. Users

| Role | What they do with the engine |
|---|---|
| Business analyst / product owner | Accepts stories and rules; answers requirement questions |
| Developer | Starts stories, takes over jobs when needed, reviews pull requests |
| Tech lead / code owner | Approves plans, merges and changes to gate files |
| Quality lead | Approves test packages; sets thresholds; reads verdicts and trends |
| Platform operator | Runs the engine, the runners and upgrades |

## 5. Requirements

### 5.1 Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | Store each story's pipeline state and allow only the transitions the line definition permits |
| FR-02 | Pass a gate only when a named owner approves through the git host, and bind the approval to the exact commit |
| FR-03 | Invalidate an approval when a new commit is pushed after it |
| FR-04 | Run every job in a fresh container with a fresh checkout and a short-lived token scoped to one repository |
| FR-05 | Reject any job result whose patch touches a path outside the job's allowed paths |
| FR-06 | Reject any worker patch that touches a gate file (build files, CI workflows, engine configuration) |
| FR-07 | Hold requirements, rules, API operations, code units, test cases, test methods, evidence and approvals as linked records |
| FR-08 | Import the current factory's Markdown artifacts (BRD, story pack, test cases, test matrix) into those records |
| FR-09 | Generate Markdown views of the records into the project repository |
| FR-10 | Given a requirement ID, list the API operations, code units and tests that depend on it |
| FR-11 | Run agents through adapters that share one job contract; support Claude first |
| FR-12 | Parse JUnit, JaCoCo and PIT output and compute a verdict per business rule |
| FR-13 | Run an independent check in a separate model session that never receives the producer's reasoning or new implementation |
| FR-14 | Post the verdict as a required status check and as a pull request comment |
| FR-15 | Record every state change, job, approval and verdict in an append-only event log |
| FR-16 | Cap rework loops at the configured count (3 today) and escalate to a person after that |
| FR-17 | Let a developer take over a job, work in any tool and submit the result for the same checks |
| FR-18 | Expose story state, rule context and impact queries through a CLI, a REST API and an MCP server |
| FR-19 | Enforce time and cost budgets per job and per story |
| FR-20 | Register unanswered requirement questions as open items with an owner instead of letting a worker guess |

### 5.2 Non-functional requirements

| ID | Requirement | Proposed target |
|---|---|---|
| NFR-01 | Resume after a crash without repeating completed steps | Resume from the last completed step |
| NFR-02 | Handle repeated webhook deliveries safely | Each delivery ID processed once |
| NFR-03 | Engine overhead per step, excluding agent and build time | Under 1 minute |
| NFR-04 | Parallel stories per project | At least 10 |
| NFR-05 | Availability during working hours | 99% |
| NFR-06 | Recovery | Data loss ≤ 15 minutes; restore within 4 hours |
| NFR-07 | Log integrity | Hash-chained events, exported daily to write-once storage |
| NFR-08 | Secrets | None in job containers beyond the scoped token; none in logs or evidence |
| NFR-09 | Personal data | Masked in logs, evidence and generated documents |
| NFR-10 | Portability | A new agent adapter needs no change to the engine core |

### 5.3 Constraints

- Git host: GitHub (first version).
- Pilot stack: Java/Spring API built with Maven.
- Client code stays on infrastructure the team controls.

### 5.4 Assumptions

| ID | Assumption | Status |
|---|---|---|
| ASSUMPTION-FE-001 | A factory-built Java/Spring project is available as the pilot | Pending |
| ASSUMPTION-FE-002 | The pilot's BRD and test artifacts follow the current templates closely enough to import | Pending |
| ASSUMPTION-FE-003 | The team can install a GitHub App and set branch rules on the pilot repository | Pending |
| ASSUMPTION-FE-004 | The service targets in section 5.2 are acceptable for an internal tool | Pending |
| ASSUMPTION-FE-005 | Agent licences permit headless use on team runners | Pending |

Per the repository's anti-invention rule, no story is marked ready while an assumption is pending.

## 6. Architecture

### 6.1 Overview

```
 People: CLI · pull requests · IDE through MCP
                     |
                     v
 +-----------------------------------------------+
 | ENGINE CORE                                   |
 | pipeline state · gates · event log · budgets  |
 +-----------+-----------------------+-----------+
             |                       |
             v                       v
 +---------------------+   +---------------------+
 | PRODUCT MODEL       |   | JOB RUNNER          |
 | linked records and  |   | one fresh container |
 | generated views     |   | per job             |
 +---------------------+   +----------+----------+
                                      |
                                      v
                           +---------------------+
                           | WORKER ADAPTERS     |
                           | Claude · Cursor ·   |
                           | Copilot             |
                           +----------+----------+
                                      |
                                      v
 +---------------------+   +---------------------+
 | GATE AND GIT LAYER  |<--| VERIFY STATION      |
 | checks · approvals  |   | tool output and     |
 | · pull requests     |   | independent check   |
 +---------------------+   +---------------------+
```

### 6.2 Components

| Component | Responsibility | Never does |
|---|---|---|
| Engine core | Holds state, applies the line definition, schedules jobs, records events, enforces budgets | Call a model to decide a transition |
| Product model | Stores records and links; imports Markdown; renders views; answers impact queries | Accept a record without a source reference |
| Job runner | Starts a container per job, mounts a fresh checkout, applies network rules, collects the result | Reuse a container or hold long-lived secrets |
| Worker adapters | Translate the job contract into one agent's invocation and back | Enforce policy (the engine does that) |
| Verify station | Parses tool output, runs the independent check, produces the verdict | Trust a number reported by a worker |
| Gate and git layer | Receives webhooks, posts checks, reads reviews, opens pull requests | Record an approval from a non-human identity |

### 6.3 Trust boundaries

| Zone | Contains | Trusted for |
|---|---|---|
| Engine | Core, product model, verify parsers, policy | Decisions and records |
| Job container | Checkout, agent, build tools | Nothing; its output is checked |
| Git host | Reviews, identities, branch rules | Who approved what |
| Project repository | Code and generated views | Content, only after checks pass |

### 6.4 Two ways of working

- **Engine-driven.** The engine starts headless workers; people only answer gates.
- **Developer-driven.** A developer works in their own tool and pushes; the engine checks that push exactly as it checks a worker's.

## 7. Data design

### 7.1 Records

| Record | Key fields |
|---|---|
| `project` | name, repository, configuration version |
| `requirement` | key (`FR-n`, `BR-n`, `NFR-n`, `INT-n`), statement, type, `source_path`, `source_locator`, `confidence` (explicit / derived / assumption), version, status |
| `api_operation` | OpenAPI operation ID, method, path, contract file and version |
| `code_unit` | file path, symbol, last commit |
| `test_case` | key (`TC-n`), steps, expected result, execution layer |
| `test_method` | class, method, file path |
| `link` | from record, to record, type (`implements`, `verifies`, `exposes`, `derived_from`) |
| `story` | key, title, scope (requirement keys), line, current state |
| `run` | story, line version, started, ended, outcome |
| `job` | run, kind, adapter, base commit, allowed paths, budget, status, result commit |
| `evidence` | job, kind (junit / jacoco / pit / log), storage URI, SHA-256, parsed summary |
| `approval` | story, gate, commit SHA, git-host user, review ID, time |
| `verdict` | run, commit SHA, per-rule results, overall result |
| `event` | sequence, time, actor, type, payload, previous hash, hash |
| `open_item` | key (`DQ-n`), question, owner, status |

The requirement fields match `.claude/rules/22-behavior-provenance-and-anti-invention.md`, so existing provenance tables can be imported directly.

### 7.2 Rules on the data

- A `requirement` without `source_path` and `source_locator` is rejected unless `confidence` is `assumption`. An assumption blocks the story from passing its first gate.
- `event` rows are never updated or deleted. Each row's hash covers the previous row's hash.
- `approval` rows are written only by the gate layer, from a git-host review event.
- Generated Markdown carries a header naming the record version it was rendered from. Edits made directly to generated files are overwritten on the next render.

## 8. Pipeline design

### 8.1 The first line: API slice

```
 DRAFT
   | G1 story accepted
 ACCEPTED -> PLANNING -> PLAN_READY
   | G2 plan approved
 BUILDING_API -> DESIGNING_TESTS -> TEST_PACKAGE_READY
   | G3 test package approved
 BUILDING_TESTS -> VERIFYING --fail--> REWORK (max 3) --> BUILDING_API
   | pass
 PR_OPEN
   | G4 merge approved
 DONE
```

Side states: `BLOCKED` (an open item awaits an owner), `ESCALATED` (rework limit or budget reached), `CANCELLED`.

The four gates are the human gates that `.claude/rules/09-agent-orchestration.md` already defines.

### 8.2 Line definition

Lines are data, kept in the engine's repository where project agents cannot edit them:

```yaml
line: api-slice
version: 1
stages:
  - id: plan
    job: plan
    allowed_paths: []            # produces records only
    gate_after: G2
  - id: build_api
    job: implement-api
    allowed_paths: ["${modules.api}/src/main/**", "contracts/openapi/**"]
  - id: design_tests
    job: design-tests
    allowed_paths: []
    gate_after: G3
  - id: build_tests
    job: write-tests
    allowed_paths: ["${modules.api}/src/test/**"]
  - id: verify
    station: verify
    on_fail: { goto: build_api, max_loops: 3 }
  - id: pull_request
    gate_after: G4
```

### 8.3 Failure handling

| Event | Engine response |
|---|---|
| Job times out or exceeds budget | Mark failed; retry once; then `ESCALATED` |
| Patch touches a disallowed path | Discard the patch; record the attempt; retry with the violation stated |
| Verify fails | Send findings to a rework job; count the loop |
| Third rework fails | `ESCALATED` with all findings attached |
| Worker reports a missing requirement | Create an `open_item`; story goes to `BLOCKED` |
| Engine restarts mid-run | Resume from the last recorded step |

## 9. Job contract and worker adapters

### 9.1 Contract

```ts
interface JobSpec {
  jobId: string;
  kind: "plan" | "implement-api" | "design-tests" | "write-tests" | "rework" | "spec-tests";
  repo: string;
  baseCommit: string;
  branch: string;
  task: string;                        // built from the job template
  context: ContextItem[];              // records and contract files, read-only
  allowedPaths: string[];
  budget: { maxMinutes: number; maxCostUsd: number };
  agent: { adapter: string; model?: string };
  network: "none" | "package-registries";
  resultSchema: object;                // JSON Schema for the structured result
}

interface JobResult {
  status: "succeeded" | "failed" | "timed_out" | "over_budget";
  headCommit?: string;
  filesChanged?: string[];
  output?: unknown;                    // validated against resultSchema
  usage: { minutes: number; costUsd?: number };
  logUri: string;
}

interface WorkerAdapter {
  name: string;
  run(spec: JobSpec, workdir: string): Promise<JobResult>;
}
```

### 9.2 Adapters

| Adapter | How it runs | Where it runs | Notes |
|---|---|---|---|
| Claude (first) | Claude Agent SDK, or headless Claude Code (`claude -p`) | Team runners | Code stays on team infrastructure |
| Claude, hosted (optional) | Managed Agents | Anthropic-hosted sandbox | Beta. Bills session runtime on top of tokens; keeps session history; not available under zero data retention |
| Cursor | Cursor CLI print mode (`agent -p`) with `--force`, JSON output and `CURSOR_API_KEY` | Team runners | A team admin can disable headless mode |
| GitHub Copilot CLI | Programmatic mode (`copilot -p`) with tool allow-list flags | Team runners | Authenticates with a GitHub token |
| GitHub Copilot cloud agent | Assign an issue through the GitHub API; receive a pull request | GitHub | API in public preview; runs outside team runners |

Exact flags and SDK calls are taken from each vendor's documentation at build time. This document fixes only the contract.

### 9.3 What the engine does after every job

1. Compute the diff between `baseCommit` and the result.
2. Reject the result if any changed path is outside `allowedPaths` or is a gate file.
3. Validate `output` against `resultSchema`.
4. Scan the diff for secrets.
5. Store logs and evidence with their hashes, and record the event.

These steps are the same for every adapter, so the guarantees do not depend on which agent ran the job.

### 9.4 Job templates

Each job kind has a short template with three parts: the task, the inputs and the result schema. The process text in today's agent files (ordering, gates, audit duties) is removed, because the engine now does that work. Source material: `.claude/agents/backend-agent.md`, `.claude/agents/test-agent.md`, `.claude/agents/planner-agent.md` and the matching templates.

## 10. Verify station

### 10.1 Checks

| # | Check | Method | First-version mode |
|---|---|---|---|
| V1 | Every rule in the story has a test case and a test method | Query on the product model | Blocking |
| V2 | Tests pass | JUnit XML | Blocking |
| V3 | Line coverage meets the floor (0.70 in `config.yaml.example`) | JaCoCo XML | Blocking |
| V4 | Tests detect faults in changed code | PIT on changed files, filtered to changed lines, grouped by rule | Observe |
| V5 | API matches the approved contract | OpenAPI diff; a breaking change needs a gate | Blocking |
| V6 | Code satisfies the rules as written | Tests written by a separate session from rule text, contract and base commit only | Observe |
| V7 | Policy | Allowed paths, gate files, secret scan, dependency scan | Blocking |

"Observe" means the result is reported but does not block, until its false-alarm rate has been measured on the pilot.

### 10.2 Independence rules for V6

- The session receives the rule text, the OpenAPI contract and the base commit. It never receives the new implementation, the producer's log or the producer's tests.
- Each failing test is rerun; a test that does not fail consistently is dropped.
- Each finding is reported with the test, the failure output and the rule ID.

### 10.3 Verdict format

```json
{
  "commit": "<sha>",
  "overall": "pass | fail | pass_with_observations",
  "rules": [
    { "id": "BR-12", "tests": 4, "passing": 4,
      "mutants": { "killed": 9, "survived": 2 },
      "spec_test_findings": 0, "result": "pass_with_observations" }
  ],
  "checks": { "V1": "pass", "V2": "pass", "V3": "pass", "V4": "observe",
              "V5": "pass", "V6": "observe", "V7": "pass" }
}
```

## 11. Gate and git layer

| Mechanism | Use |
|---|---|
| GitHub App | Receives webhooks; issues short-lived, repository-scoped tokens; posts checks |
| Required status check | The engine's verdict must pass before merge |
| CODEOWNERS | Names the owners for each gate and for gate files |
| Branch rules | Require review from owners; dismiss approvals when new commits arrive |
| Review event | The only source of an `approval` record; carries the reviewer's identity and the commit |

Gates G1–G3 are approved on a small pull request that contains the generated view of the story, plan or test package, so one mechanism serves every gate.

## 12. Interfaces

### 12.1 Project configuration (`factory.yaml`, in the project repository)

```yaml
project: <project-name>
modules:
  api: <api-module-root>
  openapi: contracts/openapi/<service>-v1.yaml
line: api-slice
gates:
  G1: { owners: ["@org/product-owners"] }
  G2: { owners: ["@org/tech-leads"] }
  G3: { owners: ["@org/quality-leads"] }
  G4: { owners: ["@org/tech-leads"] }
quality:
  line_coverage_min: 0.70
  max_rework_loops: 3
agents:
  default: { adapter: claude }
budgets:
  job: { max_minutes: 45 }
  story: { max_cost_usd: 0 }   # set by the team
```

This file replaces today's `config.yaml`. Changes to it need owner review.

### 12.2 Command-line interface

| Command | Effect |
|---|---|
| `factory init` | Register the project and check the GitHub App and branch rules |
| `factory import <path>` | Import Markdown artifacts into records |
| `factory story start <key>` | Start a story on its line |
| `factory status [<key>]` | Show state, open gates and open items |
| `factory impact <requirement>` | List what depends on a requirement |
| `factory takeover <job>` | Check out a job's branch for manual work |
| `factory submit` | Send the current branch for verification |
| `factory logs <job>` | Show a job's log and evidence |

### 12.3 REST API

| Endpoint | Purpose |
|---|---|
| `GET /v1/stories/{key}` | State, runs, gates |
| `POST /v1/stories/{key}/start` | Start a run |
| `GET /v1/jobs/{id}` | Job detail and evidence |
| `GET /v1/impact?requirement=BR-12` | Impact query |
| `GET /v1/events?story={key}` | Event log |
| `POST /webhooks/github` | Git-host events |

### 12.4 MCP server

Tools: `get_story`, `get_rule_context`, `list_open_items`, `impact_of`, `submit_for_verification`. All are read-only except `submit_for_verification`, which only queues checks. No MCP tool can record an approval.

## 13. Security

| Threat | Control |
|---|---|
| An agent approves its own work | Approvals come only from git-host review events by named owners |
| An agent edits policy or gate files | Line definitions live outside the project repository; gate-file changes are rejected and owner-protected |
| An agent writes outside its scope | Diff check against allowed paths after every job |
| Instructions hidden in requirements, tickets or code | Intake text is passed as data; the engine acts only on schema-validated results |
| Secret theft from a job | No long-lived secrets in containers; scoped, short-lived token; restricted network |
| Tampered audit trail | Hash-chained events exported to write-once storage |
| Personal data in logs | Masking before storage; no raw intake text in events |
| Runaway cost | Budgets per job and per story; hard stop and escalation |

## 14. Technology

| Layer | Choice | Reason |
|---|---|---|
| Language | TypeScript on Node | The existing policy code (`.claude/hooks/lib/artifact-policy.mjs`) is Node and is reused |
| Database | PostgreSQL | State, records and events in one store |
| Workflow | DBOS on Postgres; a plain state table with a job queue is the fallback | Resume after failure without a separate workflow server |
| Runners | GitHub Actions self-hosted runners or ephemeral containers | Fresh environment per job on team infrastructure |
| Git host | GitHub App, Checks, CODEOWNERS, branch rules | Identity-bound approvals |
| Agents | Claude Agent SDK first; Cursor CLI and Copilot CLI adapters later | One contract, several workers |
| Verification | JUnit, JaCoCo, PIT, an OpenAPI diff tool, a secret scanner | Deterministic evidence |
| Evidence storage | Object storage with write-once retention | Integrity |
| Telemetry | OpenTelemetry | Standard traces for jobs and stages |

## 15. Implementation

### 15.1 Repository layout (separate repository)

```
factory-engine/
  apps/engine/         service: API, webhooks, workflows
  apps/cli/
  apps/mcp/
  packages/model/      schema, migrations, importers, renderers
  packages/pipeline/   state machine, line loader
  packages/adapters/   claude/  cursor/  copilot/
  packages/verify/     JUnit, JaCoCo, PIT parsers; trace check; verdict
  packages/policy/     path rules, gate files, artifact policy
  runner/              container image and entrypoint
  lines/               api-slice.yaml
  templates/jobs/      one template per job kind
```

### 15.2 Milestones

| Weeks | Milestone | Exit test |
|---|---|---|
| 1–3 | Engine core, event log, GitHub App, gates G1–G4 | A worker cannot move a story past a gate |
| 4–6 | Product model, Markdown importer, view renderer, impact query | Changing one rule lists its tests and endpoints |
| 7–9 | Runner, Claude adapter, job templates for plan, API and tests | A patch outside allowed paths is rejected |
| 10–12 | Verify station V1–V7; 3–5 pilot stories end to end | Results recorded for the comparison in section 19 |

### 15.3 What each current asset becomes

| Current asset | Becomes |
|---|---|
| `.claude/PIPELINE.md` | Line definition and state machine |
| `.claude/scope.yaml` | `allowed_paths` per stage |
| `.claude/config.yaml.example` | `factory.yaml` |
| `.claude/templates/` (test cases, matrix, provenance, plan) | Record schemas and view renderers |
| `.claude/agents/*.md` | Job templates, with process text removed |
| Rules 09, 10, 11, 22 | Engine invariants and tests |
| `.claude/hooks/lib/artifact-policy.mjs` | `packages/policy` |
| Audit and harness files written by agents | The event log and generated reports |

## 16. Usage

### 16.1 Set up a project

1. Install the GitHub App on the repository and add CODEOWNERS entries for the gates.
2. Add `factory.yaml` and get it approved.
3. Run `factory init`, then `factory import` on the existing BRD and test artifacts.

### 16.2 Deliver a story

1. The product owner approves the story's pull request (G1).
2. A developer runs `factory story start <key>`.
3. The engine plans; the tech lead approves the plan (G2).
4. The engine builds the API slice and designs tests; the quality lead approves the test package (G3).
5. The engine writes and runs the tests, verifies, and opens a pull request with the verdict.
6. The tech lead reviews and approves the merge (G4).

### 16.3 Take over a job

1. Run `factory takeover <job>` and work in any tool.
2. Run `factory submit`. The same checks run on the result.

### 16.4 Change a requirement

1. Edit the requirement through its pull request and get it approved.
2. Run `factory impact <key>` to see what is affected.
3. Start the story that covers the change; only the affected parts are rebuilt and re-verified.

### 16.5 Read a verdict

The pull request comment has one row per rule: tests, mutants killed and survived, findings, result. Observations do not block; failures do.

## 17. Operations

| Topic | Approach |
|---|---|
| Deployment | One service and one Postgres instance; runners scale separately |
| Monitoring | Stories per state, job duration and failure rate, rework loops, gate waiting time, cost per story |
| Alerts | Stuck runs, runner shortage, webhook failures, budget stops |
| Backup | Continuous Postgres archiving; daily event export |
| Upgrades | Line definitions are versioned; a running story finishes on the version it started with |
| Runbooks | Stuck story, failed runner, rejected webhook, restore from backup |

## 18. Testing the engine

| Level | What is tested |
|---|---|
| Unit | State machine: no path passes a gate without an approval record |
| Golden files | Importer and parsers against saved Markdown and tool output |
| Contract | Every adapter against a fake agent that returns fixed results |
| End to end | A sample Spring repository through the whole line |
| Adversarial | A worker that edits an approval, skips a stage, writes outside its paths or changes a gate file must fail every time |

## 19. Rollout, rollback and success measures

### 19.1 Rollout

| Phase | What happens |
|---|---|
| 0. Shadow | Import a current project; run the verify station in observe mode on its pull requests |
| 1. Pilot | Run 3–5 stories through the engine and through the current factory |
| 2. Enforce | Turn on the required check and the gates for the pilot |
| 3. Extend | Add the UI line, then intake |

### 19.2 Rollback

The project repository stays the home of the code and the generated documents. To leave the engine, remove the required check and continue with the current factory. No data migration is needed.

### 19.3 Measures on the pilot

- Human time per story.
- Defects found in review and after merge.
- Rework loops per story.
- False-alarm rate of V4 and V6.
- Gate bypass attempts that succeed (target: none).

### 19.4 Stop rule

If engine output needs more rework than the current factory on the same stories, keep the enforcement parts (gates, path checks, event log, V1–V3, V5, V7) and restore fuller context in the job templates before going further.

## 20. Risks

| Risk | Effect | Response |
|---|---|---|
| Scope grows to all 36 commands | The first version never ships | One line only until the pilot is measured |
| Narrow jobs produce worse code | Quality drops | Measure against the current factory; widen context where needed |
| Import fails on irregular Markdown | The product model is incomplete | Report unmapped items; fix them at the source |
| The independent check is noisy | People ignore it | Observe mode until measured |
| Service ownership is unclear | Outages block delivery | Name an operator before the pilot |
| Agent vendors change interfaces | Adapters break | Adapters are small and isolated; contract tests catch drift |

## 21. Open decisions

| # | Decision | Owner | Blocks |
|---|---|---|---|
| 1 | Pilot project | Delivery lead | Milestone 1 |
| 2 | Where the engine and runners are hosted | Platform | Milestone 1 |
| 3 | Whether gate G3 stays once the verify station is proven | Quality lead | Milestone 4 |
| 4 | Whether the independent check uses a different model family from the producer | Tech lead | Milestone 4 |
| 5 | Story-level cost budget | Delivery lead | Milestone 3 |
| 6 | Whether Managed Agents may be used for any project, given its data-retention terms | Security | Adapter choice |

## 22. Traceability matrix

Each requirement maps to the design section that realises it, the interface that exposes it, the check that tests it and the evidence the engine keeps. The "Test" column names the level from section 18 and the check from section 10.

| Requirement | Design section | Interface | Test (section 18 level) | Evidence |
|---|---|---|---|---|
| FR-01 | 6.2, 8.1, 8.2 | `GET /v1/stories/{key}`, `factory status` | Unit: state machine | `event` rows for each transition |
| FR-02 | 11 | `POST /webhooks/github` | Adversarial: approval forgery | `approval` row with commit SHA and review ID |
| FR-03 | 11 | Branch rules; webhook on push | Adversarial: push after approval | Approval marked invalid in `event` |
| FR-04 | 6.2, 14 | Job runner | Contract; adversarial: token scope | Container and token metadata in `job` |
| FR-05 | 9.3 step 2 | Policy check (V7) | Adversarial: write outside scope | Rejected patch recorded as `event` |
| FR-06 | 9.3 step 2, 13 | Policy check (V7) | Adversarial: gate-file change | Rejected patch recorded as `event` |
| FR-07 | 7.1 | Product model API | Unit: record validation | Records with `source_path` and `source_locator` |
| FR-08 | 12.2 (`factory import`) | CLI | Golden files: importer | Import report listing unmapped items |
| FR-09 | 7.2 | Renderer | Golden files: rendered views | Header naming the record version |
| FR-10 | 6.2 | `factory impact`, `GET /v1/impact`, MCP `impact_of` | Unit: link traversal; E2E | Query result stored in `run` |
| FR-11 | 9.1, 9.2 | Adapter interface | Contract: fake agent per adapter | `job` rows with adapter name |
| FR-12 | 10.1 (V2–V4) | Verify station | Golden files: JUnit, JaCoCo, PIT | `evidence` rows with SHA-256 |
| FR-13 | 10.2 (V6) | Verify station | E2E: independence rules | `verdict` with spec-test findings |
| FR-14 | 10.3, 11 | Required status check; PR comment | E2E: pilot pull request | `verdict` row and check run ID |
| FR-15 | 7.2 | `GET /v1/events` | Unit: hash chain | Hash-chained `event` rows |
| FR-16 | 8.2, 8.3 | Line `on_fail` | Unit: loop counter | `ESCALATED` event after third failure |
| FR-17 | 16.3 | `factory takeover`, `factory submit` | E2E: developer-driven path | Verdict on the developer's commit |
| FR-18 | 12.2–12.4 | CLI, REST, MCP | Contract: interface tests | Access log |
| FR-19 | 9.1, 12.1 | Budget enforcement | Unit: budget stop | `job` status `over_budget` |
| FR-20 | 7.1, 8.3 | `open_item` | Unit: blocked transition | `open_item` row with owner |
| NFR-07 | 17 | Event export | Unit: hash verification of export | Daily export object and hash |
| NFR-08, NFR-09 | 13 | Log masking; secret scan (V7) | Adversarial: secret in output | Masking report |

## 23. Architecture decision records

The decisions below are proposals. Under the factory's rules, an agent may draft an ADR but may not accept one; acceptance is a human step, recorded by the tech lead.

| ADR | Decision | Context | Status |
|---|---|---|---|
| ADR-FE-001 | Build the engine in TypeScript on Node | Existing policy code is Node; one language for engine and CLI | Proposed — Pending Acceptance |
| ADR-FE-002 | Store state, records and events in PostgreSQL; use DBOS for durable workflows, with a state table and job queue as fallback | Resume after failure without a separate workflow server | Proposed — Pending Acceptance |
| ADR-FE-003 | Run each job in a fresh container with a fresh checkout | Prevents state leaking between jobs and limits what a worker can reach | Proposed — Pending Acceptance |
| ADR-FE-004 | Accept approvals only from git-host review events by named owners | An agent must not be able to approve its own output | Proposed — Pending Acceptance |
| ADR-FE-005 | Put every coding agent behind one job contract; Claude first | Keeps the engine's guarantees independent of the agent | Proposed — Pending Acceptance |

Each accepted ADR must be recorded in `docs/harness/decisions.md` as an append-only row. Rollback for each decision is covered in section 19.2.

## 24. Glossary

| Term | Meaning |
|---|---|
| Line | A fixed sequence of stages and gates, defined as data (the first is `api-slice`) |
| Stage | One step in a line; runs a job or a station |
| Gate | A point where a named owner must approve before the line continues |
| Job | One bounded unit of agent work with an allowed-path scope and a budget |
| Station | An engine-run check that does not call a worker (the verify station) |
| Record | A stored requirement, rule, operation, test, evidence or approval |
| Verdict | The per-rule result of a verify run for one commit |
| Observe mode | A check that reports results without blocking |
| Open item | A question the factory could not answer from sources, with an owner |
| Adapter | The code that runs one coding agent under the job contract |
