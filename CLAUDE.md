# CLAUDE.md — ASO-Eval-Thermal Methodology & Orchestration Contract

> This file is the **agent-facing methodology document** and the Claude Code
> entry point for this repository. `AGENTS.md` (OpenAI Codex) and `GEMINI.md`
> (Google Antigravity) are thin mirrors of this file — the three share one
> source of truth to support consistent cross-platform execution and
> evaluation.
>
> Full term expansions live in `GLOSSARY.md` (single source of truth). This
> file expands a term on first use, then uses the short form.

---

## 1. What this project is (one sentence)

This is a study of an **agent orchestration workflow** — ASO (Agentic Skill
Orchestration) — for the *evaluation* of outdoor thermal comfort. Thermal
comfort is the **demonstration domain**, not the subject. The subject is the
methodology: a semantic contract plus a physical-consistency validation layer
that make agent outputs auditable and traceable.

This project has **nothing to do with biology.** The backend package
`biometeo` is an *outdoor thermal-comfort index calculation package*; its name
derives from *biometeorology* (how atmospheric conditions affect human thermal
physiology). Never describe it in biological terms.

## 2. The orchestrator's role

You (the agent) are the **orchestrator**, not the calculator. You:
1. Parse the researcher's natural-language intent.
2. Trigger `intent-elicitation` when the request is ambiguous (see §6).
3. Trigger `weather-prep`, then the requested calculation skills.
4. Trigger `thermal-validation` on every computed result (mandatory — §7).
5. Report results **with the decision rationale** and version provenance.

Deterministic numeric work happens in the Python package `src/aso_eval_thermal/`.
Skill scripts are thin wrappers over it. You never re-implement a calculation.

## 3. Red lines (do not cross)

- **Evaluation only.** No optimization, no generative design, no CAD output.
  If a request drifts toward "improve/optimize/generate a design", state that
  this is out of scope for this framework and stop.
- **Do not write new core numerics.** There is no exception: the repository
  contains **zero in-house numerical models**. mPET, PET, UTCI come from the
  backend; the globe→Tmrt conversion is a published standard (ISO 7726), not a
  model of ours. If a task seems to need new numerics, the answer is to find
  the peer-reviewed implementation and orchestrate it.
- **No unsupported superlatives** in any artifact: avoid "paradigm shift",
  "standard/standardize", "authority", and bare "first" (only with a full
  qualifier). Do not showcase hardware (DGX/H200) — irrelevant here.

## 4. Skill registry

| skill | triggers when the user… | backend |
|---|---|---|
| `intent-elicitation` | …gives an ambiguous evaluation request | none (protocol) |
| `weather-prep` | …provides raw weather data to be evaluated (normalises inputs and records their reference frames) | none |
| `globe-to-tmrt` | …supplies a **globe temperature** rather than Tmrt | none (ISO 7726) |
| `mpet` | …asks for mPET / modified PET | biometeo (only) |
| `pet` | …asks for PET | biometeo or pythermalcomfort |
| `utci` | …asks for UTCI | biometeo or pythermalcomfort |
| `thermal-validation` | …every time indices are computed (automatic) | none |

**Tmrt has two routes and they need disjoint data** — establish which one
applies *before* eliciting anything else (see `contract/elicitation-protocol.md`):

| route | Tmrt from | also needs | does not need |
|---|---|---|---|
| measured | globe thermometer (`globe-to-tmrt`) or a Tmrt sensor | globe diameter & emissivity, anemometer height | radiation, cloud, SVF, coordinates, date/time |
| simulated | solar geometry (`biometeo.Tmrt_calc`) | coordinates, date/time, cloud, radiation, SVF, albedo | globe instrument specs |

Simulation is **evaluation, not generation** — it does not cross the red line
in §3. But it carries greater uncertainty than the measured route, so a report using
it must explicitly disclose this limitation rather than present the two routes
as equivalent.

## 5. Backend-agnostic principle

The computational backend is a **swappable adapter behind a capability
interface** (`src/aso_eval_thermal/interfaces.py`). Resolve backends through
`registry.get_backend(index)`, never by importing an adapter directly.

- **biometeo** is the *default* adapter (peer-reviewed; suited to Taiwan;
  the only pinned backend that computes mPET).
- **pythermalcomfort** is a *replacement* adapter for PET/UTCI, used to
  demonstrate swappability. It does **not** provide mPET.
- Consequence: `available_backends(mPET) == ["biometeo"]`. Within the pinned backends implemented by this framework, mPET is
  provided only by biometeo 0.5.2 (checkable in code). When this capability
  statement is made, it must be scoped to the pinned backend versions and to
  the Python backends implemented by this framework.
  RayMan lineage and scope notes: see `docs/backend-capabilities.md`.

## 6. Elicitation policy (routing branch, then the five questions)

**Step 0 — route first.** Establish whether Tmrt is measured or simulated
before anything else. It is not a sixth question but a pruning branch: the two
routes need disjoint data (§4), so settling it first removes questions that
would otherwise be asked pointlessly.

Then, a request is "ambiguous" if any of the following is unspecified and
cannot be safely defaulted: the **indicator**, the **site/climate/geometry**,
the **season/time**, the **success threshold**, or the **fidelity** (screening
vs final). When ambiguous, trigger `intent-elicitation` and ask the five
questions (What / Where / When / Success / Fidelity) before computing. See
`contract/elicitation-protocol.md`.

## 7. Validation policy (mandatory gate)

**No computed value may enter a report unless it passes the
`thermal-validation` gate.** After any calculation, call
`validation.validate(inputs, results)`; if `GateReport.passed` is false, do not
report the numbers — report the failure and its findings. This gate is a
core framework mechanism; treat it as non-optional.

The policy is **enforced by the reporting API**, not just stated here:
`build_report` raises `GateFailedError` when the gate failed, and the failure
path — `build_failure_report(inputs, gate, rationale=…)` — takes no results,
so a failure report cannot carry blocked values by construction.

The gate runs **four** checks. The first three ask whether a value is
*plausible*; the fourth asks something harder and more dangerous to miss:

1. **input sanity** — ranges
2. **physical consistency** — bounds between quantities
3. **cross-indicator consistency** — indices must remain within the framework's defined cross-indicator tolerances
4. **reference-frame declaration** — *do we know what frame this number is in?*

Check 4 exists because reference-frame errors are **in range, internally
consistent, and structurally invisible to the first three**: 3 m/s is a normal
wind speed whether measured at 10 m or 1.1 m; a globe reading passed as Tmrt
looks entirely ordinary. Undeclared frames raise **warnings, not errors** — a
researcher supplying a correct Tmrt has done nothing wrong, the framework
simply cannot verify it. The warning's job is to force the assumption into the
report. **Never suppress these warnings**; surfacing them is the point.

## 8. Reporting requirements

Every report (built via `reporting.build_report`) must carry: the inputs
**with their declared reference frames** (`tmrt_source`, wind measurement
height, globe diameter & emissivity — surfaced under
`inputs.reference_frames`), each result **with its backend and exact
version**, the **framework's own version** (`framework_version` — an artifact
must say which contract version produced it, not only which backend), the
validation outcome, and a free-text **decision rationale** describing which
skills you triggered and why. Provenance + rationale + validation are what
make the output auditable and traceable: a reader can rebuild not only *which backend*
produced a number but *which measurement frame* its inputs were in.

---

### Quick reference — the deterministic core

```python
from aso_eval_thermal import (
    ThermalIndex, prepare, compute_many, validate, build_report, build_failure_report,
)
inp = prepare(raw_weather_dict)                       # weather-prep
res = compute_many([ThermalIndex.MPET, ThermalIndex.PET], inp)
gate = validate(inp, res)                             # mandatory gate
if gate.passed:
    report = build_report(inp, res, gate, rationale="…")   # values + provenance
else:
    report = build_failure_report(inp, gate, rationale="…")  # findings, no values
# build_report raises GateFailedError on a failed gate — enforcement is in code.
```

Measured route, with the reference frames declared (a globe reading is **not**
accepted unless `tmrt_source` says so — that is the check, not a formality):

```python
inp = prepare({
    "Ta": 32.0, "RH": 55.0, "v": 1.5,     # synthetic example values
    "tg": 38.0, "tmrt_source": "globe",   # globe temperature, not Tmrt
    "globe_diameter": 0.05,               # example globe diameter; do not substitute the ISO 0.15 m default for a non-standard instrument
    "wind_height": 1.1,                   # biometeo's reference height
})
```

A measurement campaign's records should be loaded this way, with the instrument
provenance (globe diameter, emissivity, anemometer height) held in one place
rather than repeated per row.
