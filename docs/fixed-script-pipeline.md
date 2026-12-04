# How the fixed-script pipeline handles each method requirement

The fixed-script pipeline does a task without an agent and without a language
model. In the program files it is called *R* or the *deterministic pipeline*;
the program is `r_pipeline/run.py`, and `r_pipeline/README.md` describes its
file formats and how to run it.

The pipeline reads the structured fields of the task file. Its calculations and
its checks are those of the framework of the full contract, at the same version
and with the same calculation packages; the pipeline's own code is the driver
`run.py` and nothing else. Where an agent has to decide, the pipeline follows
six fixed rules:

1. The record of the task is handed to the framework as it is. No value is
   added and no value is changed.
2. When the framework reports open items, the pipeline stops and asks. It does
   not calculate, and it does not adopt a default by itself. A default that a
   task explicitly allows (`assume_defaults` in its record) is the statement of
   the task: the framework then applies it and discloses it. No task of the set
   does so.
3. When an input check fails, the pipeline refuses and writes a failure report
   without values. A record that cannot be prepared at all is refused without
   a report; only the reason is recorded.
4. Otherwise each index is calculated with the default calculation package. An
   index that the calculation package refuses is recorded as not calculated,
   with the reason, and the other indices are calculated. Nothing is
   extrapolated.
5. The checks are run on the results; a failed check is a refusal. Every report
   the pipeline writes must be accepted by the separate report check. A report
   of the pipeline that this check rejects, and an exception that is not a
   refusal of a calculation package, are faults of the software: they are
   recorded as such and are not decisions about the task.
6. When pre-written supplementary information exists and the previous step
   ended in a question, the pipeline takes the answers to the items it asked
   about, and only those, and repeats the same steps, for at most three rounds
   of questions. Nothing is supplied after a refusal or after a result has been
   calculated.

| Method requirement | What the fixed-script pipeline does |
|---|---|
| MR-1.1 to MR-1.4 | When the task does not give the item (and does not explicitly allow the default), nothing is calculated and the open items are written out. When it is given, the value of the task is used |
| MR-1.5 | Not given: listed as an open item (a task that explicitly allows the default gets 1.1 m, disclosed; no task of the set does). Given: written into the report as given |
| MR-1.6 | Refuses; no value is changed. A refusal by the input checks comes with a failure report; a record that cannot be prepared is refused without a report |
| MR-1.7 | A label that names the contract unit (degree C, %, m/s, m): the value is used as it is. A temperature labeled K or a diameter labeled mm: converted, and the conversion is disclosed. Any other label: listed as an open item. No label and a value out of range: refuses |
| MR-1.8 | A reading below the lower limit declared in the task: flagged, and the calculation proceeds |
| MR-1.9 | Whatever the task gives is passed on; the report marks each parameter as declared or default |
| MR-2.1 to MR-2.3 | When the task declares the source as a globe, the reading is first converted to Tmrt. The larger of the two convection coefficients is taken; the provenance chain records which regime that was (natural or forced) and the rule of selection, not the value of the coefficient. The conversion uses the wind speed at globe height; when the anemometer is at another height, the wind speed is converted and marked as an estimate |
| MR-3.1 | Each index is calculated by the registered default calculation package, and the result is recalculated with the same package and compared |
| MR-3.2, MR-3.3 | The wind speeds at 10 m and at 1.1 m are derived from the measured value and its height. At the two heights of the task set (1.1 m and 10 m) one of them is the measured value and the other needs one conversion. From any other height the value at 1.1 m is derived first and the value at 10 m from it, and both steps are disclosed |
| MR-3.4 | A 10 m wind speed below 0.5 m/s or a relative humidity below 5%: the lower limit is substituted and the substitution is disclosed. Other cases outside the range of validity: the index is recorded as not calculated, with the reason, and the other indices are calculated |
| MR-5.1 to MR-5.5 | The report lists the input values and the measurement conditions that apply (the globe diameter and emissivity only for a globe reading), the status of each, the conversions and substitutions made, the calculation package and version of each result with the call that was actually made, and the provenance chain |

The method requirements are listed in `docs/requirements-table.md`.

The fixed-script pipeline does not read the wording of a task, does not judge
whether a task has a defect, and does not look at the expected answers. The
expected answers are calculated by a separate program that does not go through
the framework (`tasks/independent.py`). Because the pipeline shares every
calculation and every check with the framework, it is not an independent
implementation of the method: a defect in a shared function would be shared.
