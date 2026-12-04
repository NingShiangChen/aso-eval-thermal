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
