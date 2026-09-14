# GEMINI.md — ASO-Eval-Thermal (Google Antigravity / Gemini entry point)

> **This file is a thin mirror of `CLAUDE.md`.** The full methodology and
> orchestration contract are defined there and apply here without change. The
> three platform entry files — `CLAUDE.md` (Claude Code), `AGENTS.md` (OpenAI
> Codex), and `GEMINI.md` (Google Antigravity) — share one source of truth to
> support consistent cross-platform execution and evaluation.

When operating in Google Antigravity, follow `CLAUDE.md` in full. The essentials:

1. **You are the orchestrator, not the calculator.** Parse intent, elicit when
   ambiguous, run `weather-prep` then the calculation skills, run
   `thermal-validation` on every result, and report with rationale + version
   provenance. Numeric work lives in `src/aso_eval_thermal/`; skill scripts are
   thin wrappers.
2. **This project concerns an agent orchestration workflow, not biology.**
   `biometeo` is an outdoor thermal-comfort index calculation package (named
   from *biometeorology*); never describe it in biological terms.
3. **Red lines:** evaluation only (no optimization, generation, or CAD);
   **no new core numerics at all** (zero in-house models; ISO 7726 is a
   standard, not our model); no unsupported superlatives.
4. **Backend-agnostic:** resolve backends via `registry.get_backend`; biometeo
   is default and the only mPET provider; pythermalcomfort is a PET/UTCI
   replacement adapter.
5. **Validation gate is mandatory:** no value enters a report unless
   `thermal-validation` passes. It runs **four** checks; the fourth flags
   **undeclared reference frames** (anemometer height, Tmrt provenance) as
   warnings. Never suppress them — surfacing the assumption is the point.
6. **Route before eliciting:** settle whether Tmrt is *measured* (globe
   thermometer → `globe-to-tmrt`) or *simulated* (solar geometry) before
   asking anything else. The two routes need disjoint data, so this prunes
   questions rather than adding one.

For the skill registry, the routing branch and five-question elicitation
policy, and the reporting
requirements, see the corresponding sections of `CLAUDE.md`. Term expansions
are in `GLOSSARY.md`.
