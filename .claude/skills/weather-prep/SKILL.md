---
name: weather-prep
description: >-
  Normalise raw weather data into well-formed inputs before any thermal-index
  computation. Use this first whenever the user provides weather records, CSV
  columns, or loosely-typed meteorological values to be evaluated — it maps
  field names, establishes the reference conditions and units of the
  measurement, derives the wind speed each index needs, and returns the open
  points when something has to be asked instead of assumed.
version: 0.3.0
backends: [biometeo==0.5.2]
inputs: [raw weather record; reference conditions wind_height(m) sensor_height(m) tmrt_source(measured|globe|simulated); for a globe reading tg(degreeC) globe_diameter(m) globe_emissivity(-); optional units instrument_range assume_defaults evidence]
outputs: [ThermalInputs (Ta RH Tmrt; wind at 1.1 m and at 10 m; reference conditions with status); or the list of open points]
---

# weather-prep — input normalisation

Turns loosely-typed weather input into the canonical `ThermalInputs` used by
every calculation skill. It runs before anything else in the pipeline. Terms
are defined in `../../../GLOSSARY.md`; the rules it applies are contract
clauses C-1 to C-12 and C-22 (`../../../CLAUDE.md`, section 8).

weather-prep asks **"can valid inputs be built, and is everything they depend
on known?"** It does not judge whether a value is physically plausible; that
belongs to `thermal-validation`.

## Reference conditions (C-5, C-6, C-7)
Five things describe the measurement behind a record. Each one that applies
must be declared:

| key | meaning |
|---|---|
| `wind_height` (m) | height of the wind measurement |
| `tmrt_source` | `measured` (already Tmrt), `globe` (supply `tg`; converted here with the ISO 7726 globe equation, see `globe-to-tmrt`) or `simulated` |
| `sensor_height` (m) | height of the temperature, humidity and globe sensors |
| `globe_diameter` (m) | diameter of the globe actually used — globe readings only |
| `globe_emissivity` | emissivity of that globe — globe readings only |

**Nothing is filled in for you.** If one of them is missing, nothing is
prepared: the script prints the open points and exits with status 3. There are
two ways forward:

- ask the user for the value and declare it (status `declared`; `verified` if
  the record also names the evidence under `evidence`);
- only where the user or the task allows it, name the parameter in
  `assume_defaults` — the documented default is then used (wind height 1.1 m,
  sensor height 1.1 m, globe diameter 0.15 m, emissivity 0.95), its status is
  `assumed_default`, and the report discloses it. `tmrt_source` has no default
  value: it can be named in `assume_defaults` only for a record that gives a
  value as Tmrt and no globe temperature, and that value is then taken as a
  measured Tmrt. A globe reading always has to be declared.

## Wind (C-1, C-2, C-3)
Pass the wind speed **as measured** together with `wind_height`. PET and mPET
are computed from the wind at 1.1 m, UTCI from the wind at 10 m; this skill
derives both from the reading with the backend's own `biometeo.v1m_cal` and
records each conversion for the report. Do not convert the wind yourself. A
globe reading is converted with the air speed at the height of the globe
(`sensor_height`): the reading itself when the anemometer is at that height,
otherwise the reading brought to that height by the same conversion and marked
in the report as an estimate. It is never converted with the 10 m value.

## Units (C-10, C-11, C-12)
Values are expected in degree C, %, m/s and m. A unit can be labelled, in
`"units": {"Ta": "K"}` or as `"ta_unit": "K"`. Two labelled units are
converted, and the conversion is disclosed: kelvin for the air, globe and mean
radiant temperature, and millimetres for the globe diameter. Any other label
comes back as an open point (status 3). Without a label nothing is converted
and nothing is guessed.

## Instrument range (C-8, C-9)
`"wind_speed_min": 0.9` (m/s) declares the lower limit of the anemometer. A
reading below it is computed as given and flagged in the report.

## When to trigger
Whenever raw weather data enters the pipeline. Every calculation skill depends
on its output, so it precedes `mpet`, `pet` and `utci`.

## Preconditions (inputs)
A record (dict/row) with air temperature, relative humidity and wind speed
under a recognised spelling, plus either a mean radiant temperature or a globe
temperature, and the reference conditions above. Personal parameters are
optional; the framework's defaults are used for those not given, and the
report marks each as declared or default (C-22).

## Procedure
1. Map spellings to canonical fields; convert labelled units on the whitelist.
2. Establish the reference conditions; stop with the open points if any is
   missing.
3. Derive the wind at 1.1 m and at 10 m; convert a globe reading to Tmrt.
4. Return a `ThermalInputs`.

Run **from this skill's directory** (the `scripts/` path is relative to the skill folder, per Claude skills convention):

```bash
python scripts/prep_weather.py --json '{"air_temperature":34,"humidity":65,"tmrt":55,"tmrt_source":"measured","wind_speed":1.2,"wind_height":1.1,"sensor_height":1.1}'
python scripts/prep_weather.py --json '{"ta":30,"rh":60,"tg":40,"v":1.0,"tmrt_source":"globe","globe_diameter":50,"globe_emissivity":0.95,"wind_height":10,"sensor_height":1.1,"units":{"globe_diameter":"mm"}}'
```

The same record without its reference conditions is not prepared; the open
points are printed and the exit status is 3:

```bash
python scripts/prep_weather.py --json '{"air_temperature":34,"humidity":65,"tmrt":55,"wind_speed":1.2}'
```

## Output (postconditions)
A `ThermalInputs` instance ready for computation, carrying the reference
conditions with their status, the wind in both frames, and the list of
conversions and assumptions the report has to disclose.

## Failure handling
- Open points (`ClarificationRequired`, exit status 3): an undeclared reference
  condition or a unit label that is not converted. Ask; do not guess.
- `WeatherPrepError` (exit status 1): a required value is missing or not
  numeric, or a declaration cannot be used.

## Validation hook
weather-prep produces *inputs*. Whether they are physically possible, and every
check on computed results, is done by `thermal-validation`
(`../../../CLAUDE.md`, section 6).

## Version history
- 0.3.0 — reference conditions carry a status and are never filled in
  silently; wind derived at 1.1 m and at 10 m; unit labels with a whitelist of
  two conversions; instrument range.
- 0.2.0 — added wind-height conversion and Tmrt provenance declaration.
- 0.1.0 — initial version.
