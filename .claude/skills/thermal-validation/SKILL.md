---
name: thermal-validation
description: >-
  Validate computed thermal-comfort results against physical-consistency checks
  before they are reported. This runs automatically after every calculation —
  input sanity, physical-bounds, cross-indicator consistency, and
  reference-frame declaration. No computed value may enter a report unless this
  gate passes. This is the framework's core validation mechanism.
version: 0.2.2
backends: []
inputs: [prepared ThermalInputs, one or more ThermalResult]
outputs: [GateReport (passed/failed + findings)]
---

# thermal-validation — the mandatory validation gate

The realisation of ASO-Val (the validation layer) as a skill. It is what makes
the validation outcome *auditable and traceable* rather than merely trusted: every result is checked
for physical consistency and travels with the outcome. Term authority:
`../../../GLOSSARY.md`.

**This skill is not user-triggered — it is policy.** After any calculation the
orchestrator MUST call it, and MUST NOT report a value whose gate failed. (See
`../../../CLAUDE.md` §7.)

## The four checks
1. **input_sanity** — inputs lie within wide physical envelopes (catches unit
   slips, humidity > 100 %, negative wind, impossible codes). Also warns when
   RH ≤ 1, which almost always means a 0–1 fraction instead of percent — the
   gate flags it but **never converts**; resolving units silently is the
   failure mode the contract exists to prevent.
2. **physical_consistency** — each output is physically possible given its
   inputs (absolute band + a generous margin relative to Ta/Tmrt). A
   non-finite value (NaN/inf) is always an error — some backends signal
   out-of-envelope inputs by returning NaN instead of raising, and NaN would
   otherwise slip through every range comparison.
3. **cross_indicator** — indices for the same condition agree within tolerance
   (a large mPET/PET/UTCI spread signals a corrupted value). The |mPET − PET|
   tolerance is 8 °C (error), empirically calibrated for the subtropical
   envelope (Ta 22–38 °C); it is intended to intercept large cross-indicator
   inconsistencies, including argument-order corruption. A gap below
   tolerance is not evidence of correctness.

4. **reference_frame** — the measurement frame was *declared*: wind height
   (biometeo expects 1.1 m; masts report 10 m) and Tmrt provenance (a globe
   reading is not Tmrt). Warnings, not errors.

Bounds are deliberately *wide*: the gate must catch genuine errors without
rejecting unusual-but-valid values. Checks 1–3 test plausibility; check 4 tests
whether the frame is known at all — reference-frame errors stay in range and are
invisible to the first three.

## When to trigger
Automatically: **before** computation (`validate(inputs, [])` — absurd inputs
can stall the backend's iterative solver) and again on every computed result
before reporting. Never skipped.

## Preconditions (inputs)
The prepared `ThermalInputs` and the `ThermalResult`(s) computed from them.

## Procedure
1. Run the four checks (`validation.validate(inputs, results)`).
2. Aggregate findings into a `GateReport`.
3. If `passed` is false, block reporting of the numbers and surface the
   findings. This is enforced by the reporting API: `build_report` raises
   `GateFailedError` on a failed gate; use `build_failure_report` (findings
   only, structurally value-free) to record the interception.

Command examples — run **from this skill's directory** (paths are relative to
the skill folder, per Claude skills convention):

```bash
python scripts/input_sanity.py --ta 30 --rh 650 --tmrt 45 --v 1
python scripts/physical_consistency.py --index mPET --value 300 --ta 30 --tmrt 45
python scripts/cross_indicator.py --mpet 41 --pet 43 --utci 42
python scripts/reference_frame.py --json '{"ta":34,"rh":65,"tmrt":55,"v":1.2}'
```

## Output (postconditions)
A `GateReport` with `passed` and a list of findings (each: check, field,
severity, message). Errors block; warnings annotate.

## Failure handling
A failed gate is a *successful* interception, not an error to swallow: report
the failure and its findings; do not report the blocked value.

## Validation hook
This skill *is* the hook. Every computed result must pass through it before
reporting.

## Version history
- 0.2.2 — |mPET − PET| > 8 °C is now an error (was: > 15 °C warning;
  empirically derived separation band); non-finite results always fail
  physical_consistency (NaN otherwise passes every range comparison).
- 0.2.1 — RH ≤ 1 unit-plausibility warning (flag, never convert); gate now
  enforced by the reporting API (`GateFailedError` / `build_failure_report`).
- 0.2.0 — added `reference_frame` check; gate now also runs pre-computation.
- 0.1.0 — initial version; three checks.
