---
name: pet
description: >-
  Compute PET (Physiological Equivalent Temperature) for an outdoor condition.
  Use this whenever the user asks for PET, the physiological equivalent
  temperature, or a common outdoor heat-stress index — even if they don't say
  "PET" explicitly. PET can be computed by either backend (biometeo or
  pythermalcomfort).
version: 0.3.1
backends: [biometeo==0.5.2, pythermalcomfort==4.8.1]
inputs: [Ta(degreeC), RH(%), Tmrt(degreeC), wind as measured(m/s) with wind_height(m), sensor_height(m), tmrt_source, icl(clo), work(W), ht(m), mbody(kg), age(yr), sex(1/2), pos(1/2)]
outputs: [PET(degreeC) in a report with provenance]
---

# pet — Physiological Equivalent Temperature

Computes **PET** (Physiological Equivalent Temperature). Two registered
backends compute it, biometeo (default) and pythermalcomfort. Terms are defined
in `../../../GLOSSARY.md`.

## When to trigger
When the user asks for PET. For the *modified* variant use `mpet`; for UTCI use
`utci`.

## Preconditions (inputs)
A record prepared by `weather-prep`: air temperature, relative humidity, Tmrt
(or a globe reading, see `globe-to-tmrt`), and the wind speed **as measured**
with the reference conditions `wind_height`, `sensor_height` and
`tmrt_source`. PET is computed from the wind at 1.1 m; the conversion is done
for you (C-2). Personal parameters are optional; the framework's defaults are
used for those not given, and the report marks each as declared or default
(C-22).

## Procedure
1. Prepare the inputs (`prepare`); if open points come back, ask — do not fill
   them in (C-6).
2. Check the inputs, compute with the chosen backend (default biometeo), run
   the gate, build the report.

Run **from this skill's directory** (the `scripts/` path is relative to the skill folder, per Claude skills convention):

```bash
python scripts/compute_pet.py --ta 34 --rh 65 --tmrt 55 --v 1.2 --wind-height 1.1 --sensor-height 1.1 --tmrt-source measured --backend biometeo
python scripts/compute_pet.py --ta 34 --rh 65 --tmrt 55 --v 1.2 --wind-height 1.1 --sensor-height 1.1 --tmrt-source measured --backend pythermalcomfort
```

## Output (postconditions)
A report with `PET` in degree C, the backend and its exact version, the wind it
was computed from, the reference conditions with their status, the provenance
chain and the outcome of the gate. The two backends are different
implementations and do not return the same number; always say which one
produced a value.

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
The computed PET MUST pass `thermal-validation` before it is reported
(`../../../CLAUDE.md`, section 6).

## Version history
- 0.3.1 — backends pinned to the releases current on 2026-11-18: biometeo 0.5.2,
  pythermalcomfort 4.8.1 (was 4.0.2).
- 0.3.0 — wind passed as measured with its height; reference conditions
  required; exit status 3 for open points.
- 0.1.0 — initial version; backends biometeo 0.5.2, pythermalcomfort 4.0.2.
