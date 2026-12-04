---
name: mpet
description: >-
  Compute mPET (modified Physiological Equivalent Temperature) for an outdoor
  condition. Use this whenever the user asks for mPET, "modified PET", the
  modified physiological equivalent temperature, or a personalised outdoor
  heat-stress index that accounts for clothing/activity/posture — even if they
  don't spell out "mPET". Of the registered backends only biometeo computes it.
version: 0.3.0
backends: [biometeo==0.5.2]
inputs: [Ta(degreeC), RH(%), Tmrt(degreeC), wind as measured(m/s) with wind_height(m), sensor_height(m), tmrt_source, icl(clo), work(W), ht(m), mbody(kg), age(yr), sex(1/2), pos(1/2)]
outputs: [mPET(degreeC) in a report with provenance]
---

# mpet — modified Physiological Equivalent Temperature

Computes **mPET** (modified Physiological Equivalent Temperature). mPET refines
PET (Physiological Equivalent Temperature) with a multi-node treatment of body
and clothing. Terms are defined in `../../../GLOSSARY.md`.

mPET is computed by `biometeo` alone among the registered backends
(`available_backends(mPET) == ["biometeo"]`), so this skill has no backend
option.

## When to trigger
When the user wants mPET / modified PET, or a personalised outdoor heat-stress
index sensitive to clothing, activity or posture. Do **not** use for PET (use
`pet`) or UTCI (use `utci`); those are distinct indices.

## Preconditions (inputs)
A record prepared by `weather-prep`: air temperature, relative humidity, Tmrt
(or a globe reading, see `globe-to-tmrt`), and the wind speed **as measured**
with the reference conditions `wind_height`, `sensor_height` and
`tmrt_source`. mPET is computed from the wind at 1.1 m; the conversion is done
for you (C-2). Personal parameters (`icl`, `work`, `ht`, `mbody`, `age`,
`sex`, `pos`) are optional; the framework's defaults are used for those not
given, and the report marks each as declared or default (C-22). mPET is
computed with the clothing insulation given (`icl`); the model's automatic
clothing is not used (C-22).

## Procedure
1. Prepare the inputs (`prepare`); if open points come back, ask — do not fill
   them in (C-6).
2. Check the inputs, compute with biometeo, run the gate, build the report.

Run **from this skill's directory** (the `scripts/` path is relative to the skill folder, per Claude skills convention):

```bash
python scripts/compute_mpet.py --ta 34 --rh 65 --tmrt 55 --v 1.2 --wind-height 1.1 --sensor-height 1.1 --tmrt-source measured
python scripts/compute_mpet.py --ta 34 --rh 65 --tmrt 55 --v 3.0 --wind-height 10 --sensor-height 1.1 --tmrt-source measured --icl 0.9 --work 80
```

A globe reading, units or an instrument range are passed as a whole record
with `--json` (see `weather-prep`).

## Output (postconditions)
A report with `mPET` in degree C, `backend="biometeo"` and its exact version,
the wind it was computed from, the reference conditions with their status, the
provenance chain and the outcome of the gate.

## Failure handling
Exit status 3: a reference condition is not declared — the open points are
printed; ask, or pass `--assume-default NAME` where that is allowed. Exit
status 2: a check failed — a failure report with findings and no values is
printed. Exit status 4: the index is not computed for these inputs — the
backend refuses them although they passed the input checks. A report with
status `not_computed` is printed; it lists the index with the reason and
carries no value. Report the index as not computed, with that reason; do not
replace a value or extrapolate. Exit status 1: usage or input error.

## Validation hook
The computed mPET MUST pass `thermal-validation` before it is reported
(`../../../CLAUDE.md`, section 6).

## Version history
- 0.3.0 — wind passed as measured with its height; reference conditions
  required; exit status 3 for open points.
- 0.1.0 — initial version; backend biometeo 0.5.2.
