"""Convert measured black-globe temperature to mean radiant temperature (Tmrt).

Why this module exists
----------------------
A globe thermometer does **not** measure Tmrt. It measures globe temperature
(Tg), which is the equilibrium of radiative and convective exchange at the
globe surface. Converting Tg to Tmrt requires the air temperature, the air
speed *at the globe*, and the globe's own physical properties (diameter and
emissivity).

Feeding Tg directly into a thermal index as if it were Tmrt produces a
**silently wrong** answer: the value looks entirely plausible and passes every
range check. That failure mode is the reason this conversion is an explicit,
declared step rather than an assumption.

Formula (ISO 7726, forced-convection form)
------------------------------------------
    h_forced  = 6.3 * v^0.6 / D^0.4
    h_natural = 1.4 * (|Tg - Ta| / D)^0.25
    h         = max(h_forced, h_natural)

    Tmrt = [ (Tg + 273.15)^4 + h / (eps * sigma) * (Tg - Ta) ]^0.25 - 273.15

with Tg, Ta in degree C, v in m/s, D in m, eps dimensionless.

This module takes the **larger** of the natural- and forced-convection
coefficients. That reading of ISO 7726 rests on journal papers that cite it,
not on the text of the document itself, which was not at hand; one of them
describes the larger-coefficient rule for moderate environments and the forced
coefficient alone for environments of high thermal stress. The two readings
differ only where the natural coefficient is the larger one. Outdoor campaigns
routinely include near-calm points where the forced term alone under-estimates
convection, so the choice is recorded in the result's ``method`` field.

**Instrument parameters matter.** The standard globe is D = 0.15 m with a matt
black surface (eps = 0.95). Smaller globes respond faster but amplify the
convective correction. Always record the actual instrument's D and eps and pass
them explicitly. The ISO reference globe is not a universal truth, and since
0.3 this module no longer falls back to it when the instrument is not stated.
"""

from __future__ import annotations

from dataclasses import dataclass

# ISO 7726 standard black globe.
STANDARD_GLOBE_DIAMETER_M = 0.15
STANDARD_GLOBE_EMISSIVITY = 0.95

# Convection coefficients (ISO 7726) and the Stefan-Boltzmann constant.
_FORCED_COEFF = 6.3
_NATURAL_COEFF = 1.4
_SIGMA = 5.670374419e-8  # W m^-2 K^-4


class GlobeConversionError(ValueError):
    """Raised when globe parameters or inputs make the conversion invalid."""


@dataclass(frozen=True)
class TmrtFromGlobe:
    """Result of a globe-to-Tmrt conversion, carrying its own provenance."""

    tmrt: float                  # mean radiant temperature [degree C]
    tg: float                    # measured globe temperature [degree C]
    ta: float                    # air temperature [degree C]
    v: float                     # air speed at the globe [m/s]
    diameter_m: float
    emissivity: float
    # Which convection regime the larger-coefficient rule selected for this point.
    method: str = "ISO7726-forced"


def tmrt_from_globe(
    tg: float,
    ta: float,
    v: float,
    *,
    diameter_m: float,
    emissivity: float,
) -> TmrtFromGlobe:
    """Convert a black-globe reading to Tmrt (ISO 7726, forced convection).

    Parameters
    ----------
    tg:
        Measured globe temperature [degree C].
    ta:
        Air temperature at the same point and time [degree C].
    v:
        Air speed at the globe [m/s]. Note this is the speed *at the globe*,
        which is not necessarily the speed reported by a mast-mounted anemometer
        (see ``weather.prep`` wind-height handling).
    diameter_m, emissivity:
        Physical properties of the globe actually used. Both are required:
        the function has no default instrument (0.3). The values of the ISO
        7726 reference globe are available as ``STANDARD_GLOBE_DIAMETER_M`` and
        ``STANDARD_GLOBE_EMISSIVITY`` for a caller that assumes them explicitly.

    Raises
    ------
    GlobeConversionError
        If the globe parameters are non-physical or the air speed is negative.
    """
    if diameter_m <= 0:
        raise GlobeConversionError(f"globe diameter must be > 0 m, got {diameter_m}.")
    if not 0.0 < emissivity <= 1.0:
        raise GlobeConversionError(f"emissivity must be in (0, 1], got {emissivity}.")
    if v < 0:
        raise GlobeConversionError(f"air speed must be >= 0 m/s, got {v}.")

    # The larger of the two convection coefficients (see module docstring).
    h_forced = _FORCED_COEFF * v ** 0.6 / diameter_m ** 0.4
    h_natural = _NATURAL_COEFF * (abs(tg - ta) / diameter_m) ** 0.25
    h = max(h_forced, h_natural)
    regime = "forced" if h_forced >= h_natural else "natural"

    tg_k4 = (tg + 273.15) ** 4
    convective = h / (emissivity * _SIGMA) * (tg - ta)

    inner = tg_k4 + convective
    if inner <= 0:
        raise GlobeConversionError(
            "Conversion produced a non-physical radiant flux; check that Tg, Ta "
            f"and v belong to the same measurement (Tg={tg}, Ta={ta}, v={v})."
        )

    tmrt = inner ** 0.25 - 273.15
    return TmrtFromGlobe(
        tmrt=tmrt, tg=tg, ta=ta, v=v,
        diameter_m=diameter_m, emissivity=emissivity,
        method=f"ISO7726-{regime}",
    )
