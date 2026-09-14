---
name: weather-prep
description: >-
  Normalise raw weather data into standardised, well-formed inputs before any
  thermal-index computation. Use this first whenever the user provides weather
  records, CSV columns, or loosely-typed meteorological values to be evaluated —
  it coerces field names and units and rejects structurally unusable records.
version: 0.2.0
backends: []
inputs: [raw weather record; optional wind_height(m), tmrt_source(measured|globe|simulated), tg(degreeC)]
outputs: [ThermalInputs (Ta, RH, Tmrt, v, + optional personal params)]
---

# weather-prep — input normalisation

Turns loosely-typed weather input into the canonical `ThermalInputs` used by
every calculation skill. It runs **first** in the pipeline. Its job is narrow
and deterministic: map common key spellings to canonical fields, coerce units
and word-codes (e.g. "female" → 2, "sitting" → 2), and reject records that are
structurally unusable. Term authority: `../../../GLOSSARY.md`.

Crucially, weather-prep only asks **"can I build valid inputs?"** — it does NOT
judge physical plausibility. That judgement belongs to `thermal-validation`.
Keeping the two separate makes "unbuildable input" and "implausible input"
distinct, diagnosable failures.

## Reference frames (added in 0.2.0)
Two inputs are meaningless without a declared frame, and getting them wrong
yields **silently plausible** numbers:

- **`wind_height`** (m) — biometeo expects wind at 1.1 m; masts report 10 m.
  Declare the height and this skill converts via `biometeo.v1m_cal`.
- **`tmrt_source`** — one of `measured` (already Tmrt), `globe` (supply `tg`;
  converted here via ISO 7726, see `globe-to-tmrt`), or `simulated`.

Declarations are recorded on the prepared inputs so `thermal-validation`'s
`reference_frame` check can flag anything undeclared.

## When to trigger
Trigger whenever raw weather data enters the pipeline. Every calculation skill
depends on its output, so it precedes `mpet`, `pet`, `utci`.

## Preconditions (inputs)
A record (dict/row) containing at least air temperature, relative humidity,
mean radiant temperature, and wind speed under some recognised alias. Personal
parameters are optional.

## Procedure
1. Map aliases to canonical fields; coerce units and word-codes.
2. Verify the four required fields are present and numeric.
3. Return a `ThermalInputs`.

Run **from this skill's directory** (the `scripts/` path is relative to the skill folder, per Claude skills convention):

```bash
python scripts/prep_weather.py --json '{"air_temperature":34,"humidity":65,"tmrt":55,"wind_speed":1.2}'
```

## Output (postconditions)
A `ThermalInputs` instance ready for computation.

## Failure handling
Raise `WeatherPrepError` on a missing required field or a non-numeric/
unrecognised value. Never silently drop or guess a required field.

## Validation hook
weather-prep produces *inputs*; physical validation of those inputs and of any
computed result is performed later by `thermal-validation`. (See
`../../../CLAUDE.md` §7.)

## Version history
- 0.2.0 — added wind-height conversion and Tmrt provenance declaration.
- 0.1.0 — initial version.
