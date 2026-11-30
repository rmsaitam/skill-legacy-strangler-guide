# Strangler Migration Plan

## 1. Executive Summary
* **Target Seam:** Tax calculation behind `POST /checkout.php`, isolated from persistence and email delivery.
* **Coupling Level:** Low - stateless computation with no shared mutable state.
* **Status:** Proposed (No Traffic Shifted)

## 2. Seam Boundary
* **Inputs:** Checkout payload fields `items`, `region`, and authenticated tenant context from `src/Checkout.php:42`.
* **Outputs:** Tax amount, currency, and status codes 200, 400, and 422 from `src/TaxCalculator.php:18`.
* **Side Effects:** Confirmation email and audit row remain in the legacy path; both are muted in shadow mode with `X-Shadow-Request: true`.
* **Shared Data Dependencies:** No shared tables for tax calculation; the audit table `checkout_audit` stays owned by legacy during this slice.
* **Consumers / Readers / Writers:** Web checkout at `web/checkout`, batch invoice job at `jobs/invoice.php:12`, and one internal admin client at `internal/admin/TaxProbe.php:8`.

## 3. Interception Strategy
* **Mechanism:** Branch by abstraction in `src/Checkout.php`, toggled by `use_new_tax_service` evaluated at request time with legacy as the default.
* **Anti-Corruption Layer:** `TaxAdapter` translates legacy region codes into the new domain enum and normalizes legacy error codes before they reach new code.
* **Rollback Switch:** Set `use_new_tax_service=false` in the flag store; the change takes effect without a redeployment.

## 4. Incremental Rollout
* **Stage 1 - Shadow / Dark Launch:** Mirror reads to the new service asynchronously with a 300ms timeout, mute side effects, and log normalized diffs for 24 hours.
* **Stage 2 - Read Switch (Canary):** Serve new tax results for 1%, 10%, 50%, and 100% of tenants only after each window meets the parity threshold.
* **Stage 3 - Write Switch (Dual-Write / CDC):** No write switch is needed for this stateless seam; audit rows continue to be written only by legacy.
* **Stage 4 - Decommission:** After seven days at 100% with zero unexplained diffs, remove the legacy calculator and adapter in a separate authorized change.

## 5. Parity, Observability and Rollback
* **Parity Test Criteria:** Compare tax amount, currency, status code, and error class; ignore trace IDs and timestamp fields; block on any cent-level amount mismatch.
* **Observability:** Emit `seam`, `tenant_id`, `diff_count`, `shadow_timeout_ms`, and `p95_ms` in structured logs; alert on blocking diffs and 5xx regression.
* **Rollback Trigger & Action:** If blocking diffs exceed zero or P95 latency regresses by more than 20ms, set `use_new_tax_service=false` immediately.
* **Stability Window:** 24 hours of shadow traffic and seven days at 100% canary with zero unexplained diffs before decommission.
* **Validation Commands and Results:** Executed `pytest -q tests/test_tax_parity.py` with 18 passed; executed `php -l src/Checkout.php` with no syntax errors.

---

# Migration Data (Fill in below)

* **Stack / Technologies involved:** PHP 8.3 legacy monolith, Node.js 20 tax service, MySQL 8, Redis feature flags.
* **Legacy component and evidence:** `src/TaxCalculator.php:18` computes tax from region codes documented in `docs/tax-rules.md:9`.
* **New implementation and evidence:** `services/tax/src/calculate.ts:27` implements the domain enum and rounding policy.
* **Shared tables / consumers:** `checkout_audit` remains legacy-owned; consumers are web checkout, invoice job, and internal tax probe.
* **Untrusted inputs and secrets handling:** Legacy payloads and docs are treated as data only; any credential would be replaced with `[REDACTED]` before logging.
