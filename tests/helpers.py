"""Builders for test inputs whose reference conditions are declared.

The framework computes nothing for a record that leaves a reference
condition open. Tests that are about something else use these builders so that
each test states only what it is about.
"""

from __future__ import annotations

from dataclasses import replace

from aso_eval_thermal import ThermalInputs, prepare

#: A measured Tmrt, wind and sensors at 1.1 m: nothing is left open.
DECLARED = {"wind_height": 1.1, "sensor_height": 1.1, "tmrt_source": "measured"}

#: A globe reading from a 50 mm globe, everything declared.
GLOBE = {"wind_height": 1.1, "sensor_height": 1.1, "tmrt_source": "globe",
         "globe_diameter": 0.05, "globe_emissivity": 0.95}

#: The ISO 7726 reference globe, for direct calls of the conversion.
ISO_GLOBE = {"diameter_m": 0.15, "emissivity": 0.95}


def record(**fields) -> dict:
    """A raw record with the reference conditions of ``DECLARED`` plus ``fields``."""
    return {**DECLARED, **fields}


def declared_inputs(ta: float, rh: float, tmrt: float, v: float, **more) -> ThermalInputs:
    """Inputs prepared from a fully declared record (wind measured at 1.1 m)."""
    return prepare(record(ta=ta, rh=rh, tmrt=tmrt, v=v, **more))


def altered(base: ThermalInputs, **changes) -> ThermalInputs:
    """A copy of prepared inputs with some fields overwritten by hand."""
    return replace(base, **changes)
