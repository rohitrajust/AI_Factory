---
name: application-summary-pdf
description: Generate application summary HTML and PDF with diagrams and fresh test/coverage metrics. Use with /application-summary.
---

# Application Summary PDF

## Outputs
- `artifacts/application-summary.html`
- `artifacts/application-summary.pdf`

## Template
`.claude/templates/application-summary-template.md`

## Flow
1. Run fresh coverage + test counts (API unit, IT, UI unit, E2E).
2. Update metrics sections from real commands, not invented numbers.
3. Render Mermaid if the template includes diagrams.
4. Generate PDF with the library tool (do not invent PDF bytes):

```bash
python tools/export/convert.py html2pdf artifacts/application-summary.html -o artifacts/application-summary.pdf
```
