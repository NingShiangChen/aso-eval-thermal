# Changelog

Software changelog of the framework. Version numbers and dates follow the tags of
the private working repository; experiment definitions, analysis scripts and their
outputs are kept there and are available on request.

## [0.2.9] — 2026-09-06 (main manuscript analyses, except the cross-platform and cross-model runs)

No change to calculations, adapters, validation or reporting. Recorded limitation:
the pythermalcomfort PET adapter passes a fixed `met` and the upstream defaults for
age, weight, height and sex (see README, *Known limitations*).

Public-release packaging: documentation and packaging only — installation
instructions, the dependency lock recorded from the analysis environment,
docstrings, the teaching example, citation metadata. Executable code unchanged.

## [0.2.8] — 2026-09-05

No change to framework behaviour. Added `docs/person_reference.md` (what
`work = 80 W` means; the framework's reference person compared with the scales').

## [0.2.7] — 2026-09-05

No change to framework behaviour.

## [0.2.6] — 2026-09-04

No public framework behaviour change.

## [0.2.5] — 2026-09-02

Documentation clarified the relative uncertainty of the simulated Tmrt route. No
framework behaviour change.

## [0.2.4] — 2026-09-02

No change to framework behaviour.

## [0.2.3] — 2026-08-30

No public framework behaviour change.

## [0.2.2] — 2026-07-28

### Changed
- `cross_indicator`: |mPET − PET| > 8 °C is now an **error** (previously a > 15 °C
  warning). Rationale: within the subtropical envelope (Ta 22–38 °C) for which the
  threshold was derived, legitimate gaps stay well below 8 °C, whereas a Tmrt/wind
  argument swap in the backend call pushes the gap above it. The 25 °C three-index
  spread check is unchanged.
- `physical_consistency` rejects non-finite results (pythermalcomfort UTCI returns
  `NaN` below 0.5 m/s, and `NaN` passed every range comparison).

### Added
- Tests for both behaviours.

## [0.2.1] — 2026-07-27 (cross-platform and cross-model runs version)

### Added
- `build_failure_report(inputs, gate, rationale)`: the failure path of the
  reporting API. It takes no results, so a failure report cannot carry blocked
  values.
- `GateFailedError`, raised by `build_report` when `gate.passed` is false.
- Reports carry `inputs.reference_frames` (`tmrt_source`, `wind_height_m`,
  `globe_diameter_m`, `globe_emissivity`).
- RH unit-plausibility warning in input sanity: RH ≤ 1 is flagged as a probable
  0–1 fraction. The gate warns and never converts.
- Skill-script smoke tests; every `SKILL.md` states its working-directory assumption.

### Changed
- The three calculation skill CLIs print a value-free failure report and exit with
  code 2 when the gate fails. Normal reports gain `status: "ok"`.

## [0.2.0] — 2026-07-26

### Added
- `globe-to-tmrt` skill and `weather/globe.py`: ISO 7726 conversion from
  black-globe temperature to Tmrt with explicit globe diameter and emissivity; the
  larger of the natural- and forced-convection coefficients is used and the regime
  is recorded as provenance.
- Reference-frame validation, the gate's fourth check: undeclared anemometer height
  and undeclared Tmrt provenance are warnings that force the assumption into the
  report.
- `weather-prep` accepts `wind_height` (converted to biometeo's 1.1 m reference via
  `v1m_cal`), `tmrt_source` (`measured` | `globe` | `simulated`) and globe
  parameters; declarations are recorded on the prepared inputs.
- Routing branch (Step 0) in the elicitation protocol: measured versus simulated
  Tmrt is established before the five questions.

### Changed
- The validation gate runs before computation as well as after it.
- The "only biometeo computes mPET" statement is scoped to the pinned Python
  backends implemented by the framework (RayMan also computes mPET; biometeo's
  radiation routines derive from RayMan).

### Fixed
- `weather-prep` could not reach the globe conversion because `Tmrt` was a required
  field; the provenance declaration is now resolved before the missing-field check.

### Removed
- `svf-calc` skill and the `svf` subpackage: biometeo 0.5.x exposes `OmegaF`
  and `fisheye_svf`, so the workaround was no longer needed.

## [0.1.0] — 2026-07-19

Initial build: capability interface and backend registry; biometeo (mPET, PET,
UTCI) and pythermalcomfort (PET, UTCI) adapters; `weather-prep`;
`thermal-validation` with three checks; reporting with backend and version
provenance and a decision rationale; seven skills; `CLAUDE.md`, `AGENTS.md` and
`GEMINI.md` from one source; semantic contract, elicitation protocol and skill
template under `contract/`; pinned backends.
