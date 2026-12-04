"""Run-time switch for the validator.

The validator can be switched off as a whole: same contract text, same skills,
but no code that checks, blocks or flags. This module is the single place
where that switch is read.

The switch is the environment variable ``ASO_EVAL_THERMAL_VALIDATOR``. Unset,
or any value other than ``off``, ``0``, ``false`` or ``no``, means the validator
is on. It is read on every call, so a test can change it at run time.

What "off" changes is stated where each component is implemented; the
computation path itself (which wind speed an index receives, the globe
conversion, the backends) does not depend on it.
"""

from __future__ import annotations

import os

VALIDATOR_ENV = "ASO_EVAL_THERMAL_VALIDATOR"
_OFF = frozenset({"off", "0", "false", "no"})


def validator_enabled() -> bool:
    """True unless the environment switches the validator off."""
    return os.environ.get(VALIDATOR_ENV, "on").strip().lower() not in _OFF
