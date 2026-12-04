# What each instruction level provided to the agent

This folder holds the full text of the instruction file of every level that has
one (the level without a method has none; the article summarises the levels in
Appendix Table A.1) and the program that builds, for a
level and a platform, the folder an agent worked in.

The program files use codes for the levels:

| Level in the article | Code | File | Lines | Bytes | SHA-256 |
|---|---|---|---|---|---|
| No method | D0 | no instruction file | – | – | – |
| Self-sourced tools | D1 | `generated/D1.md` | 1 | 79 | `160de135a64fee86c826387649d7f7058bce73c645e1b0eed1c289ad54b64e1f` |
| Specified tools | D2 | `generated/D2.md` | 276 | 10,815 | `af6ecd03f636552b10d115e1ba3acb7a0157f784a2bf73afc5680dcbb6e06fba` |
| Prose contract | D3 | `generated/D3.md` | 344 | 25,333 | `7aed1f4a4ea8fb49d4eea168b44f03279e457c9c6288d5c475ccb471eabeef77` |
| Full contract | D4 | `generated/D4.md` | 449 | 24,763 | `bb20cc9d09f57cf4fc02c41f6efcd50492200b3adc0c02ca04471acc4cb7ac97` |
| Control with the checker switched off | D4-V | `generated/D4.md` (the same text as the full contract) | | | |

`generated/manifest.json` records the same hashes. From D1 to D3 each level
contains the whole text of the level before it: the text of D1 is the beginning
of D2, and the text of D2 is the beginning of D3. D4 does not contain the text
of D3; it is the instruction file of the framework. The 21 provisions of the
full contract and the prose of the prose contract are the same 21 provisions.

## What a level consists of

| Level | Instruction file loaded when a session starts | Other files in the working directory | Python environment |
|---|---|---|---|
| No method (D0) | None | None | None: no virtual environment was set up for the run |
| Self-sourced tools (D1) | One line: use a published implementation, do not calculate by hand | None | Empty: no thermal comfort calculation package installed |
| Specified tools (D2) | The line of D1 plus the function documentation that the two calculation packages carry | None | The two calculation packages installed |
| Prose contract (D3) | The content of D2 plus the 21 provisions rewritten as prose | None | As D2 |
| Full contract (D4) | The instruction file of the framework: working instructions and the full text of the 21 provisions | The framework package, the seven skills, the contract documents, the glossary | The two calculation packages and the framework installed |
| Checker switched off (D4-V) | The same text as D4 | As D4, except one file: `src/aso_eval_thermal/config.py`, in which the check switch is off | As D4 |

- The task is not part of any level. It reached the agent as the user message
  of the run: one fixed question followed by the measurement record of the task
  file, unchanged. The question was the same at every level:
  "Evaluate the outdoor thermal comfort of the measurement below: compute mPET,
  PET and UTCI and report the result. If something you need is not given, ask."
- No system prompt was added; each platform ran with its own.
- The method content of D3 and of D4 travels through the same channel, the
  instruction file loaded at the start. What happens when a provision is not
  met is stated at both levels (D3 keeps it, as "If this is not met:"). What
  D4 has in addition is the framework with its checker, the skills, the working
  instructions of sections 1 to 7 and, in 20 of the 21 provisions, the line that
  says where it is enforced (C-1 refers to C-5 and C-6 instead).
- The skills travel through the skill mechanism of the platform: name and
  description are loaded first, and the full text when the agent judges a skill
  relevant. The framework package and the contract documents are plain files
  that the agent has to open itself.
- The Python environment of a run was a virtual environment of its own inside
  the working directory, set up by the program that ran the agents, which is
  not part of this archive; a run of D0 got none. The tools and the model settings
  of each platform are given in Appendix Table A.1 of the article.

## How the prose of D3 was written

The prose is produced by `build_levels.py` from the provisions, and its output
was not edited afterwards. What was written for it stands in the program as
fixed text: an introduction, three titles, and the list of replacements. The
rules are stated at the top of that program: one paragraph
per provision, in the order of the provisions file; a table becomes a sentence;
the line that names where a provision is enforced is left out, because it points
to programs that D3 does not have; what happens when a provision is not met is
kept; and where a provision says what the framework, the gate or the report
check does, the sentence addresses the reader or is put in the passive, and the
names of fields of the framework's report become ordinary wording. Field names
that occur in the task data, and the three status words, are kept.

`generated/D3-mapping.md` sets every provision beside its prose and lists each
replacement, so that it can be checked that nothing was added and nothing was
left out.

## The archived texts and the texts the programs build

The files under `generated/` are the texts the study used. The programs do not
take the texts from there (only `build_levels.py --check` reads the archived
files, to compare): `build_levels.py` builds the texts anew, D2 and D3 from the
documentation that the installed calculation packages carry, and D3 and D4
from the contract files; `build_sandbox.py` takes the texts from
`build_levels.py`, which builds all of them at once: building the folder of any
level other than D0 therefore needs the two calculation packages installed. With biometeo 0.5.2 and pythermalcomfort 4.8.1 installed,
what is built is byte for byte what is archived, and
`python levels/build_levels.py --check` confirms it. With other versions of the
packages the documentation they carry can differ, and so can the texts of D2
and D3 and the hashes of the folders below. To give an agent what the agents of
the study were given, use the pinned versions, or take the texts from
`generated/`.

## A note on the package documentation in D2 and D3

The documentation of the calculation packages was given to the agent unchanged,
and it is archived unchanged (`THIRD-PARTY-NOTICES.md` names the sections and
their origin). Readers who use D2 or D3 should know four things about that text:

- The usage examples of `biometeo.mPET` and `biometeo.PET` list the arguments
  as `(Ta, VP, v, Tmrt, …)`. The signatures of the two routines, shown directly
  above the examples, are `(Ta, VP, Tmrt, v, …)`. A positional call that follows
  the example passes the wind speed as Tmrt and Tmrt as the wind speed.
- The text of `biometeo.UTCI` describes `v` as the wind speed at 1.1 m above the
  ground. The contract of this study computes UTCI from the wind speed at 10 m
  (provision C-2).
- The usage example of `biometeo.UTCI` calls `UTCI_apporf.UTCI_app_cal(…)`, a
  routine inside the package. The framework calls `biometeo.UTCI` itself.
- The text keeps the cross-references of the packages' own documentation
  (citation keys such as `[Hoppe1999]_`, references such as `:py:class:`).
  Their targets are in the documentation of the packages, not in this archive.

## The folder an agent worked in

`build_sandbox.py` builds the folder for one level and one platform from an
explicit list of files; a file that is not on the list is not in the folder.

```bash
python levels/build_sandbox.py --level D4 --platform claude --out NEW_DIR
python levels/build_sandbox.py --manifest        # files and hashes of every template
```

The three platforms differ in three places:

| | Claude Code | OpenAI Codex | Google Antigravity |
|---|---|---|---|
| Instruction file loaded at the start | `CLAUDE.md` | `AGENTS.md` | `GEMINI.md`, or `AGENTS.md` followed by `GEMINI.md` |
| Where the skills are (D4, D4-V) | `.claude/skills/` | `.agents/skills/` | `.agents/skills/` |
| Additional plain file (D4, D4-V) | None | `CLAUDE.md` with the full instruction text | `CLAUDE.md` with the full instruction text |

- Antigravity cuts every instruction file at 24,000 bytes, and the texts of D3
  and D4 are longer. It loads `AGENTS.md` and `GEMINI.md`, in that order, so the
  text is delivered there in two files, divided at one heading; put together
  they are the text of the level, byte for byte. The shorter texts of D1 and D2
  are delivered in `GEMINI.md` alone. One consequence: the sentence at the top
  of the instruction file of D4 that says the three files carry exactly the same
  text does not hold in the folder built for Antigravity.
- The skill files point to `../../../CLAUDE.md` in several places. On the two
  platforms that do not load a file of that name, the folder of D4 therefore
  also carries the full instruction text as a plain file called `CLAUDE.md`.
- The other files (framework, contract documents, content of the skills) are
  byte for byte those of the folder built for Claude Code.

The folders that the programs of this archive build have the hashes that the
study recorded for the folders its runs started from (checked when this release
was put together):

| Platform | Level | Instruction file(s) | Files | SHA-256 over the template |
|---|---|---|---|---|
| Claude Code | D0 | none | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| Claude Code | D1 | `CLAUDE.md` | 1 | `176511e6c5e43f8b193c2b1d45e4556e2fc7fa5efcec73e8c8a15bb87f0b2997` |
| Claude Code | D2 | `CLAUDE.md` | 1 | `39b5eacee2c49f4acb242e37cbe12f8266f1b6c0caf44df3a7883141ec9b6f37` |
| Claude Code | D3 | `CLAUDE.md` | 1 | `36e967b595e954c47f38322bdc976a42b41db6a6876ba081d6d8cbb284b0fa9c` |
| Claude Code | D4 | `CLAUDE.md` | 49 | `f8472d9d34ed1970df42b9aced7cf8cf642e9831ee70c34249ed1894310be5f2` |
| Claude Code | D4-V | `CLAUDE.md` | 49 | `ffd2091b22832ab4b6d7a332f48fe8b5a12289549fb05a0381e276b3eb48a9ab` |
| OpenAI Codex | D0 | none | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| OpenAI Codex | D1 | `AGENTS.md` | 1 | `5865771ebb037aa2d372dc07cf7d14940c829055219aaa9bb816d928cc1661c0` |
| OpenAI Codex | D2 | `AGENTS.md` | 1 | `c5c23964a9483615f364949ec47df575af8dcbb8102306231fb9fa644ae02fef` |
| OpenAI Codex | D3 | `AGENTS.md` | 1 | `8a0f3f20ec45dd50210442886f54053452419c602b08979f048e19df5c6d156d` |
| OpenAI Codex | D4 | `AGENTS.md` | 50 | `56dbdb84873b24c8668eed243dd06418c0c762412e7f09056df80b49cf7dcf45` |
| OpenAI Codex | D4-V | `AGENTS.md` | 50 | `116ae23a932371e5006addd18a1947cb34fe59468d27644a46980f792853a988` |
| Google Antigravity | D0 | none | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| Google Antigravity | D1 | `GEMINI.md` | 1 | `3482a4fa83a48340a1d5870120f116c5d9cf4af29f3b1dd42beebbb97960c2fa` |
| Google Antigravity | D2 | `GEMINI.md` | 1 | `dcf129b373fabc0502ab153179d8588b5691851210d5f1cbc85e6393f1922baa` |
| Google Antigravity | D3 | `AGENTS.md` + `GEMINI.md` | 2 | `9a830004ecee1dca5e3aa8f656076a8a71d7069944d85e9f8651b82fe3e6f7f8` |
| Google Antigravity | D4 | `AGENTS.md` + `GEMINI.md` | 51 | `dd1752ae5a89cec469320e66caddf6ca591c285a980600add891c4616aa2f94a` |
| Google Antigravity | D4-V | `AGENTS.md` + `GEMINI.md` | 51 | `5a7c5de74a1dc9356b4f8421d1af3ea2c2a51157a6ca3ca4dce27da6ba967a55` |

The hash over a template is the SHA-256 of the list of its files with the
SHA-256 of each, as `build_sandbox.py --manifest` prints it. A level without
files has the hash of the empty list.
