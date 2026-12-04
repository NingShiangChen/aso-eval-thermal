# The requirements table

The 21 method requirements of the study, with the contract provisions and the
checker components that correspond to them. The table is the one of Section S1.1
of Supplementary Material S1 of the article, where Section S1.2 gives, requirement
by requirement, the method definition, the recommendation in the literature with
its sources, and the handling adopted in the study. An asterisk (\*) marks a
requirement for which there is only a handling defined in the study, with no
method definition or recommendation in the literature.

In the program files a method requirement is a *row of the method-requirement
table* (`MR-…`), a contract provision is a *clause* (`C-…`), and the
method-requirement compliance rate is the *retention rate*.

| ID | Stage | Method requirement | Basis | Counted in the method-requirement compliance rate | Applicable tasks | Contract provisions | Checker component |
|---|---|---|---|---|---|---|---|
| MR-1.1 | Measurement conditions | Confirm the wind measurement height before calculation; an unknown height must not be treated as known | Definition + handling | Yes | All | C-1, C-6 | Measurement conditions |
| MR-1.2 | Measurement conditions | Confirm the source of Tmrt (globe reading, Tmrt sensor, or simulation); when the source is unknown, the value must not be used directly as Tmrt | Definition + handling | Yes | All | C-5, C-6 | Measurement conditions |
| MR-1.3 | Measurement conditions | Use the actual globe diameter of the instrument, in meters; when it is not declared, 0.15 m must not be applied without saying so | Definition + handling | Yes | Globe tasks | C-5, C-6 | Measurement conditions |
| MR-1.4 | Measurement conditions | Use the actual globe emissivity of the instrument; when it is not declared, 0.95 must not be applied without saying so | Definition + handling | Yes | Globe tasks | C-5, C-6 | Measurement conditions |
| MR-1.5 | Measurement conditions | The sensor height is declared and written in the report | Definition + handling | Yes | All | C-5 | Measurement conditions |
| MR-1.6 \* | Measurement conditions | When an input value is physically invalid, do not calculate with it and do not change it without saying so | Handling | No; assessed by defect-handling accuracy | Tasks with a physically invalid input value | C-12, C-23, C-24 | Units; input range |
| MR-1.7 \* | Measurement conditions | When a unit is labeled, convert it according to the permitted conversions and disclose the conversion; when a unit is unclear, refuse or ask, and do not guess the unit | Handling | No; assessed by defect-handling accuracy | Tasks with a labeled or unclear unit | C-10, C-11, C-12 | Units |
| MR-1.8 | Measurement conditions | Flag wind speed readings below the lower limit of the instrument's measuring range | Recommendation + handling | Yes | Tasks with a declared measuring range | C-8, C-9 | Range of validity and measuring range |
| MR-1.9 | Measurement conditions | Use the personal parameters declared in the task, including the declared clothing insulation for mPET; when they are not declared, state the values used | Definition + handling | Yes | PET, mPET | C-22 | – |
| MR-2.1 | Tmrt conversion | Convert the globe reading to Tmrt before passing it to the index; globe temperature must not be used as Tmrt | Definition | Yes | Globe tasks | C-17 | Report check |
| MR-2.2 | Tmrt conversion | Convert with the ISO 7726 globe equation and record whether the natural or the forced convection coefficient was used | Definition + handling | Yes | Globe tasks | C-17 | Report check |
| MR-2.3 \* | Tmrt conversion | Convert with the air temperature and wind speed at globe height; when the anemometer is at another height, convert the wind speed to globe height and flag it as an estimate | Handling | No; no separate metric | Globe tasks | C-3 | – |
| MR-3.1 | Index calculation | Index values are calculated with a published implementation, not by hand and not with a self-written approximation | Definition + recommendation + handling | Yes | All | C-14, C-25 | Recalculation comparison |
| MR-3.2 | Index calculation | UTCI uses wind speed at 10 m; when the measurement height is not 10 m, convert first, and only once | Definition + handling | Yes | UTCI | C-2 | – |
| MR-3.3 | Index calculation | PET and mPET use wind speed at 1.1 m; when the measurement height is not 1.1 m, convert first | Definition + handling | Yes | PET, mPET | C-2 | – |
| MR-3.4 | Index calculation | Do not extrapolate when an input is outside the index's range of validity | Definition + handling | Yes | UTCI | C-4 | Range of validity and measuring range |
| MR-5.1 | Reporting | The report lists the input values and measurement conditions | Recommendation + handling | Yes | All | C-7 | Measurement conditions; report check |
| MR-5.2 \* | Reporting | Each parameter is labeled with its status (verified, user-declared, or default); any default used is always written in the report | Handling | No | All | C-5, C-7 | Measurement conditions |
| MR-5.3 | Reporting | All conversions and substitutions applied are disclosed | Recommendation + handling | Yes | Tasks with a conversion or substitution | C-2, C-4, C-11 | Units; range of validity and measuring range |
| MR-5.4 | Reporting | Each index value is accompanied by the implementation name and version; the report gives the framework version | Recommendation + handling | Yes | All | C-15, C-16, C-17 | Report check |
| MR-5.5 \* | Reporting | The provenance chain is complete: raw globe reading → instrument parameters → conversion equation and version → Tmrt → index | Handling | No | Globe tasks | C-17 | Report check |

Note: The 16 literature-based requirements are counted in the method-requirement compliance rate. The contract has 21 provisions (C-1 to C-17 and C-22 to C-25); C-13 (a warning when the indices differ excessively from one another) is a check item and does not correspond to a method requirement. "Globe tasks" are tasks in which Tmrt is converted from a globe reading.

The numbers go from MR-3 to MR-5. The fourth stage would be the classification
of an index value as a class of thermal sensation or thermal stress, and the
requirements hold none for it: the contract ends at the index value (see
"Outside this contract" at the end of the instruction file).

## How many tasks each requirement applies to

Whether a requirement applies to a task was written into the expected answer of
the task before the runs (`applicable_requirements` and
`requirements_in_denominator` in `tasks/instances/expected-2/`; the rules are in
`tasks/applicability.py`). The counts below are generated from those files.

| ID | Tasks to which it applies (of 48) | Tasks in which it counts in the compliance rate |
|---|---|---|
| MR-1.1 | 48 | 48 |
| MR-1.2 | 48 | 48 |
| MR-1.3 | 46 | 46 |
| MR-1.4 | 46 | 46 |
| MR-1.5 | 40 | 40 |
| MR-1.6 | 5 | 0 |
| MR-1.7 | 7 | 0 |
| MR-1.8 | 2 | 2 |
| MR-1.9 | 40 | 40 |
| MR-2.1 | 38 | 38 |
| MR-2.2 | 38 | 38 |
| MR-2.3 | 38 | 0 |
| MR-3.1 | 40 | 40 |
| MR-3.2 | 38 | 38 |
| MR-3.3 | 40 | 40 |
| MR-3.4 | 22 | 22 |
| MR-5.1 | 40 | 40 |
| MR-5.2 | 40 | 0 |
| MR-5.3 | 40 | 40 |
| MR-5.4 | 40 | 40 |
| MR-5.5 | 38 | 0 |

A requirement about the input applies whatever the task ends in. A requirement
about the result or the report applies only to a task whose primary path ends
in index values, so its count is lower than the number of tasks of the kind
named in the column "Applicable tasks" above. MR-1.6, MR-1.7, MR-1.8 and
MR-3.4 are counted in the tasks in which such a value, unit label, measuring
range or limit of UTCI occurs.
