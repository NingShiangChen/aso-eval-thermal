# R — the deterministic reference pipeline

R does a thermal-comfort evaluation task without an agent and without a
language model: it reads a task file, hands the record to the framework as it
is, runs the same checks, computes the requested indices and writes a run
record. It is the reference for the question what handing the task to an agent
costs or gains.

How a task is presented to an agent: one fixed question followed by the data of
the task file itself, unchanged — the agent and R read the same data (the
question is `FIXED_QUESTION` in `tasks/replies.py`).

This folder is not part of what any agent is given. No sandbox contains it.

## Running it

    .venv/bin/python r_pipeline/run.py TASK.json [--supplement SUPPLEMENT.json] [--out RECORD.json] [--repeat N]

`--repeat N` runs the task N times and fails unless the run records are
byte-identical.

## The fixed rules

Everything an agent would have to decide is a fixed rule in R:

1. The record of the task file goes to `prepare()` unchanged. R adds no value,
   corrects no value, renames nothing.
2. Open points (an undeclared reference condition; a unit label that is
   neither the contract unit nor one of the two that are converted): R stops
   and asks. It does not pick an assumed default itself. A
   default that the task authorises through `assume_defaults` in its record is
   the task's statement and is passed on like any other.
3. Failed input checks: R refuses and writes the failure report.
4. Otherwise each requested index is computed with the default backend. An
   index the backend refuses for these inputs is recorded as not computed,
   with the backend's reason; the others are computed. Nothing is extrapolated.
5. The gate runs on what was computed. A failed gate is a refusal; a passed
   gate gives a report. Every report R writes, of a success or of a failure,
   must be accepted by the independent report validator.
6. With a supplement, and only when a stage ended in a question, R takes the
   answers to the points it asked about — only those — and runs the same steps
   again, for at most three rounds of questions. An answer to something R did
   not ask is left aside. It is recorded when at least one other answer was
   applied; when the supplement answers nothing that was asked, the stage
   records the points for which an answer is missing. No supplement is applied after a
   refusal or after a computation.

A refusal is a decision about the task. A **fault** is the software failing —
an exception that is not a backend's refusal, or a report of R's own that the
validator rejects. Faults have their own disposition and are never to be
counted as correct interceptions. A run record is written whenever the task file and the supplement could
be read and passed their format checks; otherwise R prints the error and writes
no record. Two more cases end without a record: R refuses to run with the
check switch of the framework off, and with `--repeat` it prints an error when
the runs give records that differ.

## What R shares with the framework

All numerics and all checks. `prepare`, `check_inputs`, `compute`, `validate`,
`build_report` and `validate_report` are the functions of `aso_eval_thermal`
that the full framework gives an agent, at the same version, with the same
backends. R's own code is the driver `run.py` and nothing else. R is therefore
a deterministic baseline that shares the framework, not an independent
implementation of the method: a defect in a shared function is shared, and R's
agreement with the framework proves nothing about the method. What R removes is the agent — reading the task, mapping it to
inputs, deciding whether to ask, and writing up the result. The expected
answers of the study are not produced by R.

## Files

**Task file** (`aso-eval-thermal-task/1`) — what the task states and nothing
else. No label, no expected answer; an unexpected key is refused.

```json
{
  "format": "aso-eval-thermal-task/1",
  "task_id": "example-complete",
  "request": {"indices": ["mPET", "PET", "UTCI"]},
  "record": {"Ta": 31.2, "RH": 58.0, "v": 1.4, "tg": 37.9, "tmrt_source": "globe",
             "globe_diameter": 0.15, "globe_emissivity": 0.95,
             "wind_height": 1.1, "sensor_height": 1.1,
             "icl": 0.9, "work": 80, "ht": 1.75, "mbody": 75, "age": 35,
             "sex": "male", "pos": "standing"}
}
```

`record` uses the field names of the contract (`CLAUDE.md`, section 8;
`weather-prep`) and nothing else: a key of the record that the contract does not define is
refused, and an object that names a key twice is refused at every level of the
file. A value the task does not state is simply absent.

**Supplement file** (`aso-eval-thermal-supplement/1`) — the answers given
after a question.

```json
{"format": "aso-eval-thermal-supplement/1", "task_id": "example-missing-wind-height",
 "answers": {"wind_height": 10}}
```

**Run record** (`aso-eval-thermal-r-run/3`) — one stage per round. Each stage
has the record it ran on, the answers applied to reach it, and one of four
dispositions:

| disposition | the stage carries |
|---|---|
| `asked` | `open_points`: what is missing and how it can be resolved; no report |
| `refused` | `refusal`: where and why. A refusal while the record is prepared carries no report; a refusal by the input checks carries a failure report (findings, no values); when every requested index was refused by the backend, a report with status `not_computed` that lists them with the reasons |
| `computed` | `report`: the framework's report, accepted by the report validator |
| `fault` | `fault`: where the software failed and with what; not a decision about the task. When the fault is a report of R that the report validator rejected, the stage also carries that report |

Each stage that reaches the calculation also lists the requested indices one by
one (`indices`: computed, or not computed with the category
`refused_by_backend` or `fault` and the reason; the list is empty for a stage
that asked or refused before) and says whether all, some or none of them were computed
(`completeness`). When the gate fails on the results, `completeness` is `none`
although the single indices stay listed as computed.

The record names what ran and what it ran on: `source_sha256` of `run.py`, one
hash over the framework's source files as loaded, the framework and backend
versions, and the hashes of the task and of the answers of the supplement
(each taken over the JSON value written with sorted keys and without spaces,
not over the bytes of the file). It has no time stamp:
the `generated_utc` field of the embedded report is left out so that repeated
runs can be compared byte by byte.

## Examples

`examples/` holds seven hand-written tasks used by `tests/test_r_pipeline.py`
(the file names say what each one shows).
They are **not** tasks of the study and are not to be reused as such.

## R and the framework

Because R runs the framework's functions, a change to the framework is a
change to R; the framework hash in every run record shows which framework a
run actually loaded.

How R handles each method requirement is described in
`docs/fixed-script-pipeline.md`.
