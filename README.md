# ASO-Eval-Thermal v0.2.9

## 1. What is this?

ASO-Eval-Thermal is a **semantic-contract-based agent orchestration framework**,
demonstrated on outdoor thermal comfort. A deterministic backend does every
calculation (biometeo 0.5.2 for mPET, PET and UTCI; pythermalcomfort 4.0.2 as a
replacement backend for PET and UTCI). The agent does the rest: it interprets the
request, elicits what is missing, routes to the right skills, declares the
measurement reference conditions, runs the validation gate and assembles a report
that carries provenance and a decision rationale.

The method is the contract and the skills: `CLAUDE.md` (the orchestration
contract and Claude Code entry point, mirrored by `AGENTS.md` for OpenAI Codex and
`GEMINI.md` for Google Antigravity), `contract/` (the six-component semantic
contract, the elicitation protocol and the skill template) and `.claude/skills/`
(seven skills). The Python package `src/aso_eval_thermal/` is the deterministic
core the skills wrap: backend adapters, input preparation with reference-frame
declaration, the four-check validation gate and the report API.

This repository is the framework used for the manuscript *"Operationalizing
outdoor thermal comfort methodology for AI agents: A semantic-contract architecture
and evaluation of reliability, reproducibility, and auditability"* (Chen and Tsai,
in preparation for submission to *Building and Environment*). It is the executable
method, not a reproduction package for the manuscript's experiments (see §8).

## 2. How do I install it?

```bash
git clone https://github.com/NingShiangChen/aso-eval-thermal.git && cd aso-eval-thermal
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-lock.txt      # exact versions of the manuscript analysis environment (includes pytest)
pip install --no-deps -e .                # the framework itself; dependencies come from the lock
pip check
```

Tested on macOS 15.6 (Intel x86_64) with Python 3.12.4. `requirements-lock.txt` is
the frozen environment in which the manuscript analyses were run; `requires-python
>= 3.12` follows from the pinned SciPy 1.18.0. biometeo 0.5.2 is distributed as
platform wheels only. On a platform where the lock does not resolve, `pip install -e
'.[dev]'` lets pip choose compatible numba and llvmlite versions; such an
environment has not been checked against the manuscript results.

## 3. How do I run a teaching example?

`examples/01_quickstart.md` walks through one complete evaluation with clearly
synthetic inputs: input → `weather-prep` → `globe-to-tmrt` → index computation →
validation → report, followed by a warning case (undeclared reference frames) and
a gate-failure case. The shortest form, through the deterministic core:

```python
from aso_eval_thermal import ThermalIndex, prepare, compute_many, validate, build_report

# Synthetic example values, not field observations.
inp = prepare({"Ta": 32.0, "RH": 55.0, "v": 1.5,
               "tg": 38.0, "tmrt_source": "globe",          # a globe reading, converted per ISO 7726
               "globe_diameter": 0.05, "globe_emissivity": 0.95,
               "wind_height": 1.1})
pre = validate(inp, [])                                     # pre-computation validation of the prepared inputs
assert pre.passed, pre.findings
res = compute_many([ThermalIndex.MPET, ThermalIndex.PET, ThermalIndex.UTCI], inp)
gate = validate(inp, res)                                   # post-computation validation (mandatory gate)
report = build_report(inp, res, gate, rationale="quick start: globe route, all frames declared")
for row in report["results"]:                               # values are read from the validated report
    print(row["index"], row["value"], row["backend"], row["backend_version"])
```

Expected with biometeo 0.5.2: Tmrt 60.14 °C from the globe reading; mPET 40.741 °C,
PET 43.261 °C, UTCI 39.7207 °C (report values are unrounded); both validations pass with no findings; the report's
`inputs.reference_frames` records the four declared frames and `framework_version`
is `0.2.9`.

## 4. How does an agent use the contract and the skills?

Open this directory in Claude Code (reads `CLAUDE.md`), OpenAI Codex (`AGENTS.md`)
or Google Antigravity (`GEMINI.md`) and ask for an evaluation in natural language,
supplying the weather inputs. The entry file is the orchestration contract: it
lists the seven skills and when each triggers, the red lines, the elicitation
policy (establish the Tmrt route first, then the five questions), the mandatory
four-check validation gate and the reporting requirements.

- `contract/semantic-contract.md` defines the six components every `SKILL.md`
  instantiates (identity and trigger, capability and backend, inputs, outputs,
  procedure, validation hook).
- `contract/elicitation-protocol.md` is the specification behind `intent-elicitation`.
- Each skill directory holds its `SKILL.md` and thin CLI wrappers over the core, e.g.

```bash
python .claude/skills/mpet/scripts/compute_mpet.py --ta 32 --rh 55 --tmrt 60.141 --v 1.5
```

prints a validated JSON report; on a failed gate the calculation CLIs print a
value-free failure report and exit with code 2.

## 5. How do I run the tests?

```bash
python -m pytest -q        # 65 tests, including one smoke test per skill script
```

## 6. What are the known limitations?

This release is the code as used for the manuscript; behaviour is unchanged so
that the reported results correspond to it. Users should know:

- `build_report` trusts the `GateReport` it is given and does not re-validate.
  When scripting the core, call `validate` on the same inputs and results
  immediately before `build_report`; the skill CLIs do this.
- Input sanity checks ranges but not finiteness: a `NaN` input passes, and `work`
  is not range-checked.
- The pythermalcomfort PET adapter uses a fixed `met = 1.37` and the upstream
  defaults for age, weight, height and sex, whatever person is declared.
- The pythermalcomfort UTCI adapter receives the framework's 1.1 m wind speed;
  pythermalcomfort documents a 10 m input. UTCI values are therefore values under
  the framework's 1.1 m convention.
- When globe diameter or emissivity is not declared, `weather-prep` fills the ISO
  defaults (0.15 m, 0.95) into the declaration record without a warning. Declare
  the instrument's values explicitly.
- The skill CLIs do not pass `wind_height` and `tmrt_source` from `weather-prep`
  to the index scripts; complete reference-frame provenance is available on the
  Python API path.
- `compute_many` raises on a backend refusal (for example UTCI outside the
  0.5–17 m/s wind envelope) instead of returning the remaining indices; compute
  indices individually when one may be refused.
- `tmrt_source="simulated"` expects an externally computed Tmrt; no skill wraps
  `biometeo.Tmrt_calc`.
- The original `weather-prep` skill description and implementation differ in two
  documented respects: the globe route can be prepared without a pre-existing
  Tmrt, and the implementation does not perform general-purpose unit conversion.
  This wording is retained to preserve the manuscript contract version.

## 7. Which version corresponds to the manuscript?

| Framework version | Used for |
|---|---|
| **v0.2.9** (this repository; private commit d39ed02) | main manuscript analyses, except the cross-platform and cross-model runs noted below |
| v0.2.1 (private commit 81df43c; available on request) | cross-platform and cross-model runs |

This repository is the full-framework configuration (called C4 in the manuscript).
See `docs/VERSION-MAP.md`.

## 8. How do I cite it, and how do I obtain unpublished research materials?

Cite the software with `CITATION.cff` (GitHub's *Cite this repository*). Release
v0.2.9 is archived on Zenodo: DOI 10.5281/zenodo.22745955 (all versions:
10.5281/zenodo.22745954). The manuscript citation will be added on publication. Backends: biometeo — Chen (2023),
*Scientific Reports*, 10.1038/s41598-023-47388-y; pythermalcomfort — Tartarini and
Schiavon (2020), *SoftwareX*, 10.1016/j.softx.2020.100578. Licence: Apache-2.0.

Experimental definitions and scripts, field measurements, and archived run
records are not part of this executable-method repository and are available from
the authors on request (ningshiangchen@gmail.com). Field photographs and site
base maps are not distributed.
