---
name: playwright-e2e
description: Run and author Playwright E2E tests for the UI module. Use when adding journey tests or debugging E2E failures.
---

# Playwright E2E

## Run
Use `evals.test_commands.e2e` from config, typically:

```bash
cd <ui-module-root>
npm run test:e2e
```

Prefer `channel: 'chrome'` on corporate networks where browser download is blocked.

## Authoring
Delegate scenario shape to `e2e-scenario-writer`. Mirror API auth/context headers from existing ITs. Do not invent journeys not in the BRD/story pack.

## Subagent
`.claude/subagents/e2e-scenario-writer.md`
