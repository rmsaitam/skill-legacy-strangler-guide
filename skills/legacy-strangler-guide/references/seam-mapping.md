# Seam Mapping

Use this reference during **Gate 3** to choose the safest first slice and to prove that the boundary is real.

## Coupling levels

| Level | Signals | Decision |
| --- | --- | --- |
| Low | Pure reads, stateless transforms, isolated calculations, no shared mutable state, no non-idempotent side effects | Start here. Shadow reads, diff payloads, then canary the read path. |
| Medium | Single-table writes, queue producers, side effects that can be muted, one consumer group | Proceed after a low-coupling seam proves the interception layer and rollback switch. |
| High | Distributed transactions, shared mutable state, hidden triggers, multi-consumer schemas, payments or other non-idempotent effects | Split first. Do not start here and do not alter shared data yet. |

## Seam Boundary Table

Fill one row per candidate seam. Keep the table in the plan evidence, not as a guess.

| Field | What to record | Evidence to cite |
| --- | --- | --- |
| Inputs | Route, method, payload schema, headers, auth context | Router file and line, handler signature |
| Outputs | Status codes, payload fields, error shapes, headers | Handler return statements, contract tests |
| Side effects | Emails, webhooks, queues, file writes, cache invalidation | Calls to mailers, producers, storage clients |
| Shared data | Tables, columns, topics, locks, sequences, feature flags | Migration files, ORM models, config keys |
| Readers / writers | Every upstream caller and every downstream consumer | Call sites, DB grants, topic subscriptions, batch jobs |

## Procedure

1. Trace one entry point from the edge to the final side effect.
2. Record observed facts with real `path:line` references; mark everything else as inferred.
3. List every reader and writer of each shared table or topic before discussing any schema change.
4. Group non-idempotent effects separately from reads; they must be muted in shadow mode.
5. If more than one bounded context appears, stop and split into independent slices.
6. Choose the lowest-coupling seam that still delivers a user-visible outcome.

## Stop conditions

- A shared table is named but a reader or writer is unknown.
- A hidden trigger, stored procedure, or background job writes the same rows.
- A side effect cannot be safely muted in shadow mode.
- The proposed slice spans multiple bounded contexts.
- A rollback switch cannot be defined without a redeployment.
