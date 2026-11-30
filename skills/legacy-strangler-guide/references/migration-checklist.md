# Strangler Migration Readiness Checklist

Copy and fill out this checklist for each extracted seam. Every item needs evidence, not an assumption. The checklist documents readiness for the operator; the skill records evidence and handoff steps in the plan but never executes shadow traffic, cutover, or decommission.

## Pre-flight

- [ ] Seam boundary defines inputs, outputs, side effects, and shared data with real citations.
- [ ] Coupling level is `Low`, `Medium`, or `High` and the first slice is the lowest safe seam.
- [ ] All upstream callers, DB readers, topic subscribers, and batch jobs are identified.
- [ ] Exact test, lint, typecheck, and coverage commands are recorded from repository configuration.
- [ ] No shared table, column, topic, or contract will be dropped or renamed in this slice.
- [ ] Rollback switch is documented and its code path is tested; the operator rehearses it in staging without a redeployment.
- [ ] Secrets and personal data are redacted with `[REDACTED]`; any pasted token was rotated.

## Shadow phase (operator handoff)

- [ ] Shadow traffic mirrors reads without blocking the user response.
- [ ] External side effects are muted and verified with executed checks.
- [ ] Diff normalization rules are documented and applied before comparison.
- [ ] Blocking diffs are zero or fully explained with evidence.
- [ ] Diff logs contain no secrets or personal data.

## Cutover phase (operator handoff)

- [ ] Canary steps are 1%, 10%, 50%, and 100%, with an explicit hold criterion for each.
- [ ] P95 latency and 5xx rate are equal to or better than the legacy baseline.
- [ ] Dual-write or CDC lag is within the documented bound and reconciliation shows zero unexplained drift.
- [ ] Metrics, structured logs, and alerts name the seam and the rollback action.
- [ ] On-call runbook contains the exact rollback command, trigger, and owner.
- [ ] Authorization for this exact stage was explicit and is recorded in the plan.

## Decommission phase (operator handoff)

- [ ] Zero legacy traffic is confirmed for the full stability window.
- [ ] All legacy consumers and readers are confirmed retired or migrated.
- [ ] Dead routes, flags, adapters, and sync jobs are removed by the operator in a separate change.
- [ ] Database cleanup is a separate, operator-authorized change after consumers are gone.
- [ ] `STRANGLER-PLAN.md` was updated with final validation results and passed the validator again.
