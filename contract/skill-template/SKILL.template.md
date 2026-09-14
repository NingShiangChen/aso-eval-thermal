---
name: <skill-name>
description: >-
  <One line: what it computes AND when to trigger it. Write the trigger
  assertively to combat under-triggering, e.g. "Use this whenever the user
  asks for X, mentions Y, or needs Z — even if they don't say 'X' explicitly.">
version: 0.1.0
backends: [<backend==version>, ...]   # or [] for protocol-only skills
inputs: [<field(unit)>, ...]
outputs: [<quantity(unit)>, ...]
---

# <Skill Name>

> One-paragraph statement of what capability this skill provides and how it fits
> the orchestration. Expand any codename on first use (authority: `GLOSSARY.md` at the repository root).

## When to trigger
<The contract "Identity/trigger" component in prose: the situations that should
invoke this skill, and situations that should NOT (to avoid over-triggering).>

## Preconditions (inputs)
<Required and optional inputs with units. What must be true before running.
Note that parseability is enforced by weather-prep and physical plausibility by
thermal-validation — this skill assumes prepared inputs.>

## Procedure
<Ordered steps, each a call into the deterministic core src/aso_eval_thermal/.
The script in ./scripts/ is a thin wrapper; it never re-implements numerics.>

```bash
python scripts/<script>.py --help
```

## Output (postconditions)
<The produced quantity and its provenance guarantee: every result carries the
backend name and exact version.>

## Failure handling
<What the skill does on bad input or backend error: fail loudly, never return a
silently wrong number.>

## Validation hook
Every result MUST be passed to `thermal-validation` before it is reported. Do
not report a value whose `GateReport.passed` is false. (See `CLAUDE.md` §7 at the repository root.)

## Version history
- 0.1.0 — initial version.
