---
description: Terraform / cloud infra defaults
paths:
  - "**/*.tf"
---

# Infra

- Modules, pinned providers, least-privilege IAM.
- Secrets by reference name only — never plaintext in Terraform or workflow YAML.
- Rollback and promotion path documented with every change.
