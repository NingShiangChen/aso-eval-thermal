# The Semantic Contract

The **semantic contract** is the core methodological contribution of ASO
(Agentic Skill Orchestration). It is the structured interface specification
that governs how an orchestrating agent invokes a skill: what a skill promises,
what it requires, and how its output is made auditable. This document defines
the contract at the conceptual level; each `SKILL.md` is a concrete instance of
it.

This directory (`contract/`) is deliberately domain-independent, so that the
template can be reused for other evaluation domains.

## Why a contract, not just a function signature

A bare function signature says what arguments a routine takes. A *semantic*
contract additionally fixes the things an agent needs in order to use a
capability responsibly and reproducibly: when the capability applies, what must
be true before it runs, which backend and version produced the number, and what
validation the output must pass. Those are exactly the properties that make an
agent's output auditable and traceable rather than merely trusted.

## The six components

Every skill in this framework is specified by these six components. In a
`SKILL.md`, the frontmatter carries components 1–4 and the body carries 5–6.

1. **Identity** — the skill's `name` and a one-line `description` that also
   serves as its *trigger*: the phrasing/context that should invoke it.

2. **Capability & backend** — what the skill computes and which backend(s) and
   version(s) provide it. This is where backend-agnosticism is declared: a
   skill names a *capability*, and the registry resolves it to an adapter. mPET
   resolves to exactly one backend; PET/UTCI resolve to either.

3. **Inputs (preconditions)** — the required and optional inputs, their units,
   and what must hold before the skill runs. Preconditions are enforced up front
   by `weather-prep` (parseability) and later by `thermal-validation` (physical
   plausibility). The two are kept distinct so "unbuildable input" and
   "implausible input" are different, diagnosable failures.

4. **Outputs (postconditions)** — the produced quantity and the guarantee that
   it travels with provenance (backend + exact version). A number without its
   producing version is not a valid output of this framework.

5. **Procedure** — the ordered steps the skill performs, expressed as calls into
   the deterministic core (`src/aso_eval_thermal/`). Skill scripts are thin
   wrappers; the procedure never re-implements numerics.

6. **Validation hook** — the obligation that every computed result is passed to
   the `thermal-validation` gate before it may be reported. This hook is what
   makes the contract *enforceable* rather than advisory, and it is the framework's
   central mechanism for auditable output.

## Contract invariants (hold for all skills)

- **Backend indirection.** Skills obtain backends via `registry.get_backend`,
  never by importing an adapter. Swapping or adding a backend touches only the
  registry.
- **Provenance is mandatory.** Every `ThermalResult` records `backend` and
  `backend_version`. Reports surface both.
- **Validation is mandatory.** No value reaches a report unless its
  `GateReport.passed` is true (see `../CLAUDE.md` §7). This is enforced in
  code, not just policy: `reporting.build_report` raises `GateFailedError` on
  a failed gate, and the failure path (`build_failure_report`) takes no
  results, so it cannot carry blocked values by construction.
- **Evaluation only.** No skill generates or optimizes designs; the contract
  scope is assessment.
- **Self-documenting terms.** Every codename is expanded on first use and
  defined in `../GLOSSARY.md`.

## Relationship to the code

| Contract component | Where it lives in code |
|---|---|
| Identity, trigger | `SKILL.md` frontmatter (`name`, `description`) |
| Capability & backend | `interfaces.py`, `registry.py`, adapters |
| Inputs / preconditions | `weather/prep.py`, `validation/sanity.py` |
| Outputs / postconditions | `interfaces.ThermalResult`, `reporting/report.py` |
| Procedure | skill `scripts/` wrapping `src/aso_eval_thermal/` |
| Validation hook | `validation/` (`validate`, `GateReport`) |
