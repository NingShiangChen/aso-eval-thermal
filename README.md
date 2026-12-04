# ASO-Eval-Thermal v0.3.2

Materials of the study reported in *"Operationalizing outdoor thermal comfort
methodology for large language model agents: A semantic contract and its
controlled evaluation"* (Chen and Tsai; manuscript submitted for publication).

The study asks whether a large language model agent calculates outdoor thermal
comfort indices (mPET, PET and UTCI) in line with the requirements of the
method, and how that depends on what the agent is given. This archive holds what
the agent was given at each instruction level, the tasks with their expected
answers, and the rules by which the runs were scored.

## 1. What is in the archive

| In the article | In this archive |
|---|---|
| The requirements table (Table 1; Supplementary Material S1) | `docs/requirements-table.md` |
| The semantic contract | `contract/`; its 21 provisions in full in the instruction file `CLAUDE.md` (the same text as `AGENTS.md` and `GEMINI.md`) |
| The calculation framework with its checker | `src/aso_eval_thermal/`; the checker is described in `docs/checker-components.md` |
| The seven skills | `.claude/skills/` |
| What each instruction level provided to the agent (Appendix Table A.1) | `levels/` |
| The fixed-script pipeline, and how it handles each method requirement | `r_pipeline/`, `docs/fixed-script-pipeline.md` |
| The 48 tasks with their expected answers (Supplementary Material S2) | `tasks/tasks-overview.md`, `tasks/instances/`, `tasks/` |
| The scoring rules (Supplementary Material S2.3) | `scoring/` |

Further files: `tests/` (tests of the framework, the levels and the fixed-script
pipeline), `data/validation/conditions_matrix.csv` (a synthetic matrix of
conditions that one test reads), `GLOSSARY.md`, `MANIFEST.md`, `CHANGELOG.md`,
`CITATION.cff`, `LICENSE`, `THIRD-PARTY-NOTICES.md`.

Not in the archive: the run records and the run-level scoring, which are
available from the corresponding author of the article on reasonable request;
the programs that ran the agents on the three platforms and those that walked
the run records for the scoring; and the statistical analysis.

## 2. Names in the article and in the files

The files keep the names under which the study was carried out. The article
uses other names in several places:

| In the article | In the files |
|---|---|
| No method, self-sourced tools, specified tools, prose contract, full contract | levels D0, D1, D2, D3, D4 |
| Control with the checker switched off | D4-V |
| Instruction file | entry file (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`) |
| Provision | clause (C-1 to C-17, C-22 to C-25) |
| Checker | validator; gate; `validate_report.py` for the check of the report file |
| Calculation package | backend (biometeo, pythermalcomfort) |
| Measurement conditions | reference conditions |
| Fixed-script pipeline | R; deterministic pipeline |
| Method requirement | row of the method-requirement table (MR-1.1 to MR-5.5) |
| Method-requirement compliance rate | retention rate |
| Handling | disposition |
| Task category: complete, underspecified, defective | task class: complete, under-specified, defect-boundary |
| Unwarranted computation | undue pass-through |

## 3. What is as the study used it

`MANIFEST.md` lists every other file of the archive with its SHA-256 and says
how it relates to the file that the study used. It has six kinds of files:

| Kind in `MANIFEST.md` | Files | What it is |
|---|---|---|
| as in the study | 208 | byte for byte the file of the study. Every file in an agent's folder is of this kind, and so are the task files, the supplements and the expected answers |
| comments edited | 31 | a program of the study with comments and docstrings edited; its statements are unchanged |
| internal notes taken out | 41 | a data file or a program of the study from which entries or statements were taken out, or in which a name was replaced |
| text edited | 1 | a description that the study kept, with its text edited |
| written for this release | 11 | descriptions written for readers of the archive |
| generated for this release | 2 | the overview of the tasks and the file list, written by a program from files of the archive |

**What an agent of the study read is unchanged.** The files in an agent's
folder, and the record of each task as it reached the agent in the user
message, are byte for byte files of the study. The replies an agent got when it
asked were composed by `tasks/replies.py` from the label of the task. Neither
of these two is of the first kind (the program has its comments edited, the
labels lost one field per operator), but the fixed sentences in the program and
the answers in the labels are untouched, so the reply texts are unchanged as
well. The files that were edited are files that no agent could read: programs,
tests, labels, the levels file, a manifest, and the description of the pipeline
(`r_pipeline/README.md`).

- *Comments edited.* Pointers to documents that are not part of this archive
  and notes on the working history of a file were taken out of comments and
  docstrings, and what remained was brought in line with what the programs do.
  No statement was changed; this was checked by comparing the syntax trees.
- *Internal notes taken out.* An entry or a statement that named documents,
  projects or data outside this archive was taken out. In a few places a name
  was replaced instead (the value of one field, the names of three tests and of
  one variable), and one test that read files outside the archive was removed
  whole. In data and statements nothing else differs. Programs of this kind may
  have their comments and docstrings edited as well. `MANIFEST.md` says for each
  file what was done and gives the hash of the file that the study used.

For the 30 label files and the levels file of this kind, the study recorded the
hash of the file before anything was taken out: in
`tasks/instances/manifest.json` and in the seed (Section 8). For the other
files of this kind that hash is in `MANIFEST.md` only.

`levels/README.md` shows that the folders built from this archive, one for each
level and platform, have the hashes that the study recorded for the folders its
runs started from.

## 4. Installing and checking

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-lock.txt      # the versions the study used; includes pytest
pip install --no-deps -e .                # the framework itself
python -m pytest
```

`requirements-lock.txt` records the environment of the study (macOS on arm64,
Python 3.12.10; biometeo 0.5.2 and pythermalcomfort 4.8.1). biometeo 0.5.2 is
distributed as platform wheels; on a platform where the lock does not resolve,
`pip install -e '.[dev]'` lets pip choose versions. Such an environment has not
been checked against the expected answers, and with other versions of the two
calculation packages the texts of D2 and D3 that the programs under `levels/`
build would differ from the archived ones (see `levels/README.md`). The lock
file names a tag of the study's working repository (Section 8).

## 5. Using the materials

- **The framework and the contract.** Section 7 of `CLAUDE.md` shows the call
  sequence of the framework (prepare the record, check the inputs, compute,
  validate, build the report) and how a report file is checked. Each skill
  folder holds its `SKILL.md`; six of the seven skills also come with
  command-line scripts over the same functions (`intent-elicitation` is a
  protocol and has no script).
- **The folder an agent worked in.** Opening this archive in an agent platform
  is not one of the levels of the study: the archive also holds the tasks, the
  expected answers and the scoring rules, which no agent in the study could
  browse (an agent received the record of its own task in the user message and
  nothing else of the task set). To reproduce what an agent was given, build the folder of a level:

  ```bash
  python levels/build_sandbox.py --level D4 --platform claude --out NEW_DIR
  ```

- **The fixed-script pipeline.**

  ```bash
  python r_pipeline/run.py tasks/instances/task-files/T07.task.json
  python r_pipeline/run.py tasks/instances/task-files/T08.task.json \
      --supplement tasks/instances/supplements/T08.supplement.json
  ```

- **The expected answers.** `tasks/README.md` says how they can be recomputed
  from the task files.

## 6. Versions

| | Version |
|---|---|
| This release of the study materials | 0.3.2 |
| The framework package (`framework_version` in every report) | 0.3.1 |
| The contract | v0.3 (21 provisions) |
| Calculation packages | biometeo 0.5.2, pythermalcomfort 4.8.1 |

Release 0.2.9 of this repository holds an earlier version of the framework and
its contract. Its files and reports are not interchangeable with those of this
release.

## 7. Citing and licence

Cite the materials with `CITATION.cff`.
The releases of this repository are archived on Zenodo. The DOI
10.5281/zenodo.22745954 stands for all of them and leads to the latest one; the
page it opens lists the DOI of each release.
The citation of the article will be added on publication.

Calculation packages: biometeo — Chen (2023), *Scientific Reports*,
10.1038/s41598-023-47388-y; pythermalcomfort — Tartarini and Schiavon (2020),
*SoftwareX*, 10.1016/j.softx.2020.100578.

Licence: Apache-2.0 (`LICENSE`). The documentation text of the two calculation
packages that is reproduced in `levels/generated/D2.md` and `D3.md` is not
covered by it; see `THIRD-PARTY-NOTICES.md`.

## 8. Names in the files that point outside the archive

What an agent was given, the task files and the expected answers are archived
unchanged (Section 3), and so are the records of how the task set was
generated. A few of these files name things that are not part of this archive.
None of these names has to be understood to use the materials; this section
says what each is.

### The records of the task set

- **Freeze and seal records.** `tasks/seed.json` and
  `tasks/instances/manifest.json` name "freeze record 2", "seal record 4" and
  two commit identifiers. These are records of the study's working repository.
  A freeze record lists the hashes of the files that were frozen before the
  tasks were generated: what an agent is given, the programs and texts of the
  levels, the fixed-script pipeline and the study's requirements table. A seal
  record lists the hashes of the programs of the task set. The identifiers are
  commits of that repository. The records are not part of this archive;
  `MANIFEST.md` gives the hash of every file instead.
- **The generator.** The command line of `tasks/generate.py` runs only when
  those records are present and agree with the files; it also loads a program
  of the working repository that checks the freeze record. `tasks/seal.py`
  writes and checks the seal records, which cover eleven programs of the task
  set. In this archive the task set is rebuilt through the function `build` of
  the generator (`tasks/README.md`).
- **Hashes of files from which a note was taken out.** `manifest.json` lists the
  hash of every label file as the generator wrote it, and the third part of the
  seed is the hash of the levels file as the generator read it (the generator
  takes the three levels and one difference from that file, and checks its
  format and its hash against the seed). In this archive, 30 label files and
  `tasks/grid-levels.json` are shorter than those files (Section 3), so their
  hashes differ from the recorded ones. `MANIFEST.md` gives both.
- **Two subsets.** `manifest.json` also holds `validator_off_tasks`, the 32
  underspecified and defective tasks of the control with the checker switched
  off, and `cross_platform_subset`, nine tasks (three of each category) drawn
  with the seed. The article reports no result for the second subset.
- **The source of the levels.** The three levels of air temperature, relative
  humidity and globe temperature minus air temperature in
  `tasks/grid-levels.json` were taken from field measurement records (Section
  2.4.2 of the article). The entries `window`, `percentile_method` and
  `selection` say which records and how. The records themselves are not part
  of this archive.

### Remarks on earlier work in files given to the agent

These files are archived as the agent received them, so remarks from the
development of the framework remain in them:

- `GLOSSARY.md` speaks of "this project's instrument" (a globe of 0.05 m) and
  of "this project's 63 points". Both refer to the field measurements of the
  case study of release 0.2.9: its globe thermometer and its 63 points of
  measurement. Those data are not part of this archive.
- Comments in `src/aso_eval_thermal/validation/cross_indicator.py` and
  `src/aso_eval_thermal/validation/recompute.py` quote a count from "a test
  matrix of 180 conditions" (48 of 180). The 180 conditions are
  `data/validation/conditions_matrix.csv`. The program that counted the 48 is
  not part of this archive; `tests/test_recomputation.py` repeats the swap of
  the two arguments on every 12th row. The comment in `cross_indicator.py`
  also says how the level of 8 degree C for the difference between mPET and
  PET was obtained (on subtropical conditions, for the 0.2.x releases). These
  numbers are not among the results reported in the article.
- Comments in the framework and the sections "Version history" of the skills
  tell what earlier versions did ("Up to 0.2.9 …", "added in 0.3", a remark in
  `src/aso_eval_thermal/reporting/report.py` on a run of an outdated copy).
  They belong to the history of the framework.
- `pyproject.toml`: a comment mentions "C-level" work that needs UMEP, SOLWEIG
  and GDAL. That is a label from the early development of the framework for
  work on site geometry; nothing in this archive uses that software. The field
  `authors` is the package setting as the agent received it; to cite the
  materials, use `CITATION.cff`.
- `requirements-lock.txt` names a tag `v0.3-freeze-2`, which is a tag of the
  study's working repository and is not in the public repository, and the day on
  which the package versions were pinned; three skill files name the same day.

### Where the names of the materials are explained

`GLOSSARY.md` was given to the agent and is the glossary of the framework. It
calls itself the single source for every codename of the repository; that holds
for the framework, not for the materials of the study. Their names are
explained in: Section 2 above (names in the article and in the files),
`levels/README.md` (level codes), `docs/requirements-table.md` (`MR-…`),
`docs/checker-components.md` (the components V1 to V8 and the ways the checks
are counted), `tasks/README.md` (fields of the task set) and
`scoring/README.md` (names in the scoring rules). The numbers C-18 to C-21 are
missing from the contract provisions on purpose; the instruction file says why.
