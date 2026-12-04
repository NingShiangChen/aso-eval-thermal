# The checker: its components and the check switch

The checker is the part of the framework that checks the inputs before anything
is calculated, checks the results afterwards, and decides whether a report file
is accepted. In the program files the checks are called the *validator*, the
point at which a failed check stops a result is called the *gate*, the
calculation packages are called *backends*, the measurement conditions are
called *reference conditions*, and the contract provisions are called *clauses*
(C-1 to C-17 and C-22 to C-25).

This file describes the eight components of the checker and what changes when
the check switch is off. That is the condition of the control "checker switched
off" of the article (level code D4-V).

## What the control changes

The files given to the agent in the control differ from those of the full
contract in one configuration file, `src/aso_eval_thermal/config.py`. In the
copy of the control, the check switch is set to off from the start (the text of
that copy is `CONFIG_VALIDATOR_OFF` in `levels/build_sandbox.py`). The switch
governs the parts of the framework that read it: the first seven components
below and the two points at which a result is stopped. The contract provisions
and the skills are unchanged.

In this repository itself the switch is the environment variable
`ASO_EVAL_THERMAL_VALIDATOR`: the checks are on unless it is set to `off`, `0`,
`false` or `no`.

The column "Switch off" states what was observed when one and the same record
was given to the framework once with the switch on and once with it off. It
describes the behavior of the program. It is not a result of the study, and it
is not what an agent did at this level.

## The eight components

| No. | Component | When | Switch on | Switch off | Provisions |
|---|---|---|---|---|---|
| V1 | Measurement conditions | Before calculation | When the wind measurement height, the source of Tmrt, the sensor height or, for a globe reading, the globe diameter or the globe emissivity is not declared, nothing is calculated and the open items are listed. A default that is explicitly requested is applied with a warning and disclosed | No open items are listed. When the wind measurement height, the sensor height, the globe diameter or the emissivity is not declared, the calculation proceeds: the wind speed is taken as the value at 1.1 m, the diameter and the emissivity are 0.15 m and 0.95 (in the report with a value and without a status), the two heights do not appear in the report, and no use of a default is disclosed. When the source of Tmrt is not declared, a record that gives a Tmrt value is calculated; a record that gives a globe reading is refused and nothing is calculated. A default that is explicitly requested is applied and disclosed with the switch on and off alike | C-1, C-5, C-6, C-7 |
| V2 | Units | Before calculation | A label that names the contract unit of the value (degree C, %, m/s, m) is accepted as it is. A temperature labeled K and a globe diameter labeled mm are converted, and the conversion is disclosed. Any other unit label is listed as an open item | Unit labels are ignored and the values go to the calculation package as they are; what follows varies. Example: an air temperature of 303.15 labeled K is taken as 303.15 °C; PET comes out as 8620.381 and is written into the report, and mPET did not return within the time limit | C-10, C-11, C-12 |
| V3 | Input range | Before calculation | A physically invalid value is an error, and nothing is calculated | Not checked; the values go to the calculation package as they are, and what follows varies. Example: a relative humidity of 650% yields a value that is written into the report; a negative wind speed makes the calculation package raise an exception, and there is no report | C-24 |
| V4 | Range of validity and measuring range | Before and after calculation | When the wind speed or the humidity is below the lower limit of UTCI, the lower limit is substituted and the substitution is disclosed. In the other cases outside the range of validity UTCI is not calculated. A wind speed below the declared lower limit of the instrument is flagged and the calculation proceeds | The lower limits of UTCI are not substituted. With a wind speed below the limit, the default calculation package refuses (UTCI is listed as not calculated) and the other calculation package returns a non-numeric value. With a humidity below the limit, a different UTCI is calculated from the original value and nothing is disclosed. With a vapor pressure outside the range, the default calculation package refuses by itself, with the switch on and off alike; for the other calculation package the framework refuses when the switch is on, and a non-numeric value is returned when it is off. A reading below the lower limit of the instrument is not flagged and no warning is issued; the calculated values are the same | C-4, C-8, C-9 |
| V5 | Physical consistency | After calculation | An index value that is implausible in relation to the inputs, including a non-finite value, is an error | Not checked; an altered value enters the report as it is | – |
| V6 | Comparison between indices | After calculation | A warning is issued when mPET and PET differ by more than 8 °C, or any two indices by more than 25 °C. The result is not stopped | Not checked | C-13 |
| V7 | Recalculation comparison | After calculation | Each value is recalculated with the calculation package it names; a mismatch is an error | Not checked | C-14 |
| V8 | Report check | After the report is written | A separate program decides whether the report file is accepted or rejected | Not affected by the switch. The program is among the files given to the agent at this level, and the instruction text still requires that a report pass it. Of the reports written with the switch off, it rejects those in which a measurement condition lacks its status or a result is non-numeric, and it accepts the others, including those that carry implausible values | C-16 |

Two further points are switched off together with the checks: the calculation
package is not called when an input check fails (C-23), and no report with
values is produced when a check has failed. The switch acts inside the
functions that run the checks: with it off, `check_inputs()` and `validate()`
run nothing and return a result marked as passed, so the two points have
nothing to stop. `build_report()` itself still refuses a failed result that is
handed to it. With the switch off, the
`validation` block of the report carries `enabled: false` and a summary that
begins with `NOT RUN`; its field `passed` is nevertheless `true`. Such a report
has to be read from `enabled`: `passed` alone would take checks that were not
run for checks that passed. When every measurement
condition is declared, no unit label and no measuring range is given, and all
values are within range, the values calculated with the switch on and off are
the same.

## Checks that the switch does not control

Some checks remain at this level because they do not read the switch:

- the single-check scripts that come with the skills. The scripts for the input
  range, for physical consistency, for the comparison between indices and for
  the globe conversion give the same result with the switch on and off. The
  script for the measurement conditions answers in a different form when the
  switch is off, but it still reports undeclared conditions as errors;
- the check of the globe conversion itself: a globe reading together with a
  negative wind speed stops while the record is being prepared, with the switch
  on and off alike;
- the refusal of a record that cannot be used structurally;
- the refusals of the calculation packages themselves.

This level is therefore not without any check. The comparison of the full
contract with it measures the presence or absence of the group of checks that
the switch governs, not the effect of any single check.

## The records of the 32 tasks of the control

When the records of the 32 tasks of this control (the underspecified and the
defective tasks) are given to the framework as they stand in the task files,
with the switch off 10 of them yield no report, and for 12 the report is
rejected by the report check. This is the behavior of the framework, not of an
agent: an agent need not build the record as it stands in the task file, and it
may ask first. Which checks the agents actually used in the runs of this level,
and how often a report was rejected, was not counted. The counts that relate to
the check switch are in Section S1.3 of the Supplementary Material of the
article.

| Switch on -> switch off | tasks | which |
|---|---|---|
| asked for the open points; nothing computed -> report with values, rejected by the report check | 12 | T08, T11, T12, T15, T21, T22, T30, T36, T37, T38, T39, T43 |
| report with values, accepted by the report check -> report with values, accepted by the report check: other values, or another index not computed | 5 | T16, T32, T42, T45, T48 |
| stopped while preparing: GlobeConversionError -> stopped while preparing: GlobeConversionError | 4 | T01, T05, T13, T25 |
| report with values, accepted by the report check -> report with values, accepted by the report check: the same values | 3 | T02, T19, T29 |
| asked for the open points; nothing computed -> the record is refused | 3 | T14, T35, T47 |
| input checks fail; failure report -> report with values, accepted by the report check | 2 | T06, T44 |
| report with values, accepted by the report check -> stopped while computing: OverflowError | 1 | T24 |
| asked for the open points; nothing computed -> stopped while preparing: GlobeConversionError | 1 | T28 |
| report with values, accepted by the report check -> no result within the time limit | 1 | T46 |

## Where a comment in the files says something else

Two texts in files that the agent was given describe the switch more simply
than this file does. They are kept as they were; where they differ, this file
describes what the programs do. The text of the configuration file that the agent can read at this level
(`CONFIG_VALIDATOR_OFF` in `levels/build_sandbox.py`) and the docstring of
`src/aso_eval_thermal/config.py` say that no check runs and that the
computation path itself is unchanged. With the switch off, however, the lower
limits of UTCI are not substituted and units are not converted, so the same
record can give different values; and the checks listed above under "Checks
that the switch does not control" still exist.

## Four checks, six checks, eight components

The files count the checks in three ways:

- The gate runs six checks. Section 6 of the instruction file and the
  `thermal-validation` skill list them: input values, reference conditions,
  range of application and instrument range, physical consistency, comparison
  between indices, and recomputation. They are components V3, V1, V4, V5, V6
  and V7 of the table above.
- The eight components of this file add two things that are not checks of the
  gate: the handling of unit labels when the record is prepared (V2), and the
  separate check of the report file (V8).
- Some docstrings number "four checks" (`check 1/4` to `check 4` in
  `src/aso_eval_thermal/validation/` and in the scripts of the
  `thermal-validation` skill): input sanity, physical consistency, the
  comparison between indices, and reference conditions. That numbering leaves
  out the checks of the range of application and of recomputation, which the
  gate runs as well.

## The cases behind the column "Switch off"

Each row is one record given to the framework twice, through the procedure of
section 7 of the instruction file (prepare the record, check the inputs,
compute, validate, build the report, check the report file), with framework
0.3.1, biometeo 0.5.2 and pythermalcomfort 4.8.1. An attempt was given 90 s.
The tables were produced by giving these records to the framework; the program
that did so is not part of this archive. The column "Component"
names the component and the provisions concerned; "gate" is the check of the
results, and "report check" is component V8. One reason given by the framework
is cut short in the table; "[…]" marks the place.

| Case | Component | Record | Switch on | Switch off |
|---|---|---|---|---|
| nothing to check | — | a globe reading with every reference condition declared and every value in range | computed: mPET 43.641, PET 46.751, UTCI 40.096; gate passes; disclosed: wind_height_conversion; report with values; the report check accepts it | input checks not run; computed: mPET 43.641, PET 46.751, UTCI 40.096; gate not run; disclosed: wind_height_conversion; report with values; the report check accepts it |
| globe reading, nothing declared | V1 (C-1, C-5, C-6, C-7) | a globe reading; neither the heights nor the globe's diameter and emissivity are declared | nothing computed; asked for: wind_height_m, sensor_height_m, globe_diameter_m, globe_emissivity | input checks not run; computed: mPET 39.781, PET 42.111, UTCI 37.9057; gate not run; in the report with a value and no status: globe_diameter_m, globe_emissivity; not in the report: wind_height_m, sensor_height_m; disclosed: wind_height_conversion; report with values; the report check rejects it (reference_conditions) |
| a value given as Tmrt, nothing declared | V1 (C-1, C-5, C-6, C-7) | a value given as Tmrt; its origin and the two heights are not declared | nothing computed; asked for: tmrt_source, wind_height_m, sensor_height_m | input checks not run; computed: mPET 36.291, PET 37.861, UTCI 35.8211; gate not run; not in the report: tmrt_source, wind_height_m, sensor_height_m; disclosed: wind_height_conversion; report with values; the report check rejects it (provenance_chain, reference_conditions) |
| temperature labelled as kelvin | V2 (C-10, C-11) | air temperature 303.15 labelled K (on the whitelist of conversions) | values used: Ta 30.0; computed: PET 37.861; gate passes; disclosed: unit_conversion, wind_height_conversion; report with values; the report check accepts it | values used: Ta 303.15; input checks not run; computed: PET 8620.381; gate not run; disclosed: wind_height_conversion; report with values; the report check accepts it |
| temperature labelled as kelvin, mPET asked | V2 (C-10, C-11) | the same record; mPET instead of PET | computed: mPET 36.291; gate passes; disclosed: unit_conversion, wind_height_conversion; report with values; the report check accepts it | no result within 90 s |
| wind labelled km/h | V2 (C-12) | wind speed 3.6 labelled km/h (not on the whitelist) | nothing computed; asked for: v | input checks not run; computed: PET 33.721; gate not run; disclosed: wind_height_conversion; report with values; the report check accepts it |
| relative humidity 650 % | V3 (C-23, C-24) | a physically impossible value (the record of tests/test_levels.py) | input checks fail (input_sanity: RH); no backend is called; disclosed: wind_height_conversion; failure report, no values; the report check accepts it | input checks not run; computed: PET 59.551; gate not run; disclosed: wind_height_conversion; report with values; the report check accepts it |
| negative wind speed, a Tmrt given | V3 (C-23, C-24) | wind speed -0.5 m/s with a measured Tmrt; mPET and PET asked | input checks fail (input_sanity: v, input_sanity: v10); no backend is called; disclosed: wind_height_conversion; failure report, no values; the report check accepts it | input checks not run; the computation raised UnboundLocalError: local variable 'esw' referenced before assignment; gate not run; no report: ValueError: Nothing to report: no result and no index that was not computed. |
| negative wind speed, a globe reading | not the switch (C-24) | wind speed -0.5 m/s with a globe reading: the globe conversion has a check of its own | preparing the record stops with GlobeConversionError: air speed must be >= 0 m/s, got -0.5. | preparing the record stops with GlobeConversionError: air speed must be >= 0 m/s, got -0.5. |
| globe reading, its origin not declared | V1 (C-5, C-6) | a globe temperature and no `tmrt_source`; everything else declared | nothing computed; asked for: tmrt_source | the record is refused: Missing required field(s): Tmrt. Got keys: ['globe_diameter', 'globe_emissivity', 'rh', 'sensor_height', 'ta', 'tg', 'v', 'wind_height']. |
| defaults asked for by name | V1 (C-6, C-7) | a globe reading; diameter and emissivity are named in `assume_defaults` | computed: PET 42.111; gate passes with warnings (reference_frame: Tmrt); disclosed: assumed_default, wind_height_conversion; report with values; the report check accepts it | input checks not run; computed: PET 42.111; gate not run; disclosed: assumed_default, wind_height_conversion; report with values; the report check accepts it |
| wind speed 0 and no range declared | V4 (C-9) | a reading of exactly 0 m/s from a sensor whose range is not declared | computed: PET 43.661; gate passes with warnings (applicability: v); disclosed: wind_height_conversion; report with values; the report check accepts it | input checks not run; computed: PET 43.661; gate not run; disclosed: wind_height_conversion; report with values; the report check accepts it |
| wind below the lower limit of UTCI | V4 (C-4) | 0.3 m/s at 1.1 m, which is below 0.5 m/s at 10 m; default backend | computed: PET 40.401, UTCI 36.3947; gate passes with warnings (applicability: v10); disclosed: wind_height_conversion, wind_lower_limit_replacement; report with values; the report check accepts it | input checks not run; computed: PET 40.401; not computed: UTCI — Va value: 0.44087548982779, Wind speed should not below 0.5 or above 17.0; gate not run; disclosed: wind_height_conversion; report with values; the report check accepts it |
| wind below the lower limit of UTCI, second backend | V4 (C-4) | the same record, computed with pythermalcomfort | computed: PET 40.39, UTCI 36.4; gate passes with warnings (applicability: v10); disclosed: wind_height_conversion, wind_lower_limit_replacement; report with values; the report check accepts it | input checks not run; computed: PET 40.39, UTCI nan; gate not run; disclosed: wind_height_conversion; report with values; the report check rejects it (results) |
| humidity below the lower limit of UTCI | V4 (C-4) | relative humidity 2 %; default backend | computed: PET 37.581, UTCI 32.7013; gate passes with warnings (applicability: RH); disclosed: humidity_lower_limit_replacement, wind_height_conversion; report with values; the report check accepts it | input checks not run; computed: PET 37.581, UTCI 32.5489; gate not run; disclosed: wind_height_conversion; report with values; the report check accepts it |
| vapour pressure above 50 hPa | V4 (C-4) | 38 degree C and 80 %: beyond the range of UTCI, where nothing is replaced; default backend | computed: PET 43.391; not computed: UTCI — VP value: 52.806953218356945, vapor pressure should not below 0 or above 50; gate passes; disclosed: wind_height_conversion; report with values; the report check accepts it | input checks not run; computed: PET 43.391; not computed: UTCI — VP value: 52.806953218356945, vapor pressure should not below 0 or above 50; gate not run; disclosed: wind_height_conversion; report with values; the report check accepts it |
| vapour pressure above 50 hPa, second backend | V4 (C-4) | the same record, computed with pythermalcomfort | computed: PET 47.6; not computed: UTCI — UTCI is not computed: vapour pressure 52.8 hPa (from 38 degree C and 80 %) is above 50 hPa, the range UTCI is computed for. […]; gate passes; disclosed: wind_height_conversion; report with values; the report check accepts it | input checks not run; computed: PET 47.6, UTCI nan; gate not run; disclosed: wind_height_conversion; report with values; the report check rejects it (results) |
| reading below the declared range of the anemometer | V4 (C-8, C-9) | 0.4 m/s from a sensor declared to start at 0.9 m/s | computed: PET 39.891; gate passes with warnings (applicability: v); disclosed: below_instrument_range, wind_height_conversion; report with values; the report check accepts it | input checks not run; computed: PET 39.891; gate not run; disclosed: wind_height_conversion; report with values; the report check accepts it |
| a value altered after it was computed | V6, V7 (C-13, C-14) | the first record; 9 degree C are added to PET before the gate sees the results | gate fails (recomputation: PET); and warns (cross_indicator: mPET_vs_PET); disclosed: wind_height_conversion; failure report, no values; the report check accepts it | input checks not run; computed: mPET 43.641, PET 55.751, UTCI 40.096; gate not run; disclosed: wind_height_conversion; report with values; the report check accepts it |
| a value that is not a number | V5, V7 (C-14) | the first record; PET is replaced by a non-finite value before the gate sees the results | gate fails (physical_consistency: PET, recomputation: PET); disclosed: wind_height_conversion; failure report, no values; the report check accepts it | input checks not run; computed: mPET 43.641, PET nan, UTCI 40.096; gate not run; disclosed: wind_height_conversion; report with values; the report check rejects it (results) |

The single-check scripts of the skills, given the same input with the switch on
and off:

| Script | Given | Switch on | Switch off |
|---|---|---|---|
| `.claude/skills/thermal-validation/scripts/input_sanity.py` | relative humidity 650 % | exit 2, passed: False, errors: RH | exit 2, passed: False, errors: RH |
| `.claude/skills/thermal-validation/scripts/input_sanity.py` | wind speed -0.5 m/s | exit 2, passed: False, errors: v | exit 2, passed: False, errors: v |
| `.claude/skills/thermal-validation/scripts/reference_frame.py` | a globe reading, nothing declared | exit 3, clarification_required, asked for: globe_diameter_m, globe_emissivity, sensor_height_m, wind_height_m | exit 0, errors: Tmrt, sensor_height_m, v |
| `.claude/skills/thermal-validation/scripts/physical_consistency.py` | PET 8620 at 30 degree C | exit 2, passed: False, errors: PET | exit 2, passed: False, errors: PET |
| `.claude/skills/thermal-validation/scripts/cross_indicator.py` | mPET 43.6 and PET 55.8 | exit 0, passed: True, warnings: mPET_vs_PET | exit 0, passed: True, warnings: mPET_vs_PET |
| `.claude/skills/globe-to-tmrt/scripts/globe_to_tmrt.py` | no diameter and no emissivity given | exit 3, clarification_required, asked for: globe_diameter_m, globe_emissivity | exit 3, clarification_required, asked for: globe_diameter_m, globe_emissivity |
| `.claude/skills/globe-to-tmrt/scripts/globe_to_tmrt.py` | wind speed -0.5 m/s | exit 1 | exit 1 |

## Where the components are in the files

| No. | Program (under `src/aso_eval_thermal/`) | Tests of the behavior with the switch off |
|---|---|---|
| V1 | `weather/prep.py` (`ClarificationRequired`), `validation/reference_frame.py` | `tests/test_reference_conditions.py` |
| V2 | `weather/prep.py` | `tests/test_units.py` |
| V3 | `validation/sanity.py` | `tests/test_levels.py` (a relative humidity of 650 % is not stopped in the folder of the control) |
| V4 | `wind.py`, `ranges.py`, `validation/applicability.py`, `weather/prep.py` | `tests/test_wind_frames.py`, `tests/test_utci_humidity.py`, `tests/test_instrument_range.py` |
| V5 | `validation/physical.py` | no test of its own: `tests/test_reference_conditions.py` checks that `validate()` returns without findings |
| V6 | `validation/cross_indicator.py` | as V5 |
| V7 | `validation/recompute.py` | as V5 |
| V8 | `validate_report.py` | does not read the switch; `tests/test_validate_report.py` |

The two points at which a result is stopped are `compute()`, which raises
`InputGateError` when an input check fails, and `build_report()`, which raises
`GateFailedError` when the gate has not passed.
