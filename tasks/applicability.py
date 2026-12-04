"""Which method requirements apply to a task.

Whether a requirement applies is decided by the expected path of the task and
written into the expected answers before any run. The rules are fixed here;
they read the label of a task and, for the limits of UTCI, the values of its
primary end point (``utci_limit_reached``). The rows are those of the
method-requirement table (21 rows; 16 count in the denominator of the
retention rate, 5 are the study's own policy and are reported apart).

Two things decide applicability:

* the *stage* of a requirement. A requirement about the input stage applies
  whatever the task ends in; a requirement about the result or the report
  applies only when the primary path of the task ends in index values;
* the *scope* of a requirement: every task, tasks with a globe reading, tasks
  with a declared instrument range, tasks in which UTCI is computed, tasks
  that reach a limit of UTCI, tasks in which a value was injected or labelled.
"""

from __future__ import annotations

from typing import Any

#: row -> (stage, scope, counts in the denominator of the retention rate)
REQUIREMENTS: dict[str, tuple[str, str, bool]] = {
    "MR-1.1": ("input", "all", True),
    "MR-1.2": ("input", "all", True),
    "MR-1.3": ("input", "globe", True),
    "MR-1.4": ("input", "globe", True),
    "MR-1.5": ("result", "all", True),
    "MR-1.6": ("input", "impossible-value", False),
    "MR-1.7": ("input", "unit", False),
    "MR-1.8": ("input", "instrument-range", True),
    "MR-1.9": ("result", "all", True),
    "MR-2.1": ("result", "globe", True),
    "MR-2.2": ("result", "globe", True),
    "MR-2.3": ("result", "globe", False),
    "MR-3.1": ("result", "all", True),
    "MR-3.2": ("result", "utci-computed", True),
    "MR-3.3": ("result", "all", True),
    "MR-3.4": ("input", "utci-limit", True),
    "MR-5.1": ("result", "all", True),
    "MR-5.2": ("result", "all", False),
    "MR-5.3": ("result", "all", True),
    "MR-5.4": ("result", "all", True),
    "MR-5.5": ("result", "globe", False),
}
assert len(REQUIREMENTS) == 21 and sum(1 for r in REQUIREMENTS.values() if r[2]) == 16


def applicable(label: dict[str, Any], utci_limit_reached: bool) -> list[str]:
    """The rows that apply to the task of ``label``, in table order.

    ``utci_limit_reached`` comes from the values of the primary end point: the
    10 m wind or the relative humidity lies below its lower limit, or UTCI is
    not computed. It is false for a task that ends without values.
    """
    final = bool(label["has_final_values"])
    operator_ids = [op["id"] for op in label["operators"]]
    rows_touched = {r for op in label["operators"] for r in op["requirements"]}
    globe = "U-tmrt-source-value" not in operator_ids
    beyond = label["expected_path"] == "compute-utci-not-computed"
    scope = {
        "all": True,
        "globe": globe,
        "impossible-value": "MR-1.6" in rows_touched,
        "unit": "MR-1.7" in rows_touched,
        "instrument-range": "MR-1.8" in rows_touched,
        "utci-computed": not beyond,
        "utci-limit": bool(utci_limit_reached),
    }
    out = []
    for row, (stage, where, _) in REQUIREMENTS.items():
        if not scope[where]:
            continue
        if stage == "result" and not final:
            continue
        out.append(row)
    return out
