# Interception & Anti-Corruption Patterns

Use this reference during **Gate 4** to select the least intrusive routing and isolation mechanism.

These are documentation templates. The skill records the chosen mechanism in `STRANGLER-PLAN.md` and, after authorization, may add the in-process code for a branch by abstraction or an Anti-Corruption Layer. It never edits proxy, gateway, or feature-flag configuration, and it never executes a routing or rollout change. Configuration and traffic changes are operator handoffs.

## 1. Edge / reverse proxy routing

Route specific paths to the new service while all other paths continue to the monolith.

* **When to use:** Clean URL boundaries such as `/api/v1/orders/*` and no shared in-process state.
* **Example (Nginx):**
  ~~~nginx
  location /api/v1/orders/ {
      proxy_pass http://new-orders-service;
      proxy_set_header X-Strangler-Mode "canary";
      proxy_connect_timeout 2s;
      proxy_read_timeout 5s;
  }

  location / {
      proxy_pass http://legacy-monolith;
  }
  ~~~
* **Safety checks:** Preserve authentication and authorization headers, fail back to legacy on new-service errors, keep TLS verification enabled, and test the fallback before recommending a canary.

## 2. In-process branch by abstraction

Introduce an interface inside the legacy codebase and toggle implementations with a feature flag.

* **When to use:** Shared in-memory state, internal method calls, or non-HTTP entry points.
* **Pattern:**
  1. Extract interface `PaymentProcessor` from `LegacyPaymentService`.
  2. Implement `NewPaymentAdapter` that calls the new service.
  3. Route through `PaymentRouter` using a dynamic flag such as `use_new_payment_service`.
  4. Keep the legacy implementation as the default until parity passes.
* **Safety checks:** The flag must be reversible without a redeployment, evaluated at request time, and observable in structured logs.

## 3. Feature flag and canary controls (operator handoff)

* The plan records deterministic bucketing by tenant or request ID so a user does not flip between implementations.
* The plan records a ramp such as 1%, 10%, 50%, and 100%, with the parity threshold required before each step; the operator executes the ramp.
* The plan documents a kill switch that routes 100% back to legacy in seconds; the operator operates it.
* The flag stays in the plan until the full stability window has passed and the operator confirms retirement.

## 4. Anti-Corruption Layer

Prevent legacy columns, magic numbers, and inconsistent payloads from polluting the new domain model.

* **Responsibilities:**
  * Translate legacy DTOs and entities into clean domain objects on ingress.
  * Map new domain events and writes back to legacy formats during dual-write phases.
  * Normalize legacy error codes and preserve status-code parity.
  * Strip credentials and personal data from anything written to diff logs.
* **Boundary rule:** Legacy schemas stay inside the ACL. New code must never import legacy table names, constants, or error codes directly.
* **Rollback rule:** The ACL must support both directions until every legacy consumer is confirmed retired.

## Selection rule

Pick the mechanism that requires the fewest changes to authentication, data ownership, and deployment topology while still providing a reversible switch. If none can do that, split the seam.
