---
name: intent-elicitation
description: >-
  Clarify an ambiguous thermal-comfort evaluation request before computing, by
  asking the five questions (What / Where / When / Success / Fidelity). Use this
  whenever the user's request is missing the indicator, site, season/time,
  success threshold, or fidelity and it cannot be safely defaulted — even if the
  user seems to want an immediate number.
version: 0.3.0
backends: []
inputs: [a natural-language evaluation request]
outputs: [filled intent slots, or documented defaults]
---

# intent-elicitation — the five questions

A protocol skill (no computation) that guarantees an evaluation is
*interpretable and reproducible* before any number is produced. It implements
the five-question protocol defined in `../../../contract/elicitation-protocol.md`.
Terms are defined in `../../../GLOSSARY.md`.

## Step 0 — route before questioning
First establish **where Tmrt comes from**, because the routes need disjoint data:

- **Measured** — globe thermometer (→ `globe-to-tmrt`; needs the globe's
  diameter and emissivity) or a true Tmrt sensor. Also needs the height of the
  wind measurement and of the sensors. Needs **no** radiation, cloud, sky view
  factor, or coordinates.
- **Simulated** — computed from solar geometry; needs coordinates, date/time,
  cloud cover, global radiation, sky view factor, albedo.

Asking a researcher with field measurements for cloud cover is a routing
failure. Both routes are *evaluation* and neither crosses the red line.

## When to trigger
Trigger when **any** required slot is unspecified and not safely defaultable:
1. **What** — which indicator (mPET/PET/UTCI) and subject profile.
2. **Where** — site and climate. Also: **at what height was wind measured?**
3. **When** — season and time of day.
4. **Success** — the threshold or comparison that defines the answer.
5. **Fidelity** — screening vs final/reported.

If all missing slots have safe defaults (subject profile, fidelity), proceed
and record the assumptions instead of asking.

**The reference conditions of a measurement are not such slots.** The height
of the wind measurement, the origin of Tmrt, the sensor height and the globe's
diameter and emissivity have no silent default (contract clause C-6). When
`weather-prep` returns open points, ask for exactly those. Continue on a
documented default only where the user or the task allows it, by naming the
parameter in `assume_defaults`; the report then shows the assumption.

## Preconditions (inputs)
A natural-language request from the researcher.

## Procedure
1. Detect which of the five slots are unfilled.
2. For slots without safe defaults (typically Where/When/Success), ask.
3. For defaultable slots, apply and record the default.
4. Hand the filled intent to `weather-prep` → calculation → validation.

## Output (postconditions)
A set of filled intent slots (by answer or documented default) sufficient to
run and interpret the evaluation.

## Failure handling
If the user declines to specify a non-defaultable slot, state clearly what the
result will and will not mean (e.g. an abstract point evaluation with no site).

## Validation hook
Not applicable directly (no computation), but this skill ensures downstream
results can be meaningfully validated and reported (`../../../CLAUDE.md`, section 2).

## Version history
- 0.3.0 — reference conditions are asked for, never defaulted silently.
- 0.2.0 — added Step 0 routing branch (measured vs simulated Tmrt).
- 0.1.0 — initial version.
