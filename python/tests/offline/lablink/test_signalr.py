"""Offline tests pinning SignalR enum values to the tables documented in events.md."""

from __future__ import annotations

from pypalmsens.lablink import MeasurementStage, NotificationLevel, ReadingStatus, TimingStatus


def test_measurement_stage_values() -> None:
    assert [(e.value, e.name) for e in MeasurementStage] == [
        (0, 'Idle'),
        (1, 'Conditioning'),
        (2, 'Deposition'),
        (3, 'VersusOCP'),
        (4, 'Equilibration'),
        (5, 'Measurement'),
        (6, 'DropDetection'),
        (7, 'IrCompensationDetermination'),
    ]


def test_reading_status_values() -> None:
    assert [(e.value, e.name) for e in ReadingStatus] == [
        (-1, 'Unknown'),
        (0, 'OK'),
        (1, 'Overload'),
        (2, 'Underload'),
        (3, 'OverloadWarning'),
    ]


def test_timing_status_values() -> None:
    assert [(e.value, e.name) for e in TimingStatus] == [
        (-1, 'Unknown'),
        (0, 'OK'),
        (1, 'OverStep'),
    ]


def test_notification_level_values() -> None:
    assert [(e.value, e.name) for e in NotificationLevel] == [
        (0, 'Trace'),
        (1, 'Debug'),
        (2, 'Information'),
        (3, 'Warning'),
        (4, 'Error'),
        (5, 'Critical'),
        (6, 'None_'),
    ]
