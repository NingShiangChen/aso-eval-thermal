---
name: utci
description: >-
  Compute UTCI (Universal Thermal Climate Index) for an outdoor condition. Use
  this whenever the user asks for UTCI or the universal thermal climate index —
  even if they don't say "UTCI" explicitly. UTCI can be computed by either
  backend (biometeo or pythermalcomfort).
version: 0.3.1
backends: [biometeo==0.5.2, pythermalcomfort==4.8.1]
inputs: [Ta(degreeC), RH(%), Tmrt(degreeC), wind as measured(m/s) with wind_height(m), sensor_height(m), tmrt_source]
outputs: [UTCI(degreeC) in a report with provenance]
---

# utci — Universal Thermal Climate Index

Computes **UTCI** (Universal Thermal Climate Index). UTCI depends only on the
four meteorological inputs; it does not use personal clothing or activity
parameters, which are ignored if present. Terms are defined in
`../../../GLOSSARY.md`.

## The wind UTCI needs (C-2, C-4)
UTCI is defined for the wind speed **at 10 m above ground**. Pass the wind as
measured together with `wind_height`; the framework derives the 10 m value
with the backend's own height conversion and states it in the report. A wind
measured at 10 m is used unchanged. Do not convert the wind yourself, and do
not pass a 1.1 m wind as if it were the 10 m wind.

The calculation procedure of UTCI is valid for a 10 m wind of 0.5 m/s and
above and for a relative humidity of 5 % and above. A lower value is not
extrapolated: UTCI is computed with the lower limit itself (0.5 m/s; 5 %), and
the report discloses the original value, the value used and the reason.

Beyond its other limits — a 10 m wind above 17 m/s (the upper limit the
implementations accept), an air temperature outside
−50 to 50 °C, a Tmrt more than 30 °C below or 70 °C above the air temperature,
a vapour pressure above 50 hPa — nothing is replaced and nothing is
extrapolated: UTCI is not computed for that condition (exit status 4; the
report printed has the status `not_computed` and lists UTCI with the reason).
Report UTCI as not computed, with that reason; the other indices are computed
as usual. This holds for both backends.

## When to trigger
When the user asks for UTCI. For PET use `pet`; for modified PET use `mpet`.

## Preconditions (inputs)
A record prepared by `weather-prep`: air temperature, relative humidity, Tmrt
(or a globe reading, see `globe-to-tmrt`), and the wind speed as measured with
the reference conditions `wind_height`, `sensor_height` and `tmrt_source`.

## Procedure
1. Prepare the inputs (`prepare`); if open points come back, ask — do not fill
   them in (C-6).
2. Check the inputs, compute with the chosen backend (default biometeo), run
   the gate, build the report.

Run **from this skill's directory** (the `scripts/` path is relative to the skill folder, per Claude skills convention):

```bash
python scripts/compute_utci.py --ta 34 --rh 65 --tmrt 55 --v 1.2 --wind-height 1.1 --sensor-height 1.1 --tmrt-source measured --backend biometeo
python scripts/compute_utci.py --ta 34 --rh 65 --tmrt 55 --v 3.0 --wind-height 10 --sensor-height 1.1 --tmrt-source measured --backend pythermalcomfort
```

## Output (postconditions)
A report with `UTCI` in degree C, the backend and its exact version, the wind
speed and height it was computed from, the reference conditions with their
status, the provenance chain and the outcome of the gate. The report gives the
value, not a stress category.

## Failure handling
Exit status 3: a reference condition is not declared — the open points are
printed; ask, or pass `--assume-default NAME` where that is allowed. Exit
status 2: a check failed — a failure report with findings and no values is
printed. Exit status 4: UTCI is not computed for these inputs because they lie
outside the range UTCI is computed for (see above); a report with status
`not_computed` is printed, with the reason and no value.
Exit status 1: usage or input error.

## Validation hook
The computed UTCI MUST pass `thermal-validation` before it is reported
(`../../../CLAUDE.md`, section 6).

## Version history
- 0.3.1 — backends pinned to the releases current on 2026-11-18: biometeo 0.5.2,
  pythermalcomfort 4.8.1 (was 4.0.2).
- 0.3.0 — UTCI is computed from the wind at 10 m (it received the 1.1 m wind
  before); lower limit of 0.5 m/s handled and disclosed; lower limit of the
  relative humidity (5 %) handled and disclosed; not computed outside
  its other limits, with either backend (exit status 4); reference conditions
  required; exit status 3 for open points.
- 0.1.0 — initial version; backends biometeo 0.5.2, pythermalcomfort 4.0.2.
