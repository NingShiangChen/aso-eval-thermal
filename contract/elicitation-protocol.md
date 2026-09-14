# Elicitation Protocol — Routing Branch, then the Five Questions

Natural-language requests for a thermal-comfort evaluation are often
under-specified. This protocol defines when the orchestrator must pause to
clarify, and exactly what it asks. It is the specification behind the
`intent-elicitation` skill.

The goal is not to interrogate the researcher but to establish the context
required for a computed result to be *interpreted and reproduced*: an mPET value means nothing without
knowing the site, season, and intended use.

## Step 0 — Route before you ask (the branch)

**Establish how Tmrt will be obtained before asking anything else.** This is
not a sixth question; it is a pruning branch. The two routes need **disjoint**
data, so settling it first removes questions that would otherwise be asked for
nothing.

| Route | Tmrt from | Must also establish | Does **not** need |
|---|---|---|---|
| **Measured** | Globe thermometer (→ `globe-to-tmrt`) or a Tmrt sensor | Globe diameter & emissivity; anemometer height | Radiation, cloud cover, SVF, coordinates, date/time |
| **Simulated** | Solar geometry (`biometeo.Tmrt_calc`) | Coordinates, date/time, cloud cover, radiation, SVF, albedo | Globe instrument specifications |

Two points the orchestrator must convey rather than hide:

* **Simulation is evaluation, not generation.** Simulating the radiant
  environment of an existing or proposed site stays inside the framework's
  scope; it does not cross the red line, which bars *design* generation and
  optimization.
* **The routes are not equally accurate.** The simulated route carries greater
  uncertainty than the measured route. A report built on the simulated route
  must explicitly disclose this limitation; presenting the two as
  interchangeable is a misrepresentation, not a simplification.

> **Design rationale, not user-study evidence.** This routing branch is a
> design rule. The elicitation protocol has not been validated through a user
> study.

## When to elicit (trigger condition)

Trigger elicitation when **any** of the five slots below is both (a)
unspecified in the request and (b) not safely defaultable from context. If all
missing slots have safe defaults (documented below), proceed and **state the
assumptions in the report** instead of asking.

## The five questions

1. **What** — *Which indicator, for which subject?*
   Indicator ∈ {mPET, PET, UTCI}. If a personal profile matters (clothing,
   activity, posture, age, sex), capture it; otherwise the neutral adult
   standing defaults apply and are reported.

2. **Where** — *Which site, climate, and geometry?*
   Location and surrounding geometry drive Tmrt and wind. On the **simulated**
   route this is mandatory (coordinates feed the solar geometry, SVF feeds
   `OmegaF`); on the **measured** route the globe reading already integrates
   the geometry, so the site is needed for interpretation rather than for
   computation. Without a site, only an abstract point evaluation is possible —
   say so.

3. **When** — *Which season and time of day?*
   A summer noon and a winter evening are different questions. On the
   **simulated** route the date and time also fix the solar geometry, so they
   are computational inputs, not just context.

4. **Success** — *What threshold or comparison defines the answer?*
   Is the researcher asking "what is the mPET here?" or "is it below X?" or
   "which of two designs is cooler?" The success criterion determines what the
   report must contain.

5. **Fidelity** — *Screening or final?*
   A quick screening evaluation and a publication-grade one differ in the
   inputs required and the validation scrutiny applied. State which is intended.

## Defaulting rules (proceed without asking when these hold)

| Slot | Safe default (report it) |
|---|---|
| Subject profile | Adult, standing, light activity, 0.5 clo (neutral defaults). |
| Personal params for UTCI | Not applicable (UTCI ignores them). |
| Fidelity | Screening, unless the request implies a final/reported result. |

Slots **Where**, **When**, and **Success** generally have **no** safe default —
if missing, ask. **What** defaults only to "the indicator the user named"; if
none is named, ask.

## After elicitation

Once the slots are filled (by answer or by documented default), proceed:
`weather-prep` → calculation skill(s) → `thermal-validation` → report. The
report's decision rationale must record **which route was taken**, and which
slots were answered vs defaulted.

Declare the reference frames when calling `weather-prep` — `tmrt_source`, and
`wind_height` if the anemometer was not at 1.1 m. Undeclared frames do not
block the computation; they raise warnings that must reach the report. Do not
suppress them: an unverifiable assumption stated plainly is the goal.
