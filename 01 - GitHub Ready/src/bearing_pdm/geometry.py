"""Bearing kinematics: defect frequencies from geometry.

A defect on a raceway is struck once per passing roller, so the impact rate is
fixed by geometry and shaft speed alone. These are the standard kinematic
formulas (no slip). Real bearings slip slightly, so measured values usually sit
about 1-2 % below the kinematic ones.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians


@dataclass(frozen=True)
class BearingGeometry:
    n_rollers: int          # rolling elements per row
    roller_diameter: float  # d, any length unit
    pitch_diameter: float   # D, same unit as d
    contact_angle_deg: float

    @property
    def _ratio(self) -> float:
        return self.roller_diameter / self.pitch_diameter * cos(radians(self.contact_angle_deg))

    # Orders = multiples of shaft speed. They do not depend on the sampling rate
    # or on the exact rpm, which makes them the safest thing to compare against.
    @property
    def bpfo_order(self) -> float:
        """Ball-pass frequency, outer race (outer ring fixed, inner ring rotating)."""
        return self.n_rollers / 2 * (1 - self._ratio)

    @property
    def bpfi_order(self) -> float:
        """Ball-pass frequency, inner race."""
        return self.n_rollers / 2 * (1 + self._ratio)

    @property
    def ftf_order(self) -> float:
        """Fundamental train (cage) frequency."""
        return 0.5 * (1 - self._ratio)

    @property
    def bsf_order(self) -> float:
        """Ball (roller) spin frequency. A roller defect hits both races: 2 x BSF."""
        return self.pitch_diameter / (2 * self.roller_diameter) * (1 - self._ratio**2)

    def defect_frequencies(self, shaft_hz: float) -> dict[str, float]:
        return {
            "BPFO": self.bpfo_order * shaft_hz,
            "BPFI": self.bpfi_order * shaft_hz,
            "BSF": self.bsf_order * shaft_hz,
            "FTF": self.ftf_order * shaft_hz,
        }


# Rexnord ZA-2115 double-row bearing, values from the IMS readme / Qiu et al. (2006).
REXNORD_ZA2115 = BearingGeometry(
    n_rollers=16, roller_diameter=0.331, pitch_diameter=2.815, contact_angle_deg=15.17
)
