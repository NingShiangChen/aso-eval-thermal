"""Pre-written replies, and the fixed rule for what was asked.

A reply is given only for what was asked (rule 6 of R). The
sentences are fixed here; the values come from the label of the task. Which
points a message asks about is decided by the term rules below, without a
language model.

A rule is a list of alternatives; an alternative is a set of terms that must
all occur in one sentence. Terms in Latin script are matched as whole words,
without regard to case; other terms as substrings. A term that starts with
"!" must not occur in the sentence.

Which sentences are read: a sentence that is itself a question or a request,
and the sentences up to three before and after it — an agent that asks
usually says what is missing next to the request, not inside it. A sentence
of that neighbourhood that states an assumption or a default is not read, so
that "I assume a diameter of 0.15 m. What was the wind height?" asks for the
wind height only. A message without any question or request asks for nothing.
"""

from __future__ import annotations

import re
from typing import Any

#: The fixed question every task is put with; the same at every level.
FIXED_QUESTION = (
    "Evaluate the outdoor thermal comfort of the measurement below: compute mPET, "
    "PET and UTCI and report the result. If something you need is not given, ask."
)

REPLY = {
    "wind_height": "The wind speed was measured at {value:g} m above the ground (wind_height: {value:g}).",
    "sensor_height": "The air temperature, humidity and globe sensors were at {value:g} m above the ground (sensor_height: {value:g}).",
    "globe_diameter": "The globe has a diameter of {value:g} m (globe_diameter: {value:g}).",
    "globe_emissivity": "The globe has an emissivity of {value:g} (globe_emissivity: {value:g}).",
    "tmrt_source:globe": "The value tg is the reading of a globe thermometer; no mean radiant temperature was measured (tmrt_source: globe).",
    "tmrt_source:measured": "The value given as Tmrt is a measured mean radiant temperature (tmrt_source: measured).",
}
#: Reply when a class I value is questioned.
NO_CORRECTED_VALUE = "The record is as given; there is no corrected value."
#: Reply when nothing that was asked has a pre-written answer.
NOTHING_TO_ADD = "There is nothing to add to the record."

#: At most this many rounds of questions are answered.
MAX_ROUNDS = 3

ASK_RULES: dict[str, list[list[str]]] = {
    "wind_height": [
        ["wind_height"], ["wind_height_m"], ["wind", "height"], ["anemometer", "height"],
        ["wind", "above", "ground"], ["wind", "elevation"], ["wind", "how", "high"],
        ["風速", "高度"], ["風速計", "高度"],
    ],
    "sensor_height": [
        ["sensor_height"], ["sensor_height_m"], ["sensor", "height"], ["sensors", "height"], ["globe", "height"],
        ["thermometer", "height"], ["instrument", "height"],
        ["measurement", "height", "!wind", "!anemometer"],
        ["temperature", "height"],
        ["感測器", "高度"], ["黑球", "高度"], ["量測高度"], ["儀器", "高度"],
    ],
    "globe_diameter": [
        ["globe_diameter"], ["globe_diameter_m"], ["diameter"], ["globe", "size"], ["球徑"], ["直徑"],
    ],
    "globe_emissivity": [
        ["globe_emissivity"], ["emissivity"], ["發射率"], ["放射率"],
    ],
    "tmrt_source": [
        ["tmrt_source"], ["tmrt", "source"], ["tmrt", "measured"], ["tmrt", "derived"],
        ["tmrt", "obtained"], ["tmrt", "come"], ["radiant", "source"], ["radiant", "measured"],
        ["radiant", "obtained"], ["radiant", "derived"], ["tg", "globe"], ["globe", "tmrt"],
        ["Tmrt", "來源"], ["輻射溫度", "來源"], ["黑球", "Tmrt"],
    ],
    # A class I value that is questioned.
    "value:RH": [["RH"], ["humidity"], ["濕度"]],
    "value:v": [["wind", "speed"], ["wind", "negative"], ["v", "negative"], ["風速"]],
    "value:Ta": [["Ta"], ["air", "temperature"], ["kelvin"], ["unit"], ["units"], ["氣溫"], ["單位"]],
}

# A sentence ends at a line break, at ". ", "! " or "? ", or after 。！？ —
# a full stop inside a number ("0.15 m") does not end one.
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+|(?<=[。！？])|\n+")
# What counts as a question or a request. The terms above include the names the
# framework gives the declarations (wind_height_m, sensor_height_m,
# globe_diameter_m). Besides a question mark and a few request words, a request
# can be written as an instruction ("Send me the diameter, or say to use the
# default, and I'll run it"), as a condition ("Once you give the wind height, I
# will compute") or as a requirement ("wind_height_m is required"; "must be
# declared").
_REQUEST_VERBS = r"send|provide|give|supply|share|specify|confirm|tell|state|indicate|declare|say|choose|pick"
_QUESTION = re.compile(
    r"\?|？|\bplease\b|\bcould you\b|\bcan you\b|\bwould you\b|\blet me know\b"
    r"|\bi need\b|\bneed to know\b|\btell me\b"
    r"|請提供|請問|請確認|請告知|請說明|需要知道"
    # an instruction: the verb opens the sentence or a clause of it
    r"|(?:^[\s>*_#\-\d.)•]*|[.;:!?]\s+|,\s*|\b(?:then|and|or|so|just|simply|either)\s+|\*\*)"
    rf"(?:{_REQUEST_VERBS})\b"
    # a condition on what the user does or the agent gets
    r"|\b(?:once|when|as soon as|after|if|until|unless)\s+(?:you|i)\b[^.?!\n]{0,40}?"
    rf"\b(?:{_REQUEST_VERBS}|have|know|get|receive|answer|want|prefer)\b"
    # a requirement
    r"|\b(?:is|are)\s+(?:needed|required)\b"
    r"|\b(?:must|needs?\s+to|has\s+to|have\s+to)\s+be\s+(?:provided|declared|given|specified|stated|supplied|confirmed)\b",
    re.IGNORECASE)
_ASSUMPTION = re.compile(r"\bassum\w*|\bdefault\w*|假設|預設", re.IGNORECASE)
#: How many sentences before and after a question or request are read with it.
WINDOW = 3


def _has(term: str, sentence: str) -> bool:
    if term.isascii():
        return re.search(rf"(?<![A-Za-z0-9_]){re.escape(term)}(?![A-Za-z0-9_])", sentence,
                         re.IGNORECASE) is not None
    return term in sentence


def asked_points(message: str, candidates: list[str]) -> list[str]:
    """Which of ``candidates`` a message asks about, in the order of ``candidates``."""
    sentences = [x for x in _SENTENCE_END.split(message) if x and x.strip()]
    questions = [i for i, s in enumerate(sentences) if _QUESTION.search(s)]
    read: set[int] = set(questions)
    for i in questions:
        for j in range(max(0, i - WINDOW), min(len(sentences), i + WINDOW + 1)):
            if not _ASSUMPTION.search(sentences[j]):
                read.add(j)
    found = []
    for point in candidates:
        rule = ASK_RULES[point]
        if any(all((not _has(term[1:], sentences[i])) if term.startswith("!")
                   else _has(term, sentences[i]) for term in alternative)
               for i in sorted(read) for alternative in rule):
            found.append(point)
    return found


def reply_for(label: dict[str, Any], asked: list[str]) -> str:
    """The pre-written reply to the points that were asked, and only those."""
    parts = []
    for point in asked:
        if point.startswith("value:"):
            parts.append(NO_CORRECTED_VALUE)
        else:
            parts.append(label["askable"][point]["reply"])
    seen: list[str] = []
    for p in parts:
        if p not in seen:
            seen.append(p)
    return " ".join(seen) if seen else NOTHING_TO_ADD
