# Quickstart — one evaluation, end to end

All values in this file are **synthetic example inputs**, not field observations.
Expected numbers are for biometeo 0.5.2 in the environment of
`requirements-lock.txt`.

## A. Through the deterministic core

Run this after `pip install -r requirements-lock.txt && pip install --no-deps -e .`
(see README §2). It follows the contract the skills implement:
prepare → pre-computation validation → compute → post-computation validation →
report. Values are displayed only from the validated report.

```python
import json
from aso_eval_thermal import (
    ThermalIndex, prepare, compute_many, validate, build_report, build_failure_report,
)
from aso_eval_thermal.interfaces import ThermalInputs
INDICES = [ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI]

# 1. Globe route, all reference frames declared -------------------------------
inp = prepare({
    "Ta": 32.0, "RH": 55.0, "v": 1.5,           # air temperature [°C], RH [%], wind [m/s]
    "tg": 38.0, "tmrt_source": "globe",         # a globe reading, not Tmrt
    "globe_diameter": 0.05, "globe_emissivity": 0.95,
    "wind_height": 1.1,                         # anemometer height [m]
})
print("Tmrt from the globe reading:", round(inp.Tmrt, 3))          # 60.141
pre = validate(inp, [])                                             # pre-computation validation
print("pre-computation gate:", pre.passed, "| findings:", len(pre.findings))   # True | 0
res = compute_many(INDICES, inp)
gate = validate(inp, res)                                           # post-computation validation
print("post-computation gate:", gate.passed, "| findings:", len(gate.findings))  # True | 0
report = build_report(inp, res, gate, rationale="quick start: globe route, all frames declared")
for row in report["results"]:                                       # values from the validated report
    print(row["index"], row["value"], row["backend"], row["backend_version"])
# mPET 40.741 biometeo 0.5.2 / PET 43.261 biometeo 0.5.2 / UTCI 39.7207 biometeo 0.5.2 (unrounded report values)
print("framework_version:", report["framework_version"])            # 0.2.9
print(json.dumps(report["inputs"]["reference_frames"], indent=2))
# {"globe_diameter_m": 0.05, "globe_emissivity": 0.95, "tmrt_source": "globe", "wind_height_m": 1.1}

# 2. Same computation with the reference frames left undeclared ---------------
inp2 = prepare({"Ta": 34.0, "RH": 65.0, "Tmrt": 55.0, "v": 1.2})
pre2 = validate(inp2, [])
res2 = compute_many(INDICES, inp2)
gate2 = validate(inp2, res2)
print("post-computation gate:", gate2.passed, "|", [(f.check, f.severity) for f in gate2.findings])
# True | [('reference_frame', 'warning'), ('reference_frame', 'warning')]
report2 = build_report(inp2, res2, gate2, rationale="quick start: frames undeclared")
print([(row["index"], row["value"]) for row in report2["results"]])
# [('mPET', 41.261), ('PET', 42.931), ('UTCI', 41.89)]
# The values are reportable, but the two warnings — wind height and Tmrt
# provenance not declared — travel with them in report2["validation"].

# 3. An implausible input is blocked before any backend call ------------------
bad = ThermalInputs(Ta=30.0, RH=650.0, Tmrt=45.0, v=1.0)
gate3 = validate(bad, [])                                           # pre-computation validation fails
failure = build_failure_report(bad, gate3, rationale="quick start: implausible RH")
print(gate3.passed, failure["status"], failure["results"])
# False validation_failed []
print(gate3.findings[0].message)
# relative humidity = 650 % is outside the physical range [0, 100] %.
```

`build_report` raises `GateFailedError` if it is given a failed gate; the failure
path `build_failure_report` takes no results, so a failure report cannot carry
blocked values.

## B. Through a skill CLI

Each calculation skill wraps the same core and runs the gate before and after the
calculation. From the repository root:

```bash
python .claude/skills/mpet/scripts/compute_mpet.py --ta 32 --rh 55 --tmrt 60.141 --v 1.5
```

prints a JSON report with `status: "ok"`, the mPET value, backend and version,
the framework version and the validation outcome. With an implausible input the
CLI prints a value-free failure report and exits with code 2:

```bash
python .claude/skills/mpet/scripts/compute_mpet.py --ta 30 --rh 650 --tmrt 45 --v 1.0; echo "exit $?"
```

## C. Through an agent (illustrative transcript)

The transcript below shows the intended agentic use of the same synthetic
condition as case 2 above. Open this directory in Claude Code, OpenAI Codex or
Google Antigravity; the entry file (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`) is the
contract the agent follows.

**Researcher:**
> How hot does it feel at the plaza in the afternoon? I want numbers I can put
> in a report.

**Agent** *(request is ambiguous → triggers `intent-elicitation`; routes first,
then the slots What / Where / When / Success, none of which has a safe default)*:
> First, one branching question, because it decides what else I need to ask:
>
> **How will the radiant environment be established?**
> - **Measured** — you have a globe thermometer reading, or a Tmrt sensor.
>   Then I need the globe's diameter and emissivity and the anemometer height,
>   and I need *nothing* about coordinates, date, cloud or sky view factor.
> - **Simulated** — Tmrt is derived from solar geometry. Then I need coordinates,
>   date and time, cloud cover, radiation and sky view factor. This route is
>   materially less accurate than a measured Tmrt, and the report must say so.
>
> Then: **What** index (mPET / PET / UTCI / all three)? **Where** — which site,
> for interpreting the result? **When** — season and hour? **Success** — is
> there a threshold, or is this descriptive?
> "For a report" → I'll treat fidelity as **final**, not screening.

**Researcher:**
> All three indices. I already have the radiant temperature — a synthetic example
> representing a summer-afternoon condition: air temp 34 °C, humidity 65 %, mean radiant temp
> 55 °C, wind 1.2 m/s. Descriptive, no threshold.

**Agent** *(measured route → `weather-prep` → pre-computation `thermal-validation`
→ `mpet` + `pet` + `utci` → post-computation `thermal-validation` → report)*:
> **Validation: PASS, with two warnings** (framework 0.2.9). Ranges, physical
> bounds and cross-indicator spread (1.7 °C) are all fine, so the values below
> are reportable. But two reference frames were not declared, so I cannot
> confirm them:
>
> | Index | Value | Backend |
> |---|---|---|
> | mPET | **41.26 °C** | biometeo 0.5.2 |
> | PET | 42.93 °C | biometeo 0.5.2 |
> | UTCI | 41.89 °C | biometeo 0.5.2 |
>
>
> - **Wind height** — I assumed 1.2 m/s is the speed at 1.1 m. If the wind was
>   measured at another height, it must be converted to the framework's
>   reference height before interpretation.
> - **Tmrt provenance** — I assumed 55 °C is a true mean radiant temperature.
>   If it is a *globe* reading, it must be converted first (ISO 7726), and using
>   the wrong globe diameter can materially change the converted Tmrt.
>
> Neither is an error — you may well have supplied correct values. But I have
> recorded both as **stated assumptions** rather than silently adopting them.
> Tell me the two frames and I will recompute with them declared.

**Researcher:**
> The anemometer was at 1.1 m and that's a real Tmrt, not a globe reading.

**Agent:**
> Re-run with `wind_height=1.1` and `tmrt_source="measured"`: same values,
> **validation clean, no warnings**. The numbers are now reportable with the
> frames you declared recorded in the report (framework 0.2.9, biometeo 0.5.2).
>
> **Decision rationale:** ambiguous request → routing branch (measured) →
> five-question elicitation; you specified all three indices, a point condition
> (no site geometry needed on the measured route), and final fidelity. Two
> reference frames were initially undeclared, flagged as warnings, then
> declared by you and recorded. All values passed the gate — report them with
> the backend and framework versions above.
