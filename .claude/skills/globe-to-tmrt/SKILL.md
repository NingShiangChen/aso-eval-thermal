---
name: globe-to-tmrt
description: >-
  Convert a measured black-globe temperature into mean radiant temperature
  (Tmrt) using ISO 7726. Use this whenever the user has field measurements from
  a globe thermometer, mentions "globe temperature", "black globe", "Tg", or
  supplies measured data intended for thermal-index calculation — a globe
  reading is NOT Tmrt and passing it directly produces a plausible but wrong
  result.
version: 0.1.0
backends: []
inputs: [tg(degreeC), ta(degreeC), v(m/s at globe), globe_diameter(m), globe_emissivity(-)]
outputs: [Tmrt(degreeC), declared provenance]
---

# globe-to-tmrt — measured globe temperature to Tmrt

Converts a black-globe thermometer reading into **Tmrt** (mean radiant
temperature) via the ISO 7726 globe-to-Tmrt conversion implemented by the
deterministic core. Term authority:
`../../../GLOSSARY.md`.

## Why this exists
A globe thermometer measures the equilibrium of radiative *and* convective
exchange at the globe surface — not Tmrt. Recovering Tmrt requires air
temperature, air speed at the globe, and the globe's diameter and emissivity.

**Passing Tg as Tmrt is a silent error**: the number stays in range and passes
every plausibility check, but the resulting index is wrong. This skill exists to
make the conversion an explicit, declared step.

## When to trigger
Trigger whenever field data includes globe temperature, or whenever the user
describes measurements taken with a globe/black-globe thermometer. Do **not**
trigger when Tmrt is already a true mean radiant temperature (declare
`tmrt_source: measured`) or came from simulation (`tmrt_source: simulated`).

## Preconditions (inputs)
Simultaneous, co-located `tg`, `ta`, and air speed **at the globe**. The globe's
actual `diameter_m` and `emissivity` should be recorded from the instrument;
defaults are the ISO standard globe (0.15 m, 0.95) and must not be assumed
silently for a non-standard instrument.

## Procedure
Handled inside `weather-prep`: declare `tmrt_source: globe` and supply `tg`;
the conversion runs automatically and records its parameters. For a standalone
conversion:

Run **from this skill's directory** (the `scripts/` path is relative to the skill folder, per Claude skills convention):

```bash
python scripts/globe_to_tmrt.py --tg 40 --ta 34 --v 1.2
```

## Output (postconditions)
Tmrt in degree C, plus the declared conversion parameters carried into the
report so a reader can reproduce the conversion.

## Failure handling
Raises `GlobeConversionError` on non-physical globe parameters, negative air
speed, or an input combination that yields a non-physical radiant flux. Never
returns a fallback value.

## Validation hook
Any index computed from the converted Tmrt MUST pass `thermal-validation`,
whose `reference_frame` check additionally verifies that Tmrt provenance was
declared at all. (See `../../../CLAUDE.md` §7.)

## Version history
- 0.1.0 — initial version; ISO 7726 conversion.
