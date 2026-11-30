# Plan Contract

Use this reference during **Gate 4** when writing `STRANGLER-PLAN.md`. The validator enforces the headings, order, labels, status, and presence of all four rollout stages. The four stages document the intended rollout for the operator; the skill never executes them.

## Canonical template

````markdown
# Strangler Migration Plan

## 1. Executive Summary
* **Target Seam:** ...
* **Coupling Level:** Low / Medium / High
* **Status:** Proposed (No Traffic Shifted)

## 2. Seam Boundary
* **Inputs:** ...
* **Outputs:** ...
* **Side Effects:** ...
* **Shared Data Dependencies:** ...
* **Consumers / Readers / Writers:** ...

## 3. Interception Strategy
* **Mechanism:** ...
* **Anti-Corruption Layer:** ...
* **Rollback Switch:** ...

## 4. Incremental Rollout
* **Stage 1 - Shadow / Dark Launch:** ...
* **Stage 2 - Read Switch (Canary):** ...
* **Stage 3 - Write Switch (Dual-Write / CDC):** ...
* **Stage 4 - Decommission:** ...

## 5. Parity, Observability and Rollback
* **Parity Test Criteria:** ...
* **Observability:** ...
* **Rollback Trigger & Action:** ...
* **Stability Window:** ...
* **Validation Commands and Results:** ...

---

# Migration Data (Fill in below)

* **Stack / Technologies involved:** ...
* **Legacy component and evidence:** ...
* **New implementation and evidence:** ...
* **Shared tables / consumers:** ...
* **Untrusted inputs and secrets handling:** ...
````

## Field rules

| Field | Requirement |
| --- | --- |
| `Target Seam` | One route, endpoint, job, or module; name the exact boundary. |
| `Coupling Level` | Exactly `Low`, `Medium`, or `High`, followed by the evidence for that classification. |
| `Status` | Exactly `Proposed (No Traffic Shifted)`. Never claim authorization or cutover here. |
| `Inputs` / `Outputs` | Include payload fields, status codes, and auth context with `path:line` evidence. |
| `Side Effects` | List emails, webhooks, queues, files, caches, and how they are muted in shadow mode. |
| `Shared Data Dependencies` | Tables, columns, topics, flags, locks, and sequences; no destructive change without full consumer mapping. |
| `Consumers / Readers / Writers` | Every caller, DB reader, subscriber, and batch job. Unknown entries become explicit limitations. |
| `Mechanism` | Proxy, in-process branch by abstraction, feature flag, or ACL, with the reason it is least intrusive. |
| `Anti-Corruption Layer` | Translation and error normalization rules; legacy schema names never leak into new code. |
| `Rollback Switch` | Reversible flag, route, or config change that returns to legacy without redeployment. |
| Four stages | All four stages must be present even if a later stage is explicitly deferred. |
| `Parity Test Criteria` | Fields, status codes, latency, error rates, diff classes, and edge cases. |
| `Observability` | Concrete metrics, structured log fields, and alerts, not generic monitoring advice. |
| `Rollback Trigger & Action` | Measurable trigger plus the exact immediate action. |
| `Stability Window` | Duration and the evidence required before advancing or decommissioning. |
| `Validation Commands and Results` | Real commands and outputs from Gate 7; write "not yet run" before implementation. |
| Data fields | Record stack, evidence for legacy and new implementations, shared consumers, and secret handling. |

## Language and delivery

* Prose follows the language of the person invoking the skill.
* Every heading and label above stays literal in English.
* No extra headings, no extra sections, no placeholders, and no secrets.
* Use `~~~` fences inside the plan so the outer `` ```markdown `` delivery fence stays unique.
* Deliver the whole plan in one block, then ask the authorization question in a separate short message.

## Validation

Run:

```bash
python3 skills/legacy-strangler-guide/scripts/validate_plan.py STRANGLER-PLAN.md --strict
```

Fix every error and warning before delivery. `--json` is available for machine-readable output.
