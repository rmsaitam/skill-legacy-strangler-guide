# Validation Checklist

Use this reference in **Gate 5** and **Gate 7**. It mirrors the validator and provides the manual fallback when Python is unavailable.

## Authorization gate

Ask exactly this question in a separate short message after delivering the plan block:

> Do you authorize applying only the code changes described in STRANGLER-PLAN.md inside the repository, with no traffic shift, flag flip, proxy or gateway change, destructive data change, deployment, or decommission?

* Wait for an explicit "yes".
* A partial "yes" narrows the code scope to the accepted slice only.
* "Maybe", "looks good", or silence is not authorization.
* Do not edit code before authorization. The skill never executes operational steps, even after a "yes".

## Validator command

```bash
python3 skills/legacy-strangler-guide/scripts/validate_plan.py STRANGLER-PLAN.md
python3 skills/legacy-strangler-guide/scripts/validate_plan.py STRANGLER-PLAN.md --strict
python3 skills/legacy-strangler-guide/scripts/validate_plan.py STRANGLER-PLAN.md --json
```

`--strict` turns warnings into failures and `--json` emits machine-readable output. Errors always fail. Fix every reported issue and rerun the validator.

## Structure

- [ ] First line is exactly `# Strangler Migration Plan`.
- [ ] Sections 1 through 5 appear once, in order, with exact headings.
- [ ] No unexpected H1 or H2 before the separator.
- [ ] Separator `---` appears after section 5.
- [ ] `# Migration Data (Fill in below)` appears immediately after the separator.
- [ ] No extra H1 or H2 after the data heading.

## Content

- [ ] Every required label in sections 1 through 5 is present and non-empty.
- [ ] `Status` is exactly `Proposed (No Traffic Shifted)`.
- [ ] `Coupling Level` is exactly `Low`, `Medium`, or `High`.
- [ ] All four rollout stages are present, including deferred ones.
- [ ] `Rollback Switch` names a reversible change without redeployment.
- [ ] `Rollback Trigger & Action` names a measurable trigger and the immediate action.
- [ ] `Parity Test Criteria` names fields, status codes, latency, and edge cases.
- [ ] `Observability` names metrics, structured log fields, and alerts.
- [ ] All five data fields are present and non-empty.

## Security and language

- [ ] No `TODO`, `TBD`, `FIXME`, `[insert`, `<placeholder`, `TO FILL`, `lorem ipsum`, `[Fill`, `[Describe`, `[Paste`, or `[e.g.`.
- [ ] No live token, password, key, JWT, or bearer header; use `[REDACTED]`.
- [ ] No `LGTM`, `Ship it`, or `Approved for merge`.
- [ ] Destructive SQL is documented only as an operator-run step with recorded authorization; the skill never executes it.
- [ ] Prose is in the user's language; headings and labels stay literal in English.

## Validation after edits

- [ ] Focused parity test ran with a real result.
- [ ] Exact test, lint, typecheck, and coverage commands ran after each change.
- [ ] Coverage is at least 80%, or the absence of coverage configuration is recorded as a limitation.
- [ ] Only section 5 content was updated with real commands and results.
- [ ] The validator was run again and passed.
- [ ] Final delivery lists risks, limitations, and the exact rollback action.
