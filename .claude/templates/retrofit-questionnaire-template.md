# Retrofit Questionnaire — {{SLUG}}

> Phase 1 of `/retrofit-branch`. Pre-fill every answer the checkouts already give and cite its source; ask the human only the rows left empty. Do not store secrets.

| Field | Value |
|-------|-------|
| **Date** | {{YYYY-MM-DD}} |
| **Operator** | {{name or role}} |
| **Agent** | change-agent (mode retrofit) |
| **Source checkout** | {{path}} @ {{branch}} ({{short SHA}}) |
| **Target checkout** | {{path}} @ {{branch}} ({{short SHA}}) |
| **Merge-base** | {{short SHA or none}} |
| **Inputs scanned** | {{git history, config.yaml, invocation}} |
| **Status** | Open / Answered |

**Blocking** = the plan cannot be written without the answer.

## Direction and identity

| # | Question | Blocking | Answer | Source if pre-filled |
|---|----------|----------|--------|----------------------|
| 1 | Which checkout has the changes (source) and which receives them (target)? | yes | | |
| 2 | Are the checked-out refs the ones to use, or a different branch, tag, or commit? | yes | | |
| 3 | The checkouts share no history. Which commit or tag is the common base, or should every differing file be treated as an overlap? | yes (only when no merge-base) | | |

## Scope

| # | Question | Blocking | Answer | Source if pre-filled |
|---|----------|----------|--------|----------------------|
| 4 | Carry every source change since the branches diverged, a commit range, or named features only? | yes | | |
| 5 | Which paths are product code (API, UI, contract)? | yes (only when `config.yaml` is absent) | | |
| 6 | The source also changed these out-of-scope paths; they will not be carried. Acknowledge, or name any that must be. | yes (only when any exist) | | |

## Target customizations and precedence

| # | Question | Blocking | Answer | Source if pre-filled |
|---|----------|----------|--------|----------------------|
| 7 | Which target-only behavior must survive unchanged? | no | | |
| 8 | When both sides changed the same behavior and neither is clearly newer, which side wins by default? | yes (only when overlaps exist) | | |
| 9 | {{One row per overlap whose intent cannot be read from the code — state both behaviors and ask which is wanted}} | yes | | |

## Migrations, contract, dependencies

| # | Question | Blocking | Answer | Source if pre-filled |
|---|----------|----------|--------|----------------------|
| 10 | Are any source or target migrations already applied in a shared environment? | yes (only when migrations overlap) | | |
| 11 | Is a breaking API or schema change acceptable on the target? | yes (only when one is detected) | | |
| 12 | When dependency versions differ, which side's versions win? | yes (only when manifests overlap) | | |

## Validation and landing

| # | Question | Blocking | Answer | Source if pre-filled |
|---|----------|----------|--------|----------------------|
| 13 | Which commands build and test the target, and is the environment they need available? | yes | | |
| 14 | Commit shape: one merge commit, preserved source commits, or left staged for you to commit? | yes | | |

## Unresolved after Q&A

| DQ ID | Item | Owner | Blocking |
|-------|------|-------|----------|
| DQ- | | | yes/no |

**Governance:** answers are human decisions — do not infer an unanswered row. A blocking row left open stops the command before the plan.

**Output path:** `artifacts/retrofit/{{YYYY-MM-DD}}-{{slug}}-questionnaire-log.md`
