# Parity Testing & Shadow Traffic Reference

Use this reference during **Gate 4** and **Gate 7** to prove behavioral equivalence before and during an operator-run rollout. The rules describe test code and plan content; the skill never shifts traffic, writes production data, or operates a flag.

## 1. Shadow traffic rules

* **Fire-and-forget:** Never block the user response waiting for the shadow call.
* **Timeout budget:** Use a strict timeout such as `<= 500ms` so slow new code cannot exhaust legacy connection pools.
* **Side-effect isolation:** Disable emails, charges, webhooks, queue writes, and file writes with an explicit header such as `X-Shadow-Request: true` plus a service-level guard.
* **One-way mirror:** Return the legacy response to the user and discard the new response after diffing.
* **Evidence:** Record request count, diff count, diff categories, and timeout count from executed checks.

## 2. Diff comparison rules

| Class | Examples | Action |
| --- | --- | --- |
| Ignore | Timestamps, generated UUIDs, trace IDs, unordered arrays with a documented contract | Normalize before diffing and record the normalization rule. |
| Warn | Extra fields in the new payload, minor float formatting, harmless header additions | Require an explicit explanation before advancing the canary. |
| Fail | Missing fields, status-code mismatch, different business totals, null versus empty array, auth or authorization change | Block the rollout and roll back to legacy. |

## 3. Dual-write consistency (operator-run)

1. The plan describes an idempotent, replayable path that writes to the legacy store and the new store; the operator runs it.
2. The plan records asynchronous reconciliation every 5 to 15 minutes comparing record counts and checksums of critical fields.
3. The plan names alerts on drift, replication lag, and reconciliation failures with structured fields such as `seam`, `tenant_id`, `lag_ms`, and `drift_count`.
4. Zero unexplained drift over the planned stability window is required before the operator stops writes to the legacy table.
5. The plan never deletes or renames a legacy table before every reader and writer is confirmed migrated; removal is a separate operator change.

## 4. Redaction in parity artifacts

* Diff logs must never contain raw tokens, passwords, session cookies, JWTs, personal data, or customer data.
* Replace sensitive values with `[REDACTED]` before logging or storing a diff.
* If a live secret appears in a diff log, rotate it and treat the exposure as a rollout-blocking incident.

## 5. Rollback triggers

Define exact, measurable triggers before the first canary:

* blocking diff rate above the agreed threshold;
* P95 latency worse than the legacy baseline by the agreed margin;
* 5xx rate above the legacy baseline;
* dual-write lag or drift above the agreed bound;
* any duplicate external side effect.

The plan's rollback action must be documented as a single flag, route, or config change that returns 100% to legacy without a redeployment; the operator executes it.
