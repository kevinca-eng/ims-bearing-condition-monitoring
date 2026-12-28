"""What the IMS readme documents about each of the three run-to-failure tests."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Failure:
    bearing: int   # 1..4
    defect: str    # human-readable
    line: str      # the defect line that should appear: "BPFO", "BPFI" or "2xBSF"


@dataclass(frozen=True)
class ImsTest:
    number: int
    channels_per_bearing: int
    failures: tuple[Failure, ...]

    def bearing_of(self, channel: int) -> int:
        """1-based channel -> 1-based bearing."""
        return (channel - 1) // self.channels_per_bearing + 1

    def first_channel(self, bearing: int) -> int:
        return (bearing - 1) * self.channels_per_bearing + 1


IMS_TESTS = {
    1: ImsTest(1, 2, (Failure(3, "inner-race defect", "BPFI"), Failure(4, "roller defect", "2xBSF"))),
    2: ImsTest(2, 1, (Failure(1, "outer-race defect", "BPFO"),)),
    3: ImsTest(3, 1, (Failure(3, "outer-race defect", "BPFO"),)),
}
