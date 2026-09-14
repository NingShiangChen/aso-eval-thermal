---
name: mpet
description: >-
  Compute mPET (modified Physiological Equivalent Temperature) for an outdoor
  condition. Use this whenever the user asks for mPET, "modified PET", the
  modified physiological equivalent temperature, or a personalised outdoor
  heat-stress index that accounts for clothing/activity/posture — even if they
  don't spell out "mPET". This is a supported thermal index of the framework;
  within the pinned backends implemented by this framework, mPET is provided
  only by biometeo 0.5.2.
version: 0.1.0
backends: [biometeo==0.5.2]
inputs: [Ta(degreeC), RH(%), Tmrt(degreeC), v(m/s), icl(clo), work(W), ht(m), mbody(kg), age(yr), sex(1/2), pos(1/2)]
outputs: [mPET(degreeC)]
---

# mpet — modified Physiological Equivalent Temperature

Computes **mPET** (modified Physiological Equivalent Temperature), a supported
thermal index of this framework. mPET refines PET (Physiological Equivalent
Temperature) with an improved multi-node clothing/body treatment, making it
well suited to the personalised outdoor evaluations this project targets. Term
authority: `../../../GLOSSARY.md`.

**mPET is the one non-fungible capability here.** Every other index has an
alternate backend; mPET is served by `biometeo` alone. That is why this skill
declares a single backend. When this capability statement is reported, it is
scoped to the pinned backend versions: within the pinned backends implemented
by this framework, mPET is provided only by biometeo 0.5.2.

## When to trigger
Trigger when the user wants mPET / modified PET, or a personalised outdoor
heat-stress index sensitive to clothing, activity, or posture. Do **not** use
for PET (use `pet`) or UTCI (use `utci`); those are distinct indices.

## Preconditions (inputs)
Prepared inputs from `weather-prep`: `Ta`, `RH`, `Tmrt`, `v` are required
(Tmrt is an *input*, not computed here). Personal parameters (`icl`, `work`,
`ht`, `mbody`, `age`, `sex`, `pos`) are optional and default to a neutral adult
standing subject. Tmrt must arrive with declared provenance
(`tmrt_source`): measured, converted from a globe reading via `globe-to-tmrt`,
or simulated.

## Procedure
1. Ensure inputs are prepared (`prepare`).
2. Resolve the backend for mPET (`get_backend(ThermalIndex.MPET)` → biometeo).
3. Compute via the deterministic core.

Run **from this skill's directory** (the `scripts/` path is relative to the skill folder, per Claude skills convention):

```bash
python scripts/compute_mpet.py --ta 34 --rh 65 --tmrt 55 --v 1.2
```

## Output (postconditions)
`mPET` in degree C, carrying `backend="biometeo"` and its exact version. The
value is meaningless without that provenance and must be reported with it.

## Failure handling
If any required input is missing or non-numeric, `weather-prep` raises before
computation. If mPET is requested from a backend that lacks it, the registry
raises loudly rather than substituting another index.

## Validation hook
The computed mPET MUST pass `thermal-validation` before it is reported. Do not
report an mPET whose `GateReport.passed` is false. (See `../../../CLAUDE.md` §7.)

## Version history
- 0.1.0 — initial version; backend biometeo 0.5.2.
