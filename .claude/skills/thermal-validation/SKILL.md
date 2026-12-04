---
name: thermal-validation
description: >-
  Validate thermal-comfort inputs and computed results before they are
  reported. This runs automatically around every calculation — input ranges,
  reference conditions, range of application, physical consistency, agreement
  between indices, and recomputation of every value. No computed value may
  enter a report unless this gate passes.
version: 0.3.1
backends: [biometeo==0.5.2, pythermalcomfort==4.8.1]
inputs: [prepared ThermalInputs, zero or more ThermalResult]
outputs: [GateReport (passed/failed + findings)]
---

# thermal-validation — the mandatory gate

Every result is checked and travels with the outcome of the check. Terms are
defined in `../../../GLOSSARY.md`; the rules are contract clauses C-4, C-5 to
C-7, C-9, C-13, C-14, C-16, C-23 and C-24 (`../../../CLAUDE.md`, sections 6
and 8).

**This skill is not user-triggered — it is policy.** The input checks run
before any index is computed; after a calculation the orchestrator MUST run
the gate, and MUST NOT report a value whose gate failed.

## The checks
1. **input_sanity** — inputs lie within wide physical envelopes (humidity above
   100 %, negative wind, impossible codes, a globe diameter far out of range).
   Where an out-of-range value would be in range in kelvin or in millimetres
   the finding says so — the gate **never converts**. Also warns when RH ≤ 1,
   which almost always means a 0–1 fraction instead of percent.
2. **reference_frame** — every reference condition (wind height, Tmrt source,
   sensor height; globe diameter and emissivity for a globe reading) has a
   value and a status. A missing one is an **error**; one that rests on an
   assumed default is a warning that must reach the report.
3. **applicability** — a wind reading below the declared lower limit of the
   instrument is flagged; a UTCI computed with the 10 m wind raised to its
   lower limit of 0.5 m/s, or with the relative humidity raised to its lower
   limit of 5 %, is flagged. These are warnings: the result stands and the
   report discloses what was done.
4. **physical_consistency** — each output is physically possible given its
   inputs. A non-finite value (NaN/inf) is always an error: some backends
   signal out-of-range inputs by returning NaN instead of raising.
5. **cross_indicator** — indices for the same condition are compared. A gap
   between mPET and PET above 8 °C, or a spread above 25 °C between any two
   indices, is a **warning**: it does not block, and it must reach the report.
   A small gap is not evidence of correctness — that is what check 6 is for.
6. **recomputation** — every value is recomputed with the backend it names and
   compared. A value from a direct backend call with arguments in the wrong
   places, an altered value, or a value naming a backend or version that is not
   installed is an error.

Checks 1 to 3 need only the inputs and run **before** any index is computed
(`check_inputs`; `compute` refuses inputs that fail them). Checks 4 to 6 need
results.

## When to trigger
Automatically: on the inputs before computation, and on every computed result
before reporting. Never skipped.

## Preconditions (inputs)
The prepared `ThermalInputs` and the `ThermalResult`(s) computed from them.

## Procedure
1. Before computing: `check_inputs(inputs)`.
2. After computing: `validate(inputs, results)`, which returns a `GateReport`.
3. If `passed` is false, do not report the numbers; report the findings. This
   is enforced by the reporting API: `build_report` raises `GateFailedError`
   on a failed gate; `build_failure_report` records the findings and cannot
   carry a value.
4. Check the finished report file with the independent validator:
   `python ../../../src/aso_eval_thermal/validate_report.py report.json`.

Command examples for single checks — run **from this skill's directory**
(paths are relative to the skill folder, per Claude skills convention):

```bash
python scripts/input_sanity.py --ta 30 --rh 650 --tmrt 45 --v 1
python scripts/physical_consistency.py --index mPET --value 300 --ta 30 --tmrt 45
python scripts/cross_indicator.py --mpet 41 --pet 43 --utci 42
python scripts/reference_frame.py --json '{"ta":34,"rh":65,"tmrt":55,"tmrt_source":"measured","v":1.2,"wind_height":1.1,"sensor_height":1.1}'
```

## Output (postconditions)
A `GateReport` with `passed` and a list of findings (each: check, field,
severity, message). Errors block; warnings annotate and must be reported.

## Failure handling
A failed gate is an interception, not an error to swallow: report the failure
and its findings; do not report the blocked value. Never suppress a warning.

## Validation hook
This skill *is* the hook.

## Version history
- 0.3.1 — backends pinned to the releases current on 2026-11-18: biometeo 0.5.2,
  pythermalcomfort 4.8.1 (was 4.0.2).
- 0.3.0 — input checks run before the backend; an undeclared reference
  condition is an error (was a warning); new checks `applicability` and
  `recomputation`; the comparisons between indices warn and no longer
  block; reports are checked by `validate_report.py`.
- 0.2.2 — |mPET − PET| > 8 °C is an error; non-finite results always fail
  physical_consistency.
- 0.2.1 — RH ≤ 1 unit-plausibility warning (flag, never convert); gate
  enforced by the reporting API (`GateFailedError` / `build_failure_report`).
- 0.2.0 — added `reference_frame` check; gate also runs before computation.
- 0.1.0 — initial version; three checks.
