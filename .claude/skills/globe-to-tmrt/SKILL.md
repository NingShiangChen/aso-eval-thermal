---
name: globe-to-tmrt
description: >-
  Convert a measured black-globe temperature into mean radiant temperature
  (Tmrt) using ISO 7726. Use this whenever the user has field measurements from
  a globe thermometer, mentions "globe temperature", "black globe", "Tg", or
  supplies measured data intended for thermal-index calculation — a globe
  reading is NOT Tmrt and passing it directly produces a plausible but wrong
  result.
version: 0.3.0
backends: []
inputs: [tg(degreeC), ta(degreeC), v(m/s at globe), globe_diameter(m), globe_emissivity(-)]
outputs: [Tmrt(degreeC), the convection regime used, declared instrument parameters]
---

# globe-to-tmrt — measured globe temperature to Tmrt

Converts a black-globe thermometer reading into **Tmrt** (mean radiant
temperature) with the ISO 7726 globe equation. Terms are defined in
`../../../GLOSSARY.md`; the rules are contract clauses C-3, C-5, C-6 and C-17
(`../../../CLAUDE.md`, section 8).

## Why this exists
A globe thermometer measures the equilibrium of radiative *and* convective
exchange at the globe surface — not Tmrt. Recovering Tmrt requires the air
temperature, the air speed at the globe, and the globe's diameter and
emissivity.

**Passing Tg as Tmrt is a silent error**: the number stays in range and passes
every plausibility check, but the resulting index is wrong. This skill makes
the conversion an explicit, declared step.

## When to trigger
Whenever field data includes a globe temperature, or the user describes
measurements taken with a globe or black-globe thermometer. Do **not** trigger
when Tmrt is already a mean radiant temperature (declare
`tmrt_source: measured`) or came from simulation (`tmrt_source: simulated`).

## Preconditions (inputs)
Simultaneous, co-located `tg`, `ta` and the air speed **at the globe**, and the
diameter and emissivity of the globe actually used. **There is no default
instrument**: a 0.05 m globe and a 0.15 m globe give different Tmrt from the
same reading. If the diameter or the emissivity is not known, ask for it. Only
where the user or the task allows it, continue on the ISO 7726 reference globe
(0.15 m, 0.95) by assuming it explicitly; the result is then marked as assumed.

## Procedure
Normally handled inside `weather-prep`: declare `tmrt_source: globe`, supply
`tg` with `globe_diameter` and `globe_emissivity`, and the conversion runs with
the air speed at the height of the globe — the reading itself when the
anemometer is at that height, otherwise an estimate from the backend's wind
profile, disclosed as such — and records the reading, the instrument and the
convection regime for the report's provenance chain.

The conversion takes the larger of the natural- and forced-convection
coefficients and reports which of the two applied (`ISO7726-natural` or
`ISO7726-forced`).

For a standalone conversion, run **from this skill's directory** (the `scripts/` path is relative to the skill folder, per Claude skills convention):

```bash
python scripts/globe_to_tmrt.py --tg 40 --ta 34 --v 1.2 --diameter 0.05 --emissivity 0.95
python scripts/globe_to_tmrt.py --tg 40 --ta 34 --v 1.2 --diameter 0.15 --assume-default globe_emissivity
```

Without the instrument nothing is converted; the open points are printed and
the exit status is 3:

```bash
python scripts/globe_to_tmrt.py --tg 40 --ta 34 --v 1.2
```

## Output (postconditions)
Tmrt in degree C, the convection regime that applied, and the instrument
parameters with their status, so that a reader can repeat the conversion.

## Failure handling
- Exit status 3: the diameter or the emissivity is not declared. Ask.
- `GlobeConversionError` (exit status 1): non-physical globe parameters, a
  negative air speed, or a combination that yields a non-physical radiant
  flux. No fallback value is ever returned.

## Validation hook
Any index computed from the converted Tmrt must pass `thermal-validation`
(`../../../CLAUDE.md`, section 6).

## Version history
- 0.3.0 — no default instrument; the convection regime is reported; the
  larger-coefficient rule is stated (the code has applied it since 0.2.x);
  inside `weather-prep` the air speed is the one at the height of the globe.
- 0.1.0 — initial version.
