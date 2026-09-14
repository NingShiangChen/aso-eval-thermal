# Backend capabilities (biometeo 0.5.2, pythermalcomfort 4.0.2)

Facts about the two computational backends at the versions pinned in
`requirements-lock.txt`. API behaviour and the sanity values below were checked by
running the pinned packages; capability and version statements also draw on the
upstream documentation and published sources. Where a runtime check and the
documentation disagree, this file records the discrepancy.

## Capability matrix

| Index | biometeo 0.5.2 | pythermalcomfort 4.0.2 |
|---|---|---|
| mPET (modified Physiological Equivalent Temperature) | ✅ `mPET(...)` | ❌ not provided |
| PET (Physiological Equivalent Temperature) | ✅ `PET(...)` | ✅ `pet_steady(...)` |
| UTCI (Universal Thermal Climate Index) | ✅ `UTCI(...)` | ✅ `utci(...)` |

**The version-pinned capability statement:** *as of pythermalcomfort 4.0.2
(checked 2026-07-19), the package implements `pet_steady`, `utci`, SET and
PMV-family models but not mPET; within the pinned backends implemented by this
framework, mPET is provided only by biometeo 0.5.2.* State it with the version
pin, never as an absolute.

## Synthetic backend sanity check

Synthetic reference output for checking a pinned-backend installation; these are
not manuscript field data. Ta = 34 °C, RH = 65 %, Tmrt = 55 °C, v = 1.2 m/s, with
the framework's standing configuration (0.5 clo, `work = 80 W`, 35 y, 1.75 m,
70 kg; see `docs/person_reference.md`), computed through the framework adapters:

| Quantity | biometeo 0.5.2 | pythermalcomfort 4.0.2 |
|---|---|---|
| mPET | **41.261 °C** | — |
| PET | 42.931 °C | 43.66 °C |
| UTCI | 41.890 °C | 42.0 °C |

PET differs by ≈0.7 °C here (different PET implementations: biometeo's MEMI
lineage vs pythermalcomfort's PET; the adapter maps `work = 80 W` to 1.37 met).
UTCI differs by ≈0.1 °C (pythermalcomfort rounds UTCI to one decimal).

## biometeo 0.5.2 — verified API notes

- **Keyword arguments work** on the Cython functions (signatures are hidden
  from `inspect`, but kwargs are accepted): safest calling style; used
  throughout the adapter.
- `mPET(Ta, VP, Tmrt, v, icl, work, ht, mbody, age, sex, pos, clo_auto)` →
  **dict**, value under key `"mPET"` (plus physiology diagnostics).
- `PET(Ta, VP, Tmrt, v, icl, work, ht, mbody, age, sex, pos)` → **dict**, value
  under key **`"PET_v"`** (not `"PET"`).
- `UTCI(Ta, VP, Tmrt, v)` → **float**. ⚠️ The docstring advertises an `ErrV`
  parameter; **it does not exist** in 0.5.2 (`TypeError` if passed). Docstring
  is stale — call with the four inputs only.
- Native humidity input is **vapour pressure [hPa]**, not RH. Convert with
  `VP_RH_exchange(Ta, RH=…)` → dict with key `"VP"`.
- **Stability:** on absurd inputs (e.g. Ta = 305 from a Kelvin slip) the mPET
  solver emits overflow warnings and can stall. This is why the framework runs
  the **input-sanity gate before computation** (see
  `thermal-validation`) — a policy finding, not just a performance one.
- `Tmrt_calc` exposes `OmegaF` (sky view factor, 0–1, clear sky = 1.0; the fixed
  1.0 is a default, not a limitation) and `fisheye_svf(image_path, date, lat, lon,
  tz, …)` computes a point SVF from a fisheye photograph.
- `mPET_quick(Ta, RH, wind_speed, latitude, longitude, …)` exists (computes its
  own radiant environment from solar position). **Not used** by this framework:
  less controllable than supplying Tmrt explicitly, and it would blur the
  Tmrt-is-an-input contract.

## Related upstream facts

- **`v1m_cal(v, height)`** converts a wind speed to biometeo's 1.1 m reference
  height (3.0 m/s at 10 m → 2.041 m/s; passing 1.1 m returns the input
  unchanged, confirming the target height). No docstring upstream — the
  signature was established by probing. Used by `weather-prep` when
  `wind_height` is declared.
- **RayMan lineage.** The PyPI description states `GlobalRadiation_Tmrt`
  derives from the original RayMan model source. So (a) the German-named
  routines' ancestry is confirmed, and (b) **RayMan itself computes mPET** —
  the "only biometeo computes mPET" claim must be scoped to the Python
  ecosystem, and RayMan cannot serve as an *independent* cross-check, only as
  a same-lineage consistency check.
## pythermalcomfort 4.0.2 — verified API notes

- Models live in `pythermalcomfort.models`; returns are **dataclasses**:
  `pet_steady(tdb, tr, v, rh, met, clo, position=…)` → `.pet`;
  `utci(tdb, tr, v, rh)` → `.utci` (+ `.stress_category`).
- Inputs use RH [%] directly (no vapour-pressure conversion needed).
- Metabolic rate is in **met**; the adapter maps the framework's activity
  setting (`work = 80 W`) to 1.37 met. See README, *Known limitations*, for
  person-parameter differences between backends.
- pythermalcomfort documents a 10 m wind input; the v0.2.9 adapter passes the
  framework's 1.1 m wind value. See README, *Known limitations*.
- `utci` applies input-validity limits and rounds by default; category label is
  a convenience the framework does not rely on (numeric value only, for
  cross-backend comparability).

## Input-envelope facts

- **biometeo 0.5.2 `UTCI` rejects vapour pressure > 50 hPa** (`ValueError`).
  Hot-humid conditions (for example Ta 38 °C at RH 85 %, VP ≈ 56 hPa) are
  outside the backend's UTCI envelope; UTCI is then not reportable while mPET
  and PET remain valid.
- **biometeo 0.5.2 `UTCI` rejects wind speed outside 0.5–17 m/s**
  (`ValueError`; matches the UTCI reference's own validity range). Calm readings
  (for example 0.42 m/s) hit this limit; UTCI is then not reportable while mPET
  and PET remain valid.
