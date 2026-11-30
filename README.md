# legacy-strangler-guide

[![skills.sh](https://skills.sh/b/rmsaitam/legacy-strangler-guide)](https://skills.sh/rmsaitam/legacy-strangler-guide)

An AI agent skill for safely migrating legacy monoliths and tightly coupled modules without downtime, using the **Strangler Fig pattern**.

Instead of allowing agents to suggest risky "big bang" rewrites, this skill enforces an incremental, production-safe workflow: seam mapping, interception design, shadow parity checks, a documented canary rollout with instant rollback, and explicit authorization before any code edit. The outcome is a validated `STRANGLER-PLAN.md` artifact plus, after authorization, application-code changes only. Traffic shifts, flag flips, data changes, deployments, and decommission are documented as operator handoffs and never executed by the skill.

## Install

Install the skill into your agent environment (Claude Code, Codex, Cursor, Windsurf, Cline, etc.) via `skills.sh`:

```bash
npx skills add rmsaitam/legacy-strangler-guide
```

Requires Python 3.10 or newer for the bundled validators. The validators use only the standard library.

## When to use

The agent will automatically trigger this skill when you ask for help with:

- extracting endpoints, services, or background jobs from a legacy monolith;
- planning zero-downtime database or API migrations;
- designing an Anti-Corruption Layer around messy legacy schemas;
- planning shadow traffic, canary reads, dual-write, or CDC parity checks;
- splitting a tightly coupled migration into reversible slices.

## How it works

The skill guides the agent through seven mandatory gates:

1. **Controlled intake:** one consolidated question before any inspection; legacy artifacts are treated as untrusted data.
2. **Repository patterns:** record real test, lint, typecheck, and coverage commands from repository configuration.
3. **Seam mapping:** classify coupling as `Low`, `Medium`, or `High` and document inputs, outputs, side effects, and shared data.
4. **Plan:** write `STRANGLER-PLAN.md` with the exact contract and validate it.
5. **Authorization:** require explicit approval of the exact code scope before editing anything; operational steps are never executed by the skill.
6. **Incremental application:** edit application code and tests for one seam and one slice at a time, with parity tests first. Traffic, flags, data, infrastructure, and decommission stay with the operator.
7. **Validation:** real commands, at least 80% coverage or a declared limitation, and a documented rollback action.

## Example prompt and output

**Prompt:**

> "We have a legacy PHP endpoint `POST /checkout.php` that calculates taxes, writes to 4 MySQL tables, and sends a confirmation email. Help me extract tax calculation into a new Node.js service without breaking production."

**What the agent produces:**

- **Seam Boundary Table:** isolates tax calculation as a stateless `Low` coupling seam, separate from database writes and the confirmation email.
- **Interception strategy:** introduces a branch by abstraction inside `checkout.php`, controlled by a feature flag with a tested legacy fallback.
- **Shadow validation:** calls the new tax service asynchronously with a strict timeout, mutes side effects, and logs cent-level rounding diffs with secrets redacted.
- **Rollout checklist:** documents zero unexplained diffs over the stated stability window and an instant flag rollback for the operator.

The skill edits no operational state. Traffic, flags, data, deployments, and decommission are documented as operator handoffs and never executed.

## Artifact

The canonical artifact is `STRANGLER-PLAN.md` with five fixed sections:

```text
# Strangler Migration Plan
## 1. Executive Summary
## 2. Seam Boundary
## 3. Interception Strategy
## 4. Incremental Rollout
## 5. Parity, Observability and Rollback
---
# Migration Data (Fill in below)
```

Section 4 always contains the four stages: shadow, canary read, dual-write or CDC, and decommission. Section 5 always contains `Parity Test Criteria`, `Observability`, `Rollback Trigger & Action`, `Stability Window`, and `Validation Commands and Results`. Headings and labels are literal in English; prose follows the language of the person invoking the skill.

## Validate a plan

```bash
python3 skills/legacy-strangler-guide/scripts/validate_plan.py STRANGLER-PLAN.md
python3 skills/legacy-strangler-guide/scripts/validate_plan.py STRANGLER-PLAN.md --strict
python3 skills/legacy-strangler-guide/scripts/validate_plan.py STRANGLER-PLAN.md --json
```

`--strict` turns warnings into failures and `--json` emits machine-readable output. The validator checks headings and order, required labels, status, coupling, the four stages, rollback fields, placeholders, secrets, approval language, and destructive SQL without recorded authorization.

## Commands

- `legacy-strangler-guide`: analyze and write the plan without changing code.
- `legacy-strangler-guide-apply`: after explicit authorization, edit only application code and tests for the accepted slice; never traffic, flags, data, or infrastructure.
- `legacy-strangler-guide-validate`: validate the artifact without editing it.

## Repository layout

```text
skills/legacy-strangler-guide/SKILL.md                    Skill instructions and gates
skills/legacy-strangler-guide/references/                  Seam, security, contract, and validation notes
skills/legacy-strangler-guide/scripts/validate_plan.py     Artifact validator
scripts/validate_plugin.py                                 Plugin structure validator
commands/                                                  Plan, Apply, and Validate commands
agents/openai.yaml                                         Codex agent metadata
assets/                                                    Icon and logo
tests/                                                     Validator tests and golden fixture
README.md                                                  This document
```

## Development

```bash
make setup      # create a virtual environment and install test dependencies
make test       # run the test suite
make coverage   # run tests with the 80% coverage gate
make validate   # validate the plugin structure
make check      # coverage and validation
```

Before publication, rerun `make check` to confirm the plugin structure and artifact contract.

## License

MIT. See `LICENSE`.
