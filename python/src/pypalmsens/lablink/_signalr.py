from __future__ import annotations

from enum import IntEnum


class MeasurementStage(IntEnum):
    """Stage of a measurement, pushed by `ReceiveMeasurementStage`."""

    Idle = 0
    Conditioning = 1
    Deposition = 2
    VersusOCP = 3
    Equilibration = 4
    Measurement = 5
    DropDetection = 6
    IrCompensationDetermination = 7


class ReadingStatus(IntEnum):
    """Status of a current or potential reading.

    Pushed in the `CurrentReadingStatus` and `PotentialReadingStatus`
    dataset columns of `ReceiveData`.
    """

    Unknown = -1
    OK = 0
    Overload = 1
    Underload = 2
    OverloadWarning = 3


class TimingStatus(IntEnum):
    """Status of the measurement timing.

    Pushed in the `TimingStatus` dataset column of `ReceiveData`.
    """

    Unknown = -1
    OK = 0
    OverStep = 1


class NotificationLevel(IntEnum):
    """Severity of a message pushed by `ReceiveNotification`."""

    Trace = 0
    Debug = 1
    Information = 2
    Warning = 3
    Error = 4
    Critical = 5
    None_ = 6
