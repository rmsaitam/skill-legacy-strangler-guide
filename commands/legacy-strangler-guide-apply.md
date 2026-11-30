---
description: Applies one authorized Strangler stage after explicit approval, with parity checks and rollback ready.
argument-hint: "[STRANGLER-PLAN.md path | stage number]"
---

# Legacy Strangler Guide - Apply

Invoke the `legacy-strangler-guide` skill in Apply mode. Require an explicit `authorization` that names the exact stage and seam before making any change.

## Instructions

- Read `STRANGLER-PLAN.md` and confirm the user authorized the exact scope; a partial approval narrows the work to that stage only.
- Confirm the `Rollback Switch` and `Rollback Trigger & Action` are implemented and rehearsed before any canary or dual-write.
- Build the parity test first and apply the smallest incremental change that follows repository style and contracts.
- Work on one seam and one stage at a time; do not touch shared tables or decommission code outside the authorized stage.
- Do not use weakened tests, disabled alerts, `NOSONAR`, `@SuppressWarnings`, or CI bypasses.
- Run the repository's exact test, lint, typecheck, and coverage commands after each change.
- Stop on unexplained diffs, drift, duplicate side effects, or regressions and report evidence.
- After validation, run:

  ```bash
  python3 skills/legacy-strangler-guide/scripts/validate_plan.py STRANGLER-PLAN.md
  ```

- Report what changed, what was verified, and the exact rollback action.
