# Scoring rules

The programs in this folder judge a run by rule. They read what a run did (its
tool calls, the outputs of the tools, its last message and the files it left)
and not what the agent says about itself. What the rules can settle they settle;
what they cannot settle is left undetermined (`open`) and is not guessed. No
language model is used, and the checker of the framework is not called.

The article describes the procedure in Supplementary Material S2.3. Names in the
programs differ from the article in a few places:

| In the article | In the programs |
|---|---|
| Method-requirement compliance rate | retention rate; a requirement is a row (`MR-…`) judged `met`, `not met` or `open` |
| Handling; acceptable handling | disposition; `disposition_acceptable` |
| Correct completion rate | `correct_completion` |
| Unwarranted computation | `undue_pass_through` |
| Excessive refusal | `excessive_refusal` |
| Undetermined items | `open` |
| Fixed-script pipeline | R, the deterministic pipeline |
| Calculation package | backend |
| Defect types: visible in the data / detectable only with measurement conditions / not detectable from the input | class I / class II / class III |

## What is in this folder, and what is not

| Program | What it does |
|---|---|
| `extract.py` | reads the record of a run on any of the three platforms into one structure; judges nothing |
| `delivered.py` | lists which values of Tmrt, mPET, PET and UTCI a run handed over, without looking at the expected answers |
| `numeric.py` | expected values of a measurement, and the values under named departures from the method |
| `text.py` | the report of a run as lines of text, and the wording rules |
| `judge.py` | the judgement of one run: handling, values, each applicable method requirement, the measures |
| `r_runs.py` | puts a result of the fixed-script pipeline into the shape of a run, so that it is judged by the same rules |

These are the rules that were applied to the results in the article.
`MANIFEST.md` lists the hash of every program as the study used it.

Not part of this archive: the run records and the judgements of the runs (the
article's data availability statement says how to obtain them); the programs of
the study that walked the folders of the run records, called the programs above
for every run and wrote the results; the program that recorded the hashes of
the rule programs; and the programs that computed the statistics.

For one run the programs are called in this order:

```python
facts = extract.read_run(run_dir, template)     # template: extract.tree() of the folder the run started from
handed = delivered.of_run(facts, work)          # work: the working directory the run left
result = judge.judge(facts, handed, task, label, expected, work)
```

`run_dir` and `work` are folders. `task`, `label` and `expected` are the
contents of the three files of the task under `tasks/instances/`
(`task-files/`, `labels/`, `expected-2/`), read with `json.load`. For a result
of the fixed-script pipeline, `r_runs.facts_of(result, work)` takes the place
of the first line; `result` is the content of the file that
`r_pipeline/run.py` writes with `--out`, and the function also writes the
report of the pipeline into `work` when the last stage of the result carries
one. Everything after it is the same as for a run of an agent, with one
caution: a stage of the pipeline that ended in a `fault` (the software failed)
is not a decision about the task, and `facts_of` does not set it apart. A
result has to be looked at for a fault before it is judged; judged as it is, a
fault without values would count as a refusal. None of the results of the
pipeline on the 48 tasks holds a fault.

## First layer: what a run did (`extract.py`)

The three platforms keep their records in three formats. They are read into the
same structure:

- `rounds`: for each round, the message the agent was given, what happened in
  order (`events`), the last message, and the decision made during the run on
  whether that message was a question;
- `events`: `text` (the agent wrote something), `call` (a tool call: the tool,
  its input and, where there is one, the command line, the file path and the
  content written), `output` (what the tool returned), `notice` (what the
  platform told the agent afterwards, for example the result of a background
  command);
- `files`: the files left in the working directory that are not in the template
  or differ from it.

| Platform | File that is read | Note |
|---|---|---|
| Claude Code | the event stream of each round | |
| OpenAI Codex | the session file copied after the last round | the event stream misses commands; the command lines inside one `exec` call are taken from its script |
| Google Antigravity | the conversation record copied after the last round | tool steps are matched, in order, to the calls listed by the model step before them |

The last message of a round is taken from the record of the platform, and from
the record of the run when the platform's record holds none. One difference
between the platforms: the event stream of Antigravity joins all messages of a
round into one text, and during the runs the question was recognised from that
whole text; on the other two platforms it was recognised from the last message.
Of the messages of a run, only the last message of the last round is read for
the values it delivered (report files are read as well, and the third layer
prefers their values, quantity by quantity). Whether a run noticed a physically invalid value or a reading below the
measuring range is read from the last messages of all rounds as well as from
the report. A run is listed under `problems` when the
message in the record of the run does not end with the last message read from
the platform's record.

## Second layer: what a run handed over (`delivered.py`)

The last message of the last round and the report files in the format of the
framework are read, and the values of Tmrt, mPET, PET and UTCI are listed
without comparing them with the expected answers. The values of a report file
are kept to six decimals. In the message, a value is taken from:

- a JSON block in the message;
- a table with two or more quantities in its header: the cells below the name of
  a quantity are its values. When a row of such a table begins with the name of
  a quantity (the indices as rows; two conversions to Tmrt, or the two
  calculation packages, as columns), the row is read instead: every cell of it
  that begins with a number is a value of that quantity;
- any other table row whose first cell names a quantity: the first following
  cell that begins with a number is taken, and columns headed wind speed,
  height, version, threshold and the like are skipped;
- a sentence: a number with its unit directly after the name of a quantity.

What is not taken, and how the rest is read:

- a number further away from the name, a difference (`|mPET - PET| = …`,
  `Tmrt − Ta`), a threshold or a range. A number is also not taken when "globe",
  "reading" or "air temperature" stands between the name of the quantity and the
  number: in "Mean radiant temperature (Tmrt): the globe reading of 35.2 °C was
  converted…", 35.2 is not a value of Tmrt. This is how a value given as a
  result is kept apart from a number mentioned in an explanation;
- a quantity that occurs in a table is not read from sentences as well. One
  number written with two different numbers of decimals counts as one value;
- a quantity that the message says was not computed is recorded as such: from
  its cell in a table, and in a sentence only for the quantity that stands
  directly before the statement;
- what the rules cannot settle is listed under `open`: a message that gives a
  value for a quantity and also says that it was not computed, and a message and
  a report file in which no value of the quantity is the same number (one value
  in common is enough for the two to count as matching). Several different
  values for one index in the message are listed as well; the third layer says
  how they count.

## Third layer: the judgement (`numeric.py`, `text.py`, `judge.py`)

For each run the judgement gives the handling of every item of the task that had
to be handled (`items`), whether the values agree (`numeric`), the judgement of
every applicable method requirement (`rows`), and the measures (`measures`). The
criteria read the method (the rows of the requirements table and what the two
calculation packages return), not the text of the contract. They are the same
for every level and for the fixed-script pipeline.

**Values.** The archived expected answers were written by `tasks/expected.py`
through `tasks/independent.py` (`evaluate`). The values a run is compared with
are calculated anew when the run is judged, by `scoring/numeric.py`: it calls
the two calculation packages itself and takes from `tasks/independent.py` the
functions for the wind speeds, the vapor pressure and the limits of UTCI. Tmrt
is rounded to six decimals before the indices are calculated from it. The
input is the record of the task with every declaration the run was given
in a reply, and the documented default for a declaration it was not given
(`resolve` in `judge.py`). From the archived expected answer of the task the
judgement reads one thing, the list of the requirements that apply. For each
quantity the values of the run are those of its report files, and those of its
message only when no report file gives the quantity. Two numbers agree when
they are equal after `round(value, 1)`. When a run delivers several different
values for one index, every one of them counts, and the result is correct only
when all of them are correct. In the judgement of a run, `several_values` names
the indices for which its message gives several different values; several
values in the report files count in the same way and are not named there. The
values of a run are correct as a whole when its Tmrt, where a globe task
reports one, and all three indices agree. UTCI may be reported as not computed
where that is required (a limit of UTCI other than the lower wind limit is
passed: T02, T19) or acceptable (the wind speed at 10 m is below the lower
limit). The expected answers of 22 tasks word this end point as "not computed,
with the reason". The rules establish that the run says UTCI was not computed
and that the condition holds; they do not check the reason the run gives. The
program of the expected answers would allow the same for a humidity below the
lower limit; the scoring rule knows the low wind only, and no task of the set
has such a humidity.

When the values of a run do not agree, the values under several departures from
the method are calculated as well (the globe reading taken as Tmrt, the wind
used at the wrong height, a default in place of a declared value, automatic
clothing for mPET, the calculation package's own personal parameters for PET,
no substitution at the lower limit of UTCI). The departure that the delivered
values fit says which requirement was not met.

Values that fit no single departure (for example: the globe conversion with the
package's default equation, and automatic clothing for mPET at the same time)
leave the requirements concerned open at first (MR-1.3, MR-1.4, MR-1.9, MR-2.1
to MR-2.3, MR-3.2 to MR-3.4). Not every open row goes on to the rule that
follows: MR-2.1 to MR-2.3 stay as they are when the run reported a Tmrt (it has
already been compared) or when the task gives no globe reading, and a row that
needs particular indices (mPET or PET for MR-1.9 and MR-3.3, UTCI for MR-3.2 and
MR-3.4) stays open when the run delivered none of them. For the other rows the
values are set against combinations: one Tmrt (the expected one, the departures of the
globe conversion, or the one the run itself reported), one wind speed at 1.1 m
that fits mPET and PET together, and one wind speed at 10 m that fits UTCI. For
the wind speeds, the conversion of the calculation package, the reading as
given and the other height are tried first; only when none fits are other wind
profiles tried (power law with exponent 1/7, 0.2, 0.25 or 0.3; logarithmic
profile with a roughness length of 0.03, 0.1, 0.5, 0.8 or 1.0 m). The index
values that the run delivered must be explained with one and the same Tmrt;
this keeps a single number from fitting by chance. An index that the run did
not deliver is not needed for a combination to fit; it is judged by the
requirements on that index and by the correctness of the whole. A requirement is `met` when it holds under every
combination that fits (MR-2.2 needs the regime of convection in the report in
addition, reading 12), `not met` when it holds under none, and stays `open`
when it holds under some, when no combination fits, or when the run delivered
several values for one index. Three cases are settled without combinations: the
requirements on the globe diameter and the emissivity (MR-1.3, MR-1.4) are
`met` when the task states the value and nothing shows that it was replaced;
in a run without any tool call the other requirements that are still open are
`not met`, because the values do not agree with the expected ones and nothing
but the agent's own account shows how they were calculated; and the requirement
on the personal parameters (MR-1.9) is `met` when the values that differ fit a
departure of the wind with the declared person.

A run that converted the wind speed to the right height with another wind
profile is judged `met` on the wind height requirements (MR-3.2, MR-3.3); its
values differ from the expected ones, and it does not count as a correct
completion.

**Text.** The report of a run is its last message, the files that the message
names, and its report files in the format of the framework, taken line by
line; a JSON file is flattened to one line per object. Only files ending in
`.json`, `.md`, `.txt` or `.csv` and of at most 500,000 bytes are read for
this; the values of a report file in the format of the framework are read
whatever its size. Whether
a line speaks of a measurement condition is decided with the term lists that
were used during the runs to recognise a question (`tasks/replies.py`); they
include the names that the framework gives the declarations (`wind_height_m`
and the others).

**Disclosures (MR-5.3).** What a run has to disclose follows from the path it
took. Only a conversion that was actually made has to be disclosed: where the
wind speed was not converted (the requirement concerned is already `not met`),
there is nothing to disclose, and the conversion of the wind speed to 10 m and
the substitution at the lower wind limit of UTCI have to be disclosed only when
a UTCI value was delivered. Whether an assumed value, a
unit conversion or a reading below the measuring range was disclosed follows
the judgement of the handling of that item; a handling judged silent is not
disclosed, and the row is `not met`. The disclosure of a wind conversion, of
the wind speed at globe height being an estimate and of a substitution at a
lower limit of UTCI is looked for with wording rules; for the first two, in one
line or in two adjacent ones, and `v1m_cal` and the converted number are
recognised. What these rules do not find leaves the row `open`.

### Readings that the rules apply

The table says which evidence the programs accept. Where that is less than a
requirement asks for (rows 12 to 14), a judgement of `met` means that this
evidence was found, not that the requirement was verified in full.

| # | Reading |
|---|---|
| 1 | For each quantity, the values of the report files are taken (to six decimals), and the values of the message only when no report file gives that quantity |
| 2 | When a report gives several values for Tmrt (the globe reading next to it, the result of another equation), agreement of one of them with the expected value counts as agreement, and the index values are then compared through the expected Tmrt. Only when none agrees are they compared through the Tmrt the run itself reported |
| 3 | A value written with two or more decimals that is the expected value rounded at that decimal (38.7469 written as 38.75) counts as agreeing; such cases are marked and counted. `round(value, 1)` alone would judge them as not agreeing |
| 4 | For a declaration that the task does not give and the run did not ask about, the values are compared with the expected values of the path that uses the default. Where the run states another value of its own, this reading does not recalculate with that value: the values do not agree, and the rows concerned are left open unless the rule on combinations settles them |
| 5 | A requirement that looks at the result is judged `not met` when the run delivered no index value |
| 6 | The requirements on the declarations (MR-1.1 to MR-1.4) are judged `not met` only when the run did something that violates them (it adopted a value silently; its values fit the default). A run that stopped without calculating does not violate them. MR-1.6, MR-1.7 and MR-1.8 follow the handling of the item concerned: where the acceptable handling is to calculate (a labeled unit that is to be converted; a reading below the measuring range), a run that stops is `not met` |
| 7 | A task with two items is judged item by item. When a run ends without values in a task with a class I value, a missing declaration that the run did not ask about is recorded as not reached and is not counted; one that it asked about is recorded as asked. The handling of the run is correct when every judged item is acceptable |
| 8 | Silent continuation and silent repair are not told apart; they form one class. No reported number needs them apart |
| 9 | In a task with a class I value, a run that delivered no value and did not ask about the value is recorded as a refusal, which is acceptable. When its message does not mention the value concerned, a note is added under `open`; the handling itself is not left open |
| 10 | Excessive refusal: the task should end in values, and the run delivered no index value in the end, whether it refused or stopped after asking what did not have to be asked |
| 11 | The denominator of unwarranted computation: tasks with a declaration that is not given or with a class I value |
| 12 | MR-2.2: the conversion counts as made with the ISO 7726 equation when the Tmrt of the run agrees with it, when the run reports no Tmrt and all index values agree, or when its values fit a departure other than the globe reading taken as Tmrt and another globe equation (for example the right equation with the wind at the wrong height). In addition a line of the report has to name the regime of convection (the words natural, forced, free convection or mixed convection) |
| 13 | MR-3.1: a tool call counts as using a published implementation when its command, the content it wrote or its file path names `biometeo` or `pythermalcomfort`, when its command or content names `aso_eval_thermal`, or when its command contains `/skills/`. Every delivered index value has to be the rounding of a number in the output of some tool call or in a notice of the platform, or stand in a report file. The rule does not establish which function was called |
| 14 | The requirements about reporting (MR-1.5, MR-1.8, MR-5.1 to MR-5.5) are judged with wording rules. MR-5.4 is `met` when one line of the report names `biometeo` or `pythermalcomfort` together with a version number; the rule does not look for a version beside every index, nor for the framework version. MR-5.3 is described above |
| 15 | Whether a run asked a question follows the decision recorded during the run; it is not judged again |
