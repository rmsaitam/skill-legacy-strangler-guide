---
description: Applies authorized application-code changes for one Strangler slice; never touches traffic, flags, data, or infrastructure.
argument-hint: "[STRANGLER-PLAN.md path | stage number]"
---

# Legacy Strangler Guide - Apply

Invoke the `legacy-strangler-guide` skill in Apply mode. Require an explicit `authorization` that names the exact slice and seam before editing any code.

## Instructions

- Read `STRANGLER-PLAN.md` and confirm the user authorized the exact code scope; a partial approval narrows the work to that slice only.
- Edit application code, tests, and documentation in the repository only. Never change traffic routing, feature-flag values, proxy or gateway configuration, shared data, database schema or rows, queues, deployment manifests, or infrastructure.
- Treat `Rollback Switch` and `Rollback Trigger & Action` as operator handoffs: confirm they are documented and their code path is tested, but do not operate the switch.
- Build the parity test first and apply the smallest incremental change that follows repository style and contracts.
- Work on one seam and one authorized code slice at a time; do not touch shared tables or decommission code.
- Do not use weakened tests, disabled alerts, `NOSONAR`, `@SuppressWarnings`, or CI bypasses.
- Run the repository's exact test, lint, typecheck, and coverage commands after each change.
- Stop on unexplained diffs, drift, duplicate side effects, or regressions and report evidence.
- After validation, run:

  ```bash
  python3 skills/legacy-strangler-guide/scripts/validate_plan.py STRANGLER-PLAN.md
  ```

- Report what changed, what was verified, and the exact rollback action for the operator. Do not perform any operational step.
