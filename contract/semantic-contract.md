# The Semantic Contract

The **semantic contract** is the structured interface specification that
governs how an orchestrating agent invokes a skill: what a skill promises, what
it requires, and how its output is made auditable. This document describes the
contract at the conceptual level. Each `SKILL.md` is a concrete instance of it,
and the numbered rules the contract carries in v0.3 are listed in
`clauses.md` (and, in full, in the entry files `CLAUDE.md`, `AGENTS.md`,
`GEMINI.md`).

## Why a contract, not just a function signature

A bare function signature says what arguments a routine takes. A *semantic*
contract additionally fixes the things an agent needs in order to use a
capability responsibly and reproducibly: when the capability applies, what must
be known about the measurement before it runs, which backend and version
produced the number, and what checks the output must pass. Those are the
properties that let a result be rebuilt and checked rather than merely
trusted.

## The six components

Every skill in this framework is specified by these six components. In a
`SKILL.md`, the frontmatter carries components 1–4 and the body carries 5–6.

1. **Identity** — the skill's `name` and a one-line `description` that also
   serves as its *trigger*: the phrasing/context that should invoke it. (In
   practice descriptions are written slightly assertively to combat
   under-triggering.)

2. **Capability & backend** — what the skill computes and which backend(s) and
   version(s) provide it. A skill names a *capability*, and the registry
   resolves it to an adapter. mPET resolves to exactly one backend; PET and
   UTCI resolve to either.

3. **Inputs (preconditions)** — the required and optional inputs, their units,
   and what must hold before the skill runs. `weather-prep` establishes that
   the inputs can be built and that the reference conditions and units of the
   measurement are known; `thermal-validation` checks that the values are
   physically possible. The two are kept distinct so that "cannot be built",
   "something has to be asked" and "implausible" are different, diagnosable
   outcomes.

4. **Outputs (postconditions)** — the produced quantity and the guarantee that
   it travels with provenance: backend and exact version, the inputs it was
   computed from, and the chain back to the raw reading. A number without its
   provenance is not a valid output of this framework.

5. **Procedure** — the ordered steps the skill performs, expressed as calls into
   the deterministic core (`src/aso_eval_thermal/`). Skill scripts are thin
   wrappers; the procedure never re-implements numerics.

6. **Validation hook** — the obligation that inputs are checked before a
   backend is called and that every computed result passes the
   `thermal-validation` gate before it may be reported. This hook is what makes
   the contract *enforceable* rather than advisory.

## Contract invariants (hold for all skills)

- **Backend indirection.** Skills obtain backends via `registry.get_backend`,
  never by importing an adapter. Swapping or adding a backend touches only the
  registry.
- **Provenance is mandatory.** Every `ThermalResult` records `backend` and
  `backend_version`. Reports surface both, together with the framework version
  and the provenance chain (clauses C-15, C-17).
- **Nothing is filled in silently.** A reference condition that is not declared
  stops the computation; an assumption is possible only when it is made
  explicitly, and it is always reported (C-5 to C-7).
- **Validation is mandatory.** No value reaches a report unless its
  `GateReport.passed` is true. This is enforced in code, not just policy:
  `compute` refuses inputs that fail their checks, `reporting.build_report`
  raises `GateFailedError` on a failed gate, and the failure path
  (`build_failure_report`) takes no results, so it cannot carry blocked values
  by construction. A finished report is accepted only by the independent
  `validate_report.py` (C-16, C-23).
- **Evaluation only.** No skill generates or optimizes designs; the contract
  scope is assessment, and it ends at the index value.
- **Self-documenting terms.** Every codename is expanded on first use and
  defined in `../GLOSSARY.md`.

## Relationship to the code

| Contract component | Where it lives in code |
|---|---|
| Identity, trigger | `SKILL.md` frontmatter (`name`, `description`) |
| Capability & backend | `interfaces.py`, `registry.py`, adapters |
| Inputs / preconditions | `weather/prep.py`, `wind.py`, `validation/sanity.py`, `validation/reference_frame.py` |
| Outputs / postconditions | `interfaces.ThermalResult`, `reporting/report.py`, `validate_report.py` |
| Procedure | skill `scripts/` wrapping `src/aso_eval_thermal/` (`cli.py`) |
| Validation hook | `validation/` (`check_inputs`, `validate`, `GateReport`) |
| The numbered rules | `clauses.md`; each clause names where it is enforced |
