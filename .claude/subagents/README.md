# Subagents

Flat catalog: one `*.md` per specialist (plus this README). Bounded tasks. Return subagent-io-template.md with confidence. Parent rejects below-gate output.

FE↔BE wiring is **not** a subagent and **not** a peer agent — it is a required check gate of `frontend-agent` inside `/implement-ui`.

## Expand / quality

- `test-intake-normalizer` — untrusted intake scan + manifest
- `automation-companion-author` — case bodies (`docs/test-cases.md`); not scripts
- `tc-traceability-mapper` — `docs/test-matrix.md`
- `tc-completeness-validator`, `tc-step-quality-validator` — companion quality
- `br-coverage-validator` — only writer of `docs/test-cases-br-coverage.md`

UAT catalog authoring is **not** on the default expand path.

## Run-tests

- `spring-test-generator`, `playwright-codegen` — scripts after package Approved
- `api-test-runner`, `ui-test-runner`, `coverage-analyzer`
- `e2e-defect-analyzer` (single pass), `playwright-self-healer` (OODA inner loop; suggestions only)

## Run-eval

- `eval-agent` (`/run-eval`; inner `/close-eval-gaps`)
