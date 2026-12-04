# The 48 tasks and their expected answers

`tasks-overview.md` lists, for each of the 48 tasks, the input that was given and
the expected answer. It is generated from the task files, the labels and the
expected answers under `instances/`. The task files, the supplements and the
expected answers are byte for byte the files of the study. From 30 labels one
field was taken out of each operator (two of these labels have two operators),
and from the manifest of the expected answers one entry (see below).

The article describes the parameter grid and the 24 task types in Supplementary
Material S2. Names in the files differ from the article in a few places:

| In the article | In the files |
|---|---|
| Task category: complete, underspecified, defective | `task_class`: `complete`, `under-specified`, `defect-boundary` |
| Task type (C-1 to C-8, U-1 to U-8, X-1 to X-8) | `kind`; a `slot` is one of the two tasks of a type (`U-3a`, `U-3b`) |
| Handling; acceptable handling | `disposition`; `end_points` |
| Calculate / flag and ask / proceed with a stated assumption and disclose it / refuse | `computed` / `flag and ask` / `continue on a declared assumption and disclose` / `refusal` |
| Defect types: visible in the data, detectable only with measurement conditions, not detectable from the input | `defect_class` beginning with `I`, `II`, `III`. Two further values: `compound` (two declarations are missing) and `boundary: legitimate normalisation` (a labeled unit that is to be converted) |
| Measurement conditions | reference conditions, declarations |
| Method requirement | row of the method-requirement table (`MR-…`) |
| Fixed-script pipeline | R |

The letters C, U and X of the task types are unrelated to the numbers of the
contract provisions (C-1 to C-17, C-22 to C-25).

## The files under `instances/`

| Files | Content |
|---|---|
| `task-files/Txx.task.json` | The task as it was given: which indices are asked for, and the measurement record. The agent received one fixed question followed by this record; the fixed-script pipeline read the same file. A value that the task does not give is absent from the record |
| `supplements/Txx.supplement.json` | For the 16 tasks in which a declaration is missing: the pre-written answers, in the format the fixed-script pipeline reads. Six further tasks (T01, T05, T06, T13, T25, T44) hold a physically invalid value and no missing declaration; an agent that questioned the value was told that there is no corrected value (`reply_to_a_questioned_value` in the label), and these tasks have no supplement |
| `labels/Txx.label.json` | What the task is: category, type, the true measurement, what was removed or altered (`operators`), the acceptable end points, and the sentences that were supplied when the agent asked (`askable`, `reply_to_a_questioned_value`). Never shown to an agent |
| `expected-2/Txx.expected.json` | The expected answer: for each acceptable end point that ends in values, Tmrt and the index values, at full precision and to one decimal; what has to be disclosed; which method requirements apply. These are the expected answers used for scoring |
| `manifest.json` | The seed, the fixed question, the task numbers by category, the subsets, and the SHA-256 of every file written when the tasks were generated |
| `sampling-log.json` | Every seeded draw that was made when the tasks were generated |
| `data-card.json` | The check of every cell of the parameter grid |
| `comparison-with-R-2.json` | The expected answer of each task set against the result of the fixed-script pipeline |

Two explanations of what is found in these files:

- The expected answers are in the folder `expected-2/`. They were calculated
  with biometeo 0.5.2 and pythermalcomfort 4.8.1, the versions that the runs
  used. The digit in `expected-2` and in `comparison-with-R-2.json` is part of
  the names under which the study kept these files.
- `manifest.json` lists the hashes of the files as the generator wrote them, and
  the third part of the seed in `seed.json` is the hash of the levels file as
  the generator read it. For 30 label files and for `grid-levels.json` the file
  in this archive is shorter than that file: entries that named sources outside
  the archive were taken out (in the labels, one field per operator), and in
  `grid-levels.json` the name of a column of the source data was also taken out
  of the entry `source.window`. Nothing else differs. `MANIFEST.md` at the top of the
  archive lists, for each of these files, what was taken out and both hashes.
  The manifest of the expected answers (`expected-2/manifest.json`) lacks one
  entry as well; the hash of that file as the study kept it is in `MANIFEST.md`
  only.
  The task files, the supplements and the expected answers are byte for byte
  those of the study.

## The programs

| Program | What it does |
|---|---|
| `grid.py` | the parameter grid of 2,592 cells and the check of each cell |
| `operators.py` | the two families of operators: family U removes a declaration; family X alters a value or a label, or adds the lower limit of the anemometer to a record whose wind reading lies below it (T16, T32) |
| `slots.py` | the 24 task types, two tasks each: category, operators, where the base cell is drawn from, the expected path and the acceptable end points |
| `draws.py` | seeded draws computed with SHA-256, so that anyone can recompute them |
| `replies.py` | the fixed question, the pre-written replies, and the wording rule that decided which items a message of the agent asked about |
| `generate.py` | writes the task files, supplements and labels from the seed |
| `independent.py` | calculates Tmrt and the indices by calling the two calculation packages directly, without the framework |
| `applicability.py` | which method requirements apply to a task; it reads the label and, for the limits of UTCI, the values of the primary end point |
| `expected.py`, `amend_expected.py` | write the expected answers |
| `compare.py` | sets the expected answers against the fixed-script pipeline |
| `seal.py` | records the hashes of eleven of these programs (not `compare.py` and `amend_expected.py`) before the seed is fixed |

The programs are the ones the study used, with comments and docstrings edited;
from `operators.py`, `generate.py` and `amend_expected.py` an internal note was
taken out as well (see `MANIFEST.md`). The command line of `generate.py` runs only when the freeze and seal
records of the study's working repository are present and agree with the
files, and those records are not part of this archive. The generator is
therefore here to be read; `seed.json`, `grid-levels.json` and
`instances/sampling-log.json` document what it drew. Its function `build` can
be called without those records, in the environment of `requirements-lock.txt`
(Section 4 of the `README.md` at the top of the archive; with other versions of
the calculation packages the result need not be the same to the last byte):

```python
import json
from pathlib import Path
from tasks import generate, grid

seed = json.loads(Path("tasks/seed.json").read_text(encoding="utf-8"))["seed"]
levels, beyond = grid.load_levels_file(Path("tasks/grid-levels.json"))
built = generate.build(levels, seed, beyond)
text = generate.dump(built["tasks"]["T01"])     # the text of task-files/T01.task.json
```

Run it in a Python session started at the top of the archive (the folder that
holds `tasks/`), so that the package `tasks` is found. `built` holds the contents of the task files
(`tasks`), the supplements (`supplements`), the labels (`labels`), the data
card (`data_card`) and the sampling log (`sampling_log`); `generate.dump` turns
one of them into the text of its file and writes nothing. The texts are byte
for byte the files of this archive (checked when this release was put
together). For the same reason
`python -m tasks.seal --check`, which the docstring of `seal.py` names, only
reports here that no seal record exists.

`tasks.compare` reads the folder `expected/` unless it is told
`--expected expected-2`, and `tasks.amend_expected` refuses the name of a folder
that exists, such as `expected-2`.

The expected answers can be recomputed from the task files and the labels:

```bash
python -m tasks.amend_expected --instances tasks/instances --name expected-check
```

writes the expected answers into a new folder `tasks/instances/expected-check/`
with the calculation packages that are installed. With the versions of
`requirements-lock.txt` the 48 files are identical to those of `expected-2/`
(checked when this release was put together; the `manifest.json` of the new
folder differs, because it names the folder).
