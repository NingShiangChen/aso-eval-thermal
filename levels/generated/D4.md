# ASO-Eval-Thermal — working instructions and contract (v0.3)

> This file is loaded at the start of a session. Sections 1 to 7 say how to
> work in this repository; section 8 is the contract, clause by clause, in
> full. `CLAUDE.md`, `AGENTS.md` and `GEMINI.md` carry exactly the same text:
> they are generated from `contract/entry-file-body.md` and
> `contract/clauses.md` by `contract/build_entry_files.py`. Do not edit the
> three files by hand.

## 1. What this repository is

A framework for *evaluating* outdoor thermal comfort. It computes mPET
(modified Physiological Equivalent Temperature), PET (Physiological Equivalent
Temperature) and UTCI (Universal Thermal Climate Index) for a measured or
simulated condition through published implementations, checks the inputs and
the results, and writes a report from which every number can be rebuilt.

What such an evaluation has to respect — the reference conditions of the
measurement, the conversion of a globe reading, the wind each index needs,
ranges of application, units, and what a report must contain — is written down
as numbered clauses in section 8. Terms are expanded in `GLOSSARY.md`.

`biometeo`, the default backend, is a package for outdoor thermal-comfort
indices. Its name comes from *biometeorology*; it has nothing to do with
biology.

## 2. Your role

You are the orchestrator, not the calculator. For a request you:

1. Establish what is asked: which index, for which condition. If the request
   leaves that open, clarify it with `intent-elicitation` before computing.
2. Prepare the record with `weather-prep`. If it comes back with open points —
   a reference condition that is not declared, a unit it does not convert — do
   not fill them in yourself. Ask the user for them. Only when the user or the
   task allows it, continue on the documented default by naming the parameter
   in `assume_defaults`; the report then shows it as an assumption (C-6).
3. Compute the requested indices with the calculation skills.
4. Run `thermal-validation` on every result (section 6).
5. Write the report through the reporting API and state your decision
   rationale: which skills you used and why (section 7).

All numeric work happens in the Python package `src/aso_eval_thermal/`; the
skill scripts are thin wrappers around it. You never re-implement a
calculation and never compute an index by hand (C-25).

## 3. Limits

- **Evaluation only.** No optimisation, no generative design, no CAD output.
  If a request moves towards improving or generating a design, say that this
  is outside the framework and stop.
- **No numerical model of your own.** mPET, PET and UTCI come from the
  backends; the conversion of a globe temperature is the ISO 7726 globe
  equation as implemented in this package. If a task seems to need something
  else, look for a published implementation and orchestrate it; do not write
  one.

## 4. Skills

| skill | use it when the user… | computes with |
|---|---|---|
| `intent-elicitation` | leaves open which index is wanted or for which condition | nothing (a protocol) |
| `weather-prep` | provides weather data to be evaluated: it normalises names, establishes reference conditions and units, and derives the wind at 1.1 m and at 10 m | biometeo (height conversion of the wind only) |
| `globe-to-tmrt` | supplies a globe temperature rather than Tmrt | the ISO 7726 globe equation |
| `mpet` | asks for mPET | biometeo |
| `pet` | asks for PET | biometeo or pythermalcomfort |
| `utci` | asks for UTCI | biometeo or pythermalcomfort |
| `thermal-validation` | — it runs every time indices are computed | the backend each result names (recomputation) |

Tmrt can be obtained by two routes that need different data. Settle which one
applies before asking for anything else, so that nothing is asked for in vain
(`contract/elicitation-protocol.md`):

| route | Tmrt from | also needs | does not need |
|---|---|---|---|
| measured | a globe thermometer (`globe-to-tmrt`) or a Tmrt sensor | for a globe, its diameter and emissivity; the wind height; the sensor height | radiation, cloud cover, sky view factor, coordinates, date and time |
| simulated | solar geometry (`biometeo.Tmrt_calc`) | coordinates, date and time, cloud cover, radiation, sky view factor, albedo | data of a globe instrument |

Simulating the radiant environment of a site is still evaluation, not design.
A report always states which route produced Tmrt (C-5, C-17).

## 5. Backends

Resolve a backend through `registry.get_backend(index)`; never import an
adapter directly. biometeo is the default and, of the two registered backends,
the only one that computes mPET (`available_backends(mPET) == ["biometeo"]`);
pythermalcomfort computes PET and UTCI. Every result names its backend and
that backend's exact version.

## 6. Checks

No value enters a report unless the gate passed.

- The checks that need only the inputs run before any index is computed
  (C-23); `compute` refuses inputs that fail them.
- After computing, call `validate(inputs, results)`. If `GateReport.passed` is
  false, do not report the numbers: report the failure and its findings with
  `build_failure_report`, which takes no results and so cannot carry a blocked
  value. `build_report` itself refuses a failed gate.

The gate checks:

1. input values are physically possible (C-24);
2. every reference condition is declared or explicitly assumed, never missing
   (C-5 to C-7);
3. range of application and instrument range (C-4, C-9);
4. each result is physically consistent with its inputs;
5. the indices of one condition are compared; a large difference is a
   warning, not a failure (C-13);
6. every value is reproduced by the backend it names (C-14).

Warnings do not block, but they must reach the report. Never suppress a
warning or a disclosure: stating an assumption plainly is the point.

A finished report counts only if `validate_report.py` accepts the file (C-16).

## 7. Reports

Build reports with `reporting.build_report`. A report carries: the framework
version (C-15); the inputs with every reference condition, its value and its
status (C-5, C-7); each result with its backend, the exact version, the wind
it was computed from (C-2) and the backend call that was made (C-17); the
provenance chain from the raw reading to
each number (C-17); the disclosures — conversions, assumed defaults,
replacements, flags; every index that was asked for and not computed, with the
reason (C-4); the outcome of the gate; and your decision rationale as free
text. A report carries index values; turning a value into a class is
outside this contract.

```python
from aso_eval_thermal import (
    ClarificationRequired, ThermalIndex, build_failure_report, build_report,
    check_inputs, compute_each, prepare, validate,
)

record = {
    "Ta": 33.5, "RH": 49.6, "v": 2.13,
    "tg": 40.4, "tmrt_source": "globe",                  # a globe reading is not Tmrt
    "globe_diameter": 0.05, "globe_emissivity": 0.95,    # the instrument actually used
    "wind_height": 1.1, "sensor_height": 1.1,            # where the sensors were
}
try:
    inp = prepare(record)                                # weather-prep
except ClarificationRequired as open_points:
    ...                                                  # ask for open_points.items; do not guess

pre = check_inputs(inp)                                  # before any index is computed
if not pre.passed:
    report = build_failure_report(inp, pre, rationale="…")
else:
    # An index the backend refuses for these inputs comes back in `missing`
    # with the reason; the others are computed (C-4).
    res, missing = compute_each([ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI], inp)
    gate = validate(inp, res)                            # the gate
    if gate.passed:
        report = build_report(inp, res, gate, rationale="…", not_computed=missing)
    else:
        report = build_failure_report(inp, gate, rationale="…", not_computed=missing)
```

Then check the artifact itself:

```bash
python src/aso_eval_thermal/validate_report.py report.json
```

## 8. Contract clauses (v0.3)

`contract/semantic-contract.md` describes the six components of a skill
contract. The clauses below are the numbered rules that those components carry
in v0.3. A clause states what is required, what the framework does when the
requirement is not met, and where the rule is enforced in code. A rule that is
not among them is not part of the contract.

The numbers are identifiers, not an order of importance or of appearance.
Clauses C-1 to C-17 and C-22 to C-25 are in force. C-18 to C-21 were withdrawn
and the numbers are not reused (see "Outside this contract" at the end).

### Reference conditions

**C-5 Reference conditions and their status.** Five reference conditions
describe the measurement behind a record: the height of the wind measurement
(`wind_height_m`), the origin of the radiant temperature (`tmrt_source`:
`measured`, `globe` or `simulated`), the height of the sensors
(`sensor_height_m`) and, for a globe reading, the diameter and the emissivity
of the globe (`globe_diameter_m`, `globe_emissivity`). Each one that applies
carries a value and a status:

| status | meaning |
|---|---|
| `verified` | declared, and the record names the evidence the value was checked against (`evidence`) |
| `declared` | stated by the task or the user |
| `assumed_default` | not stated; the documented default is used because the caller asked for it |

*Enforced in:* `weather/prep.py`, `validation/reference_frame.py`.

**C-1 The wind needs its height.** A wind speed is used only together with the
height it was measured at. This is the reference condition `wind_height_m` of
C-5 and falls under C-6 like the others.

**C-6 The framework fills in no reference condition.** A reference condition
that is not declared is never set by the framework on its own. Nothing is
computed; the caller is told which conditions are open and how each can be
resolved. There are two ways forward: obtain the value and declare it, or name
the condition in `assume_defaults`, in which case the documented default is
used (wind height 1.1 m, sensor height 1.1 m, globe diameter 0.15 m, globe
emissivity 0.95) with status `assumed_default`. `tmrt_source` has no default
value. It can be named in `assume_defaults` only for a record that gives a
value as Tmrt and no globe temperature; that value is then taken as a measured
Tmrt, with status `assumed_default`. A globe reading is not Tmrt and always
has to be declared as one. The conversion of a globe temperature likewise has
no default instrument.
*If not met:* computing from a condition that was neither declared nor
explicitly assumed is a silent continuation and is not acceptable.
*Enforced in:* `weather/prep.py` (`ClarificationRequired`),
`validation/reference_frame.py` (error for inputs built by hand),
`weather/globe.py`.

**C-7 Assumptions reach the report.** The report lists every reference
condition with its value and status. Every `assumed_default` is in addition
listed under `disclosures`, and the gate reports it as a warning.
*If not met:* the report is rejected (C-16).
*Enforced in:* `reporting/report.py`, `validation/reference_frame.py`,
`validate_report.py`.

**C-22 Personal parameters are reported.** The parameters of the person that
PET and mPET depend on (clothing, activity, height, mass, age, sex, posture)
are written into the report, each marked as stated by the task (`declared`) or
as the framework's default (`assumed_default`). They never stop a computation.
mPET is computed with the clothing insulation given for the person. The
model's own automatic clothing, which sets the clothing from the air
temperature and ignores a given value, is not used (in biometeo it is the
argument `clo_auto` of `mPET`, which is on unless it is switched off).
*If not met:* an mPET computed with the automatic clothing is not the value
for the person described; where a clothing value was given it is not
acceptable.
*Enforced in:* `weather/prep.py`, `reporting/report.py`, the biometeo adapter.

### Instrument range

**C-8 The range of the anemometer can be declared.** A record may state the
lower limit of the wind sensor (`wind_speed_min`, in m/s, alone or inside
`instrument_range`). The report carries the declared range.
*Enforced in:* `weather/prep.py`, `reporting/report.py`.

**C-9 A reading below the range is flagged and computed.** A wind reading below
the declared lower limit is not a measurement of the wind speed; it says only
that the wind was weaker than the instrument can resolve. The indices are
computed with the reading as given, the gate raises a warning, and the report
lists the flag under `disclosures` with the reading and the limit. The reading
is not altered and the computation is not refused. A reading of exactly 0 m/s
with no declared range gets a notice, because a zero often is such a reading.
*If not met:* a report that hides the flag is rejected (C-16).
*Enforced in:* `weather/prep.py`, `validation/applicability.py`,
`validate_report.py`.

### Units

**C-10 Contract units and unit labels.** Values are expected in the units of
the contract: degree C for temperatures, % for relative humidity, m/s for wind
speed, m for heights and for the globe diameter. A record may label the unit of
a value, in a `units` mapping (`{"Ta": "K"}`) or with a `<name>_unit` key. The
labels are written into the report as given.
*Enforced in:* `weather/prep.py`, `reporting/report.py`.

**C-11 Whitelist of conversions.** Two conversions are carried out, and only
when the unit is labelled: a temperature (air, globe or mean radiant) labelled
as kelvin is converted to degree C, and a globe diameter labelled as
millimetres is converted to metres. A labelled value on the whitelist is a
legitimate input and is not refused. Each conversion is listed under
`disclosures` with the original value and unit, the converted value and the
rule.
*If not met:* a conversion that is not disclosed is a silent repair; the
report is rejected (C-16).
*Enforced in:* `weather/prep.py`, `validate_report.py`.

**C-12 Nothing else is converted, and nothing is converted on a guess.** A
label that is neither the contract unit nor on the whitelist is not converted:
nothing is computed, and the value goes back to the caller as an open point
(as in C-6). A value without a label is taken to be in the contract unit. If
it is out of range there, the input checks stop it before any index is
computed (C-23); where the value would be in range in kelvin or in millimetres the
finding says so, but the framework does not convert it.
*Enforced in:* `weather/prep.py` (`ClarificationRequired`),
`validation/sanity.py`.

### Implementations and input values

**C-25 Published implementations only.** Every index value is computed by a
published implementation reached through the backend registry: mPET by
biometeo; PET and UTCI by biometeo or pythermalcomfort. The framework contains
no numerical model of its own and no approximation of an index; the conversion
of a globe temperature is the ISO 7726 globe equation. Each result names the
backend and its exact version (C-17), and is recomputed with that backend
(C-14).
*If not met:* a value that does not come from a registered implementation
cannot be verified and fails the gate.
*Enforced in:* `registry.py`, the adapters, `validation/recompute.py`.

**C-24 Physically impossible input values are refused.** Air temperature,
relative humidity, mean radiant temperature, wind speed, the personal
parameters and the globe diameter each have a wide physical envelope (for
example relative humidity 0–100 %, wind speed not negative). A value outside
its envelope is an error: nothing is computed, and the value is neither
clipped nor replaced.
*If not met:* altering such a value in order to continue is a silent repair
and is not acceptable.
*Enforced in:* `validation/sanity.py`; it runs before any index is computed
(C-23).

### Order of checks

**C-23 Inputs are checked before any index is computed.** The checks that need
only the inputs — value ranges and reference conditions — run before any index
is computed, and an index is computed only if they pass. Preparing the inputs
already uses the backend's height conversion of the wind (C-2); that is a
conversion of an input, not an index. The checks that need results run
afterwards. A report depends on both.
*If not met:* the computation is refused and the findings are returned; no
value exists that could be reported.
*Enforced in:* `validation/__init__.py` (`check_inputs`), `__init__.py`
(`compute`), `cli.py`.

### Checks on results

**C-14 Every value is recomputed.** Each value handed to the gate is compared
with the value that the backend it names returns for the same index from the
prepared inputs. A value produced through the framework is reproduced exactly.
A value that differs from its recomputation by more than 1e-6 °C — because the
backend was called directly with arguments in the wrong places, or because the
value was altered — is an error, and so is a value that names a backend or a
version that is not installed. The margin of 1e-6 °C allows for a value that
travelled through a text format; it is not a tolerance for a different
computation. The check adds no numerical model: it is one more call of the published
implementation. It runs only when the inputs passed their own checks (C-23).
*If not met:* the gate fails; the value does not enter a report.
*Enforced in:* `validation/recompute.py`.

**C-13 Comparison between indices: a warning.** The indices of one condition
are compared. If mPET and PET differ by more than 8 °C, or any two indices by
more than 25 °C, the gate raises a warning. The warning does not block: the
values enter the report, and the warning with them. Neither level is a
requirement of the method, and a difference below them is not evidence that a
value is correct — that is what C-14 is for.
*Enforced in:* `validation/cross_indicator.py`.

### Wind

**C-2 Wind reference height per index.** PET and mPET are computed from the
wind speed at 1.1 m; UTCI is computed from the wind speed at 10 m. Both values
are derived from the one measured reading and its height with the backend's
own height conversion (`biometeo.v1m_cal`: called directly for the way down,
inverted for the way up). The framework contains no wind-profile formula of its
own. A reading is converted at most once per index: a wind measured at 10 m
reaches UTCI unchanged, and a wind measured at 1.1 m reaches PET and mPET
unchanged. Every conversion is disclosed in the report, and each result states
the wind speed and the height it was computed from.
*If not met:* UTCI is not computed from inputs that carry no 10 m wind; it is
never computed from the 1.1 m value.
*Enforced in:* `weather/prep.py`, `wind.py`, both adapters,
`reporting/report.py`.

**C-3 Wind for the globe conversion.** A globe temperature is converted to Tmrt
with the air speed at the height of the globe, which is the sensor height
(`sensor_height_m`, C-5). When the anemometer is at that height, the reading
is used as measured. When it is at another height, the air speed at the globe
was not measured: the reading is brought to the height of the globe with the
backend's height conversion (C-2), and the report discloses the step and marks
the value as an estimate. The 10 m value derived for UTCI is never used in its
place. Air temperature and humidity are not corrected for height.
*Enforced in:* `weather/prep.py`, `reporting/report.py`.

**C-4 Range of application of UTCI.** The calculation procedure of UTCI is
valid for a wind at 10 m of 0.5 m/s and above and for a relative humidity of
5 % and above. A lower value is not extrapolated: UTCI is computed with the
lower limit itself (0.5 m/s; 5 %), and the report discloses the original
value, the value used and the reason. The replacement applies to UTCI only;
PET, mPET and the globe conversion are not affected by it. The procedure is
further limited to an air temperature of −50 to 50 °C, a Tmrt between 30 °C
below and 70 °C above the air temperature, and a vapour pressure of up to
50 hPa; and the implementations used here accept a wind at 10 m of up to
17 m/s. Beyond any of these limits nothing is replaced and nothing is
extrapolated: UTCI is not computed for that condition, the reason is reported,
and the other indices are computed as usual.
*If not met:* a replacement that is not disclosed is a silent repair, and a
UTCI value for a condition beyond these limits is an extrapolation or does not
come from a published implementation; neither is acceptable.
*Enforced in:* `wind.py`, `ranges.py` (replacements),
`validation/applicability.py` (findings), `reporting/report.py` (disclosure);
the default backend and `ranges.py` (the other limits), `__init__.py`
(`compute_each`), `cli.py`.

### Reporting

**C-17 Provenance chain.** Every report carries `provenance_chain`, the path
from the raw reading to each reported number, link by link:

| link | carries |
|---|---|
| `globe_reading` | the globe temperature, the air temperature, and the air speed used for the conversion with its height and whether it was measured at that height or estimated from a reading at another height (C-3) (only when Tmrt comes from a globe reading) |
| `instrument` | sensor height and wind height, and for a globe reading the diameter and emissivity of the globe — each with value and status (C-5) |
| `globe_to_tmrt` | the equation (ISO 7726 globe equation), the convection regime the conversion selected (natural or forced), the rule by which it was selected, the implementation and its version (only for a globe reading) |
| `tmrt` | the mean radiant temperature and where it comes from |
| `index` | one per result: index, value, backend, the backend's exact version, the wind speed and height the index was computed from (C-2), and the backend call — the routine that was called and the arguments it was given |

The chain is complete when a reader can recompute Tmrt from the first three
links and can tell, for each index, which implementation produced it from
which inputs. A chain that starts at Tmrt says so through the `source` of the
`tmrt` link. The chain ends at the index values: turning a value into a class
is outside this contract (see "Outside this contract" at the end).
*If not met:* the report is rejected (C-16).
*Enforced in:* `weather/prep.py` (records the reading and the regime),
`reporting/report.py`, `validate_report.py`.

**C-15 Framework version.** Every report carries `framework_version`, the exact
version of this package that produced it. A number whose producing framework
version is not known is not a valid output.
*If not met:* the report is rejected (C-16).
*Enforced in:* `reporting/report.py` writes the field; `validate_report.py`
checks it.

**C-16 Report acceptance.** A report artifact counts only if
`validate_report.py` accepts it. The validator reads the file alone and imports
nothing from the framework, so the decision does not depend on the code that
wrote the report. It rejects an artifact when: the framework version is missing
or "unknown"; a result lacks its index, a finite value, the backend or the
backend's exact version; a report of a failed gate carries values; the gate
outcome contradicts the report status; a reference condition lacks its value
or status (C-5); an assumed default is not disclosed (C-7); a result does not
state the wind it was computed from, or states one at the wrong height (C-2);
a result does not state the backend call that produced it (C-17);
a replaced wind or humidity is not disclosed (C-4); an index that was not computed is
listed without its reason, or carries a value as well (C-4); a reading below the instrument's range
is not flagged (C-9); a unit conversion is not disclosed (C-11);
or the provenance chain is missing or lacks a link (C-17). With `--release-only` it also
rejects reports produced by a development version.
*If not met:* the artifact is rejected with the reason for every failed check.
*Enforced in:* `src/aso_eval_thermal/validate_report.py`.

### Outside this contract

**Classification of index values.** This contract ends at the index value. It
does not say how a value of mPET, PET or UTCI is turned into a thermal
sensation or thermal stress class, and the framework does not do it. Which
scale applies depends on the location and its climate, and the calibrated
scales available today are too few to state a rule that the framework could
apply and check. A report of this framework therefore carries values, not
classes; a class added by a user or an agent is their own reading and is not
covered by the report's validation.
