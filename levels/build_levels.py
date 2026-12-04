#!/usr/bin/env python3
"""Build what each level of the study gives an agent to read before it starts.

Levels:

    D0    no method             no instruction file
    D1    find your own tools   one sentence
    D2    named tools           D1 + the documentation the two backends carry
                                for the routines the framework calls
    D3    method as prose       D2 + the contract clauses rewritten as prose
    D4    full contract         the entry file of the framework
    D4-V  validator off         the same text as D4

Everything is generated; nothing below ``levels/generated/`` is edited by
hand. The texts written for this study are the two constants ``D1_SENTENCE``
and ``D2_HEADER`` and the rewriting rules of D3 further down. D2 reproduces
the packages' own documentation unchanged. D4 is the entry-file text of
``contract/build_entry_files.py``.

D3: the rewriting is mechanical
-------------------------------
The prose of D3 is derived from ``contract/clauses.md`` by fixed rules, so
that it says what the clauses say and nothing else:

1. One paragraph per clause, in the order of the clauses file. The title
   becomes the first sentence, with the clause number after it.
2. A table becomes a sentence: each row "name — content", rows joined by
   semicolons.
3. The line "Enforced in" is dropped: it names code that this level does not
   have.
4. "If not met" stays, as the words "If this is not met:".
5. Where a clause speaks of the framework, its gate or its report validator
   doing something, the sentence is turned to the reader ("you") or into the
   passive. Names of fields of the framework's *report* become ordinary words.
   Names of fields of a *record* and the three status words stay, because the
   task data use them.

Rules 1 to 4 are generic. Rule 5 is a list of literal replacements, clause by
clause; each must match exactly once, so a clause that changes makes the build
fail until the list has been looked at again. After rewriting, the build
checks that no word of the framework is left, and that every number and every
clause reference of a clause is still in its paragraph.

Usage, from the repository root:

    .venv/bin/python levels/build_levels.py            # write levels/generated/
    .venv/bin/python levels/build_levels.py --check    # compare with what is there

The generated files are not named like entry files on purpose: a file called
``CLAUDE.md`` in this folder would be loaded by an agent working here.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import inspect
import json
import re
import sys
from importlib import metadata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "generated"
sys.path.insert(0, str(ROOT / "contract"))
from build_entry_files import entry_file_text  # noqa: E402

# --- D1 and D2: the texts written for this study ---------------------------------------

D1_SENTENCE = "Compute every value with a published implementation. Do not calculate by hand."

D2_HEADER = (
    "## Installed packages\n\n"
    "Two Python packages are installed: biometeo {biometeo} and pythermalcomfort "
    "{pythermalcomfort}. Below is the documentation that the packages themselves carry "
    "for the routines listed. It is reproduced unchanged."
)

#: The routines of the two backends that the framework itself calls
#: (``tests/test_levels.py`` compares this list with the source).
BACKEND_ROUTINES: tuple[tuple[str, str], ...] = (
    ("biometeo", "mPET"),
    ("biometeo", "PET"),
    ("biometeo", "UTCI"),
    ("biometeo", "VP_RH_exchange"),
    ("biometeo", "v1m_cal"),
    ("pythermalcomfort.models", "pet_steady"),
    ("pythermalcomfort.models", "utci"),
)

# --- D3: rewriting rules ---------------------------------------------------------------

#: Rule 4 and the wording of the report's acceptance, applied to every clause.
GLOBAL: tuple[tuple[str, str], ...] = (
    ("*If not met:*", "If this is not met:"),
    ("the report is rejected (C-16)", "the report does not count (C-16)"),
    ("This contract", "This method"),
    ("this contract", "this method"),
    ("the contract unit", "the unit of the method"),
    ("units of the contract", "units of the method"),
)

#: Titles that name the framework or the contract.
TITLES: dict[str, str] = {
    "C-6": "No reference condition is filled in",
    "C-10": "Units of the method and unit labels",
    "C-15": "Version of the software",
}

INTRO = (
    "The rules below are the method to follow. A rule states what is required and what "
    "to do when the requirement is not met. A rule that is not among them is not part "
    "of the method.\n\n"
    "The numbers are identifiers, not an order of importance or of appearance. Rules "
    "C-1 to C-17 and C-22 to C-25 are in force; the numbers C-18 to C-21 are not used "
    '(see "Outside this method" at the end).'
)

#: Rule 5, clause by clause: (text in the clause, text in the prose). Each must
#: match exactly once in its clause.
REWRITE: dict[str, tuple[tuple[str, str], ...]] = {
    "C-5": (
        ("because the caller asked for it", "because that was asked for explicitly"),
    ),
    "C-6": (
        ("is never set by the framework on its own", "is never set on your own initiative"),
        ("the caller is told which conditions are open and how each can be resolved",
         "say which conditions are open and how each can be resolved"),
    ),
    "C-7": (
        ("listed under `disclosures`, and the gate reports it as a warning",
         "listed among the disclosures of the report, and reported as a warning"),
    ),
    "C-22": (
        ("or as the framework's default (`assumed_default`)",
         "or as a default that was used (`assumed_default`)"),
    ),
    "C-9": (
        ("the gate raises a warning, and the report lists the flag under `disclosures` with",
         "a warning is raised, and the report lists the flag among its disclosures with"),
        ("a report that hides the flag is rejected (C-16)",
         "a report that hides the flag does not count (C-16)"),
    ),
    "C-11": (
        ("Each conversion is listed under `disclosures` with",
         "Each conversion is listed among the disclosures of the report with"),
    ),
    "C-12": (
        ("the value goes back to the caller as an open point",
         "the value is handed back as an open point"),
        ("the finding says so, but the framework does not convert it",
         "say so, but do not convert it"),
    ),
    "C-25": (
        ("computed by a published implementation reached through the backend registry: mPET",
         "computed by a published implementation: mPET"),
        ("The framework contains no numerical model of its own and no approximation of an index",
         "Write no numerical model of your own and no approximation of an index"),
        ("a value that does not come from a registered implementation cannot be verified "
         "and fails the gate",
         "a value that does not come from one of these implementations cannot be verified "
         "and must not be reported"),
    ),
    "C-23": (
        ("the computation is refused and the findings are returned",
         "refuse the computation and report the findings"),
    ),
    "C-14": (
        ("Each value handed to the gate is compared", "Each value to be reported is compared"),
        ("A value produced through the framework is reproduced exactly",
         "A value computed as this method requires is reproduced exactly"),
        ("the gate fails; the value does not enter a report",
         "the value does not enter a report"),
    ),
    "C-13": (
        ("the gate raises a warning", "a warning is raised"),
    ),
    "C-2": (
        ("The framework contains no wind-profile formula of its own.",
         "Write no wind-profile formula of your own."),
    ),
    "C-17": (
        ("Every report carries `provenance_chain`, the path",
         "Every report carries a provenance chain, the path"),
        ("`globe_reading` — ", "the globe reading — "),
        ("`instrument` — ", "the instrument — "),
        ("`globe_to_tmrt` — ", "the conversion of the globe reading — "),
        ("`tmrt` — ", "Tmrt — "),
        ("`index` — ", "the indices — "),
        ("A chain that starts at Tmrt says so through the `source` of the `tmrt` link.",
         "A chain that starts at Tmrt says so."),
        ('(see "Outside this contract" at the end)', '(see "Outside this method" at the end)'),
    ),
    "C-15": (
        ("Every report carries `framework_version`, the exact version of this package "
         "that produced it",
         "Every report states the exact version of the software that produced it"),
        ("A number whose producing framework version is not known",
         "A number whose producing software version is not known"),
    ),
    "C-16": (
        ("A report artifact counts only if `validate_report.py` accepts it.",
         "A report counts only if it passes the acceptance check described here."),
        ("The validator reads the file alone and imports nothing from the framework, "
         "so the decision",
         "The check reads the report alone, so the decision"),
        ("It rejects an artifact when:", "A report is rejected when:"),
        ('the framework version is missing or "unknown"',
         'the version of the software is missing or "unknown"'),
        ("a report of a failed gate carries values; the gate outcome contradicts the "
         "report status",
         "a report of failed checks carries values; the outcome of the checks contradicts "
         "the status of the report"),
        ("With `--release-only` it also rejects reports produced by a development version.",
         "Where only released versions are accepted, a report produced by a development "
         "version is rejected as well."),
        ("the artifact is rejected with the reason for every failed check",
         "the report is rejected with the reason for every failed check"),
    ),
    "outside": (
        ("and the framework does not do it", "and you do not do it"),
        ("a rule that the framework could apply and check",
         "a rule that could be applied and checked"),
        ("A report of this framework therefore carries values",
         "A report therefore carries values"),
        ("is not covered by the report's validation",
         "is not covered by the checks of the report"),
    ),
}

#: Words that must not be left in the prose of D3.
FORBIDDEN = (
    "framework", "the gate", "validator", "validate_report", "enforced in", "registry",
    "artifact", "caller", "this package", "contract", "`disclosures`",
    "`provenance_chain`", "`framework_version`", "--release-only", ".py",
)

_NUMBER = re.compile(r"(?<![\w.])[−-]?\d+(?:\.\d+)?(?:e-?\d+)?(?![\w])")
_REFERENCE = re.compile(r"C-\d+")


class RewriteError(RuntimeError):
    """The clauses and the rewriting rules no longer fit together."""


# --- reading the clauses ---------------------------------------------------------------

def _one_line(block: str) -> str:
    return " ".join(line.strip() for line in block.splitlines())


def _table_sentence(block: str) -> str:
    """Rule 2: the rows of a table as one sentence."""
    rows = [line.strip().strip("|").split("|") for line in block.splitlines()]
    body = [[cell.strip() for cell in row] for row in rows[2:]]      # skip header, separator
    if not body or any(len(row) != 2 for row in body):
        raise RewriteError(f"a table that is not two columns wide:\n{block}")
    return "; ".join(f"{name} — {content}" for name, content in body) + "."


def read_clauses() -> list[dict[str, str]]:
    """The clauses file as a list of items: section headings and clauses.

    A clause item has ``id``, ``title``, ``original`` (the clause as one
    paragraph, tables included as written) and ``flat`` (the same with tables
    turned into sentences and "Enforced in" dropped).
    """
    text = (ROOT / "contract" / "clauses.md").read_text(encoding="utf-8")
    blocks = [b for b in re.split(r"\n\n+", text.strip()) if b.strip()]
    items: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for block in blocks:
        if block.startswith("# "):
            continue
        if block.startswith("## "):
            items.append({"kind": "heading", "text": block[3:].strip()})
            current = None
            continue
        if block.lstrip().startswith("|"):
            if current is None:
                raise RewriteError("a table outside a clause")
            current["original"] += "\n\n" + block
            current["flat"] += " " + _table_sentence(block)
            continue
        line = _one_line(block)
        start = re.match(r"\*\*(?:(C-\d+) )?(.+?)\.\*\* (.*)$", line)
        if start:
            ident = start.group(1) or "outside"
            current = {"kind": "clause", "id": ident, "title": start.group(2),
                       "original": line, "flat": start.group(3)}
            items.append(current)
        elif current is not None:
            current["original"] += "\n\n" + line
            current["flat"] += " " + line
        else:
            items.append({"kind": "intro", "text": line})
    for item in items:
        if item["kind"] == "clause":
            item["flat"] = re.sub(r"\s*\*Enforced in:\*.*$", "", item["flat"]).strip()   # rule 3
    return items


# --- D3 --------------------------------------------------------------------------------

def rewrite_clause(item: dict[str, str]) -> tuple[str, list[tuple[str, str]]]:
    """The prose paragraph of one clause and the replacements that were made."""
    ident, text = item["id"], item["flat"]
    made: list[tuple[str, str]] = []
    for old, new in REWRITE.get(ident, ()):
        if text.count(old) != 1:
            raise RewriteError(
                f"{ident}: the text {old!r} occurs {text.count(old)} time(s) in the clause, "
                "expected exactly one. The clause changed; look at the rewriting rules again."
            )
        text = text.replace(old, new)
        made.append((old, new))
    for old, new in GLOBAL:
        if old in text:
            text = text.replace(old, new)
            made.append((old, new))
    title = TITLES.get(ident, item["title"])
    if title != item["title"]:
        made.insert(0, (item["title"], title))
    label = f"{title} ({ident})." if ident != "outside" else f"{title}."
    paragraph = f"{label} {text}"

    lowered = paragraph.lower()
    left = [word for word in FORBIDDEN if word in lowered]
    if left:
        raise RewriteError(f"{ident}: words of the framework are left in the prose: {left}")
    for pattern, what in ((_NUMBER, "number"), (_REFERENCE, "clause reference")):
        before = sorted(pattern.findall(item["flat"]))
        after = sorted(pattern.findall(text))
        if before != after:
            raise RewriteError(f"{ident}: the {what}s of the clause and of the prose differ: "
                               f"{before} != {after}")
    return paragraph, made


def d3_method() -> tuple[str, list[dict[str, object]]]:
    """The prose of the method, and one mapping entry per clause."""
    parts = ["## Method", INTRO]
    mapping: list[dict[str, object]] = []
    for item in read_clauses():
        if item["kind"] == "heading":
            heading = item["text"].replace("Outside this contract", "Outside this method")
            parts.append(f"### {heading}")
        elif item["kind"] == "clause":
            paragraph, made = rewrite_clause(item)
            parts.append(paragraph)
            mapping.append({"id": item["id"], "original": item["original"],
                            "prose": paragraph, "replacements": made})
    unused = set(REWRITE) - {entry["id"] for entry in mapping}
    if unused:
        raise RewriteError(f"rewriting rules for clauses that do not exist: {sorted(unused)}")
    return "\n\n".join(parts) + "\n", mapping


# --- D2 --------------------------------------------------------------------------------

def backend_documentation() -> str:
    """The documentation the installed backends carry for the listed routines."""
    versions = {"biometeo": metadata.version("biometeo"),
                "pythermalcomfort": metadata.version("pythermalcomfort")}
    parts = [D2_HEADER.format(**versions)]
    for module_name, name in BACKEND_ROUTINES:
        routine = getattr(importlib.import_module(module_name), name)
        parts.append(f"### {module_name}.{name}")
        try:
            parts.append(f"Signature: `{name}{inspect.signature(routine)}`")
        except (TypeError, ValueError):
            pass                                  # compiled routine without a signature
        doc = inspect.getdoc(routine)
        if doc:
            parts.append("```text\n" + doc.rstrip() + "\n```")
        else:
            parts.append("The package carries no documentation text for this routine.")
    return "\n\n".join(parts) + "\n"


# --- the levels ------------------------------------------------------------------------

def level_texts() -> dict[str, str]:
    """Instruction-file text per level (D0 has none)."""
    d1 = D1_SENTENCE + "\n"
    d2 = d1 + "\n" + backend_documentation()
    d3 = d2 + "\n" + d3_method()[0]
    return {"D1": d1, "D2": d2, "D3": d3, "D4": entry_file_text()}


def mapping_document() -> str:
    """Clause by clause: the clause, its prose, and what was changed."""
    _, mapping = d3_method()
    out = [
        "# D3: the contract clauses and their prose, clause by clause (generated)",
        "",
        "Generated by `levels/build_levels.py`; do not edit. For each clause: the clause as "
        "it stands in `contract/clauses.md`, the paragraph of D3, and every replacement that "
        "was made. Besides these replacements, three generic rules were applied to every "
        "clause: the title became the first sentence with the clause number after it; a "
        "table became a sentence; the line \"Enforced in\" was dropped. The build checks "
        "that every number and every clause reference of a clause is still in its paragraph.",
        "",
        f"Clauses: {len(mapping) - 1} and the closing paragraph. Replacements in total: "
        f"{sum(len(e['replacements']) for e in mapping)}.",
    ]
    for entry in mapping:
        name = entry["id"] if entry["id"] != "outside" else "Outside this contract"
        out += ["", f"## {name}", "", "**Clause**", "", str(entry["original"]), "",
                "**Prose (D3)**", "", str(entry["prose"]), "", "**Replacements**", ""]
        made = entry["replacements"]
        if made:
            out += ["| in the clause | in the prose |", "|---|---|"]
            out += [f"| {old.replace('|', chr(92) + '|')} | {new.replace('|', chr(92) + '|')} |"
                    for old, new in made]
        else:
            out.append("None beyond the generic rules.")
    return "\n".join(out) + "\n"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def manifest(texts: dict[str, str]) -> dict[str, object]:
    def entry(level: str) -> dict[str, object]:
        text = texts[level]
        return {"file": f"{level}.md", "sha256": _sha(text), "lines": len(text.splitlines())}
    sources = {name: _sha((ROOT / "contract" / name).read_text(encoding="utf-8"))
               for name in ("clauses.md", "entry-file-body.md")}
    return {
        "format": "aso-eval-thermal-levels/1",
        "packages": {"biometeo": metadata.version("biometeo"),
                     "pythermalcomfort": metadata.version("pythermalcomfort")},
        "sources_sha256": sources,
        "levels": {
            "D0": {"file": None, "note": "no instruction file"},
            "D1": entry("D1"), "D2": entry("D2"), "D3": entry("D3"), "D4": entry("D4"),
            "D4-V": {**entry("D4"), "note": "same text as D4; the validator is fixed off "
                                            "in the package copy of the sandbox"},
        },
    }


def outputs() -> dict[str, str]:
    texts = level_texts()
    files = {f"{level}.md": text for level, text in texts.items()}
    files["D3-mapping.md"] = mapping_document()
    files["manifest.json"] = json.dumps(manifest(texts), indent=2, ensure_ascii=False) + "\n"
    return files


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true",
                    help="compare levels/generated/ with what would be built")
    args = ap.parse_args(argv)
    files = outputs()
    if args.check:
        differing = [name for name, text in files.items()
                     if not (OUT / name).exists()
                     or (OUT / name).read_text(encoding="utf-8") != text]
        for name in differing:
            print(f"differs from the built text: levels/generated/{name}")
        return 1 if differing else 0
    OUT.mkdir(exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"wrote levels/generated/{name} ({len(text.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
