---
name: utci
description: >-
  Compute UTCI (Universal Thermal Climate Index) for an outdoor condition. Use
  this whenever the user asks for UTCI, the universal thermal climate index, or
  a standardised outdoor thermal-stress category — even if they don't say
  "UTCI" explicitly. UTCI can be served by either backend (biometeo or
  pythermalcomfort).
version: 0.1.0
backends: [biometeo==0.5.2, pythermalcomfort==4.0.2]
inputs: [Ta(degreeC), RH(%), Tmrt(degreeC), v(m/s)]
outputs: [UTCI(degreeC)]
---

# utci — Universal Thermal Climate Index

Computes **UTCI** (Universal Thermal Climate Index), a standardised outdoor
thermal-stress index. UTCI depends only on the four meteorological inputs — it
does **not** use personal clothing/activity parameters — so those are ignored
even if present. Term authority: `../../../GLOSSARY.md`.

## When to trigger
Trigger when the user asks for UTCI or a standardised outdoor thermal-stress
category. For PET use `pet`; for modified PET use `mpet`.

## Preconditions (inputs)
Prepared inputs from `weather-prep`: `Ta`, `RH`, `Tmrt`, `v` required. Personal
parameters are not applicable. Tmrt must arrive with declared provenance
(`tmrt_source`); use `globe-to-tmrt` for globe measurements.

## Procedure
1. Ensure inputs are prepared (`prepare`).
2. Resolve a backend for UTCI (`get_backend(ThermalIndex.UTCI)`; default
   biometeo, or `prefer="pythermalcomfort"`).
3. Compute via the deterministic core.

Run **from this skill's directory** (the `scripts/` path is relative to the skill folder, per Claude skills convention):

```bash
python scripts/compute_utci.py --ta 34 --rh 65 --tmrt 55 --v 1.2 --backend biometeo
```

## Output (postconditions)
`UTCI` in degree C with `backend` and exact version. (The pythermalcomfort
backend also exposes a stress category; the framework reports the numeric value
for cross-backend comparability.)

## Failure handling
Missing/non-numeric inputs raise in `weather-prep`. An unknown backend name
raises in the registry.

## Validation hook
The computed UTCI MUST pass `thermal-validation` before it is reported. (See
`../../../CLAUDE.md` §7.)

## Version history
- 0.1.0 — initial version; backends biometeo 0.5.2, pythermalcomfort 4.0.2.
