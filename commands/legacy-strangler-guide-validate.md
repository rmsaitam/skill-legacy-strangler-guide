---
description: Validates a STRANGLER-PLAN.md artifact without editing code or shifting traffic.
argument-hint: "[STRANGLER-PLAN.md path]"
---

# Legacy Strangler Guide - Validate

Invoke the `legacy-strangler-guide` skill in Validate mode. Check the artifact only; do not change code, flags, data, or infrastructure.

## Instructions

- Resolve the plan path supplied by the user, defaulting to `STRANGLER-PLAN.md` at the repository root.
- Run:

  ```bash
  python3 skills/legacy-strangler-guide/scripts/validate_plan.py STRANGLER-PLAN.md --strict
  ```

- Use `--json` when a machine-readable result is needed.
- Report each error and warning with its line number and explain the fix without applying it.
- Confirm the four stages, the rollback fields, and the absence of secrets, placeholders, and approval language.
