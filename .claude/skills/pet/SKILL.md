---
name: pet
description: >-
  Compute PET (Physiological Equivalent Temperature) for an outdoor condition.
  Use this whenever the user asks for PET, the physiological equivalent
  temperature, or a standard outdoor heat-stress index — even if they don't say
  "PET" explicitly. PET can be served by either backend (biometeo or
  pythermalcomfort); this skill is the framework's demonstration of backend
  swappability.
version: 0.1.0
backends: [biometeo==0.5.2, pythermalcomfort==4.0.2]
inputs: [Ta(degreeC), RH(%), Tmrt(degreeC), v(m/s), icl(clo), work(W), ht(m), mbody(kg), age(yr), sex(1/2), pos(1/2)]
outputs: [PET(degreeC)]
---

# pet — Physiological Equivalent Temperature

Computes **PET** (Physiological Equivalent Temperature), a widely used outdoor
thermal-comfort index. Within this framework PET plays a special role: it is
the index for which **two** backends exist, so it demonstrates that the
computational backend is a swappable adapter behind the capability interface.
Term authority: `../../../GLOSSARY.md`.

## When to trigger
Trigger when the user asks for PET or a standard outdoor heat-stress index. For
the *modified* variant use `mpet`; for UTCI use `utci`.

## Preconditions (inputs)
Prepared inputs from `weather-prep`: `Ta`, `RH`, `Tmrt`, `v` required; personal
parameters optional (neutral adult standing defaults). Tmrt must arrive with declared
provenance (`tmrt_source`); use `globe-to-tmrt` for globe measurements.

## Procedure
1. Ensure inputs are prepared (`prepare`).
2. Resolve a backend for PET (`get_backend(ThermalIndex.PET)`; default
   biometeo, or use `prefer="pythermalcomfort"` when that backend is explicitly
   requested).
3. Compute via the deterministic core.

Run **from this skill's directory** (the `scripts/` path is relative to the skill folder, per Claude skills convention):

```bash
python scripts/compute_pet.py --ta 34 --rh 65 --tmrt 55 --v 1.2 --backend biometeo
python scripts/compute_pet.py --ta 34 --rh 65 --tmrt 55 --v 1.2 --backend pythermalcomfort
```

## Output (postconditions)
`PET` in degree C with `backend` and exact version. When comparing backends,
report the agreement panel (RMSE/MAE/bias/R²/Bland-Altman), not a
single number — the two implementations differ and a bounded offset is expected.

## Failure handling
Missing/non-numeric inputs raise in `weather-prep`. An unknown backend name
raises in the registry.

## Validation hook
The computed PET MUST pass `thermal-validation` before it is reported. (See
`../../../CLAUDE.md` §7.)

## Version history
- 0.1.0 — initial version; backends biometeo 0.5.2, pythermalcomfort 4.0.2.
