# Glossary — ASO-Eval-Thermal

Single source of truth for every codename and abbreviation used in this
repository. Any document expands a term on first use, then may use the short
form; this table is the authority.

## Framework terms

| Term | Full name | Meaning in this project |
|---|---|---|
| **ASO** | Agentic Skill Orchestration | The research framework: an agent orchestrates versioned skills to perform a domain task. |
| **ASO-Eval-Thermal** | ASO – Evaluation Layer – Thermal | This repository: the evaluation layer of ASO, demonstrated on outdoor thermal comfort. |
| **ASO-Val** | ASO – Validation Layer | The physical-consistency validation stage; here realised as the `thermal-validation` skill. |
| **Semantic contract** | — | The structured interface specification governing how the orchestrator invokes skills (see `contract/semantic-contract.md`). |
| **SKILL.md** | — | A structured markdown file defining one agent capability; the versioned, peer-reviewable methodological artifact. |
| **CLAUDE.md / AGENTS.md / GEMINI.md** | — | Platform entry + project methodology files for Claude Code / OpenAI Codex / Google Antigravity. Thin mirrors of one source. |
| **Capability interface** | — | The abstract backend contract (`interfaces.py`) that makes computational backends swappable. |
| **Adapter** | — | A concrete wrapper implementing the capability interface around one backend library. |

## Thermal-comfort indices (the demonstration domain)

| Term | Full name | Note |
|---|---|---|
| **mPET** | modified Physiological Equivalent Temperature | A supported thermal index. Within the pinned backends implemented by this framework, mPET is provided only by `biometeo` 0.5.2. |
| **PET** | Physiological Equivalent Temperature | Served by either backend; used to demonstrate adapter swappability. |
| **UTCI** | Universal Thermal Climate Index | Served by either backend. |
| **Tmrt** | mean radiant temperature | An **input** to mPET/PET, not an output of them. Two routes, needing disjoint data: **measured** (globe thermometer → ISO 7726) or **simulated** (solar geometry → `biometeo.Tmrt_calc`). The measured route carries less uncertainty; the simulated route must disclose its greater uncertainty (see `contract/elicitation-protocol.md`). |
| **Globe temperature** | — | Black-globe thermometer reading [degree C]. With air temperature and wind speed it converts to Tmrt per ISO 7726; the usual point-scale measurement basis for Tmrt. |
| **ISO 7726** | ISO 7726:1998 | Thermal-environment instrumentation standard; specifies the globe-temperature → Tmrt conversion implemented in `weather/globe.py` and exposed as the `globe-to-tmrt` skill. Globe **diameter and emissivity are parameters**, not constants: the standard globe is 0.15 m; smaller globes (for example 0.05 m) are common in field instruments and must be declared. |
| **SVF** | Sky View Factor | Fraction of visible sky at a point, 0–1. An input to the **simulated** Tmrt route only; the measured route does not need it, because a globe thermometer already integrates the surrounding geometry physically. |
| **OmegaF** | (biometeo parameter) | The sky-view-factor slot in biometeo's `Tmrt_calc` (clear sky = 1.0). Open as a parameter since 0.5.x. Relevant to the simulated Tmrt route only; this framework does not wrap `Tmrt_calc` (see README, *Known limitations*). |

| **Reference frame** | — | The measurement basis a number is expressed in — anemometer height, or whether a temperature is globe or radiant. Frame errors are in-range and invisible to bounds checking, so the gate requires the frame to be **declared**. |

## Tools and backends

| Term | Full name | Note |
|---|---|---|
| **biometeo** | — | **Outdoor thermal-comfort index calculation package** (Chen 2023, *Scientific Reports*). Default, swappable backend. Its name derives from *biometeorology* — the study of how atmospheric conditions affect human thermal physiology. **It has nothing to do with biology.** |
| **pythermalcomfort** | — | Thermal-comfort model library (Tartarini & Schiavon 2020). Replacement adapter for PET/UTCI; does not provide mPET. |
| **RayMan** | — | Desktop tool (Matzarakis) that also computes mPET — so the "only biometeo" statement is scoped to the pinned Python backends of this framework. Optional comparison only, **not** ground truth: biometeo's `GlobalRadiation_Tmrt` derives from RayMan's own source, so the two are not independent implementations. |
| **MCP** | Model Context Protocol | Vendor-agnostic protocol for connecting agents to tools. |

## A note on "bio"

To state it once, unambiguously: **this project is about agent workflows, not
biology.** The `biometeo` package computes outdoor human thermal-comfort
indices; "bio" refers to *biometeorology*, a branch of atmospheric science
concerned with weather's effect on the human heat balance. No biological
modelling, data, or methods are involved anywhere in this repository.
