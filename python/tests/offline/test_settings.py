from __future__ import annotations

from typing import Any

import pytest
from PalmSens import CorrosionTechniques, Techniques
from pydantic import ValidationError

import pypalmsens as ps
from pypalmsens._methods.adapters import technique_adapter
from pypalmsens._methods.mask import (
    get_extra_value_mask,
    set_extra_value_mask,
)


def test_set_extra_value_mask():
    obj = Techniques.CyclicVoltammetry()
    assert obj.ExtraValueMsk.value__ == 0

    set_extra_value_mask(
        obj=obj,
        record_auxiliary_input=True,
        record_cell_potential=True,
        record_we_potential=True,
    )
    assert obj.ExtraValueMsk.value__ == 274

    dct = get_extra_value_mask(obj)

    assert dct['record_auxiliary_input']
    assert dct['record_cell_potential']
    assert dct['record_we_potential']
    assert not dct['enable_bipot_current']
    assert not dct['record_forward_and_reverse_currents']
    assert not dct['record_we_current']

    set_extra_value_mask(
        obj=obj,
        enable_bipot_current=True,
        record_forward_and_reverse_currents=True,
        record_we_current=True,
    )
    assert obj.ExtraValueMsk.value__ == 101

    dct = get_extra_value_mask(obj)

    assert dct['enable_bipot_current']
    assert dct['record_forward_and_reverse_currents']
    assert dct['record_we_current']
    assert not dct['record_auxiliary_input']
    assert not dct['record_cell_potential']
    assert not dct['record_we_potential']


def test_AutorangingCurrentSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.CurrentRange(max='100uA', min='100nA', start='10uA')
    params._export(obj)

    assert obj.Ranging.MaximumCurrentRange.Description == '100 uA'
    assert obj.Ranging.MinimumCurrentRange.Description == '100 nA'
    assert obj.Ranging.StartCurrentRange.Description == '10 uA'

    new_params = ps.settings.CurrentRange()
    new_params._import(obj)

    assert new_params == params


def test_AutorangingPotentialSettings():
    obj = Techniques.Potentiometry()

    params = ps.settings.PotentialRange(
        max='100mV',
        min='1mV',
        start='10mV',
    )
    params._export(obj)

    assert obj.RangingPotential.MaximumPotentialRange.Description == '100 mV'
    assert obj.RangingPotential.MinimumPotentialRange.Description == '1 mV'
    assert obj.RangingPotential.StartPotentialRange.Description == '10 mV'

    new_params = ps.settings.PotentialRange()
    new_params._import(obj)

    assert new_params == params


def test_PretreatmentSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.Pretreatment(
        deposition_potential=12,
        deposition_time=34,
        conditioning_potential=56,
        conditioning_time=78,
    )
    params._export(obj)

    assert obj.DepositionPotential == 12
    assert obj.DepositionTime == 34
    assert obj.ConditioningPotential == 56
    assert obj.ConditioningTime == 78

    new_params = ps.settings.Pretreatment()
    new_params._import(obj)

    assert new_params == params


@pytest.mark.parametrize(
    'data',
    (
        pytest.param(
            {
                'class': Techniques.CyclicVoltammetry,
                'potentials': ['vertex1', 'vertex2', 'begin'],
                'mode': 7,
            },
            id='cv',
        ),
        pytest.param(
            {'class': Techniques.ImpedimetricMethod, 'potentials': ['potential'], 'mode': 1},
            id='eis',
        ),
        pytest.param(
            {'class': Techniques.AmperometricDetection, 'potentials': ['potential'], 'mode': 1},
            id='ad',
        ),
        pytest.param(
            {'class': Techniques.LinearSweep, 'potentials': ['begin', 'end'], 'mode': 3},
            id='lsv',
        ),
    ),
)
def test_VersusOcpSettings(data):
    obj = data['class']()

    params = ps.settings.VersusOCP(
        potentials=data['potentials'],
        timeout=200.0,
        stability_criterion=123,
    )
    params._export(obj)

    assert obj.OCPmode == data['mode']
    assert obj.OCPMaxOCPTime == 200
    assert obj.OCPStabilityCriterion == 123

    new_params = ps.settings.VersusOCP()
    new_params._import(obj)

    assert new_params == params


def test_BipotSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.BiPot(
        mode='offset',
        potential=10.0,
        current_range={
            'max': '100uA',
            'min': '10nA',
            'start': '10uA',
        },
    )
    params._export(obj)

    assert obj.BipotModePS == Techniques.CyclicVoltammetry.EnumPalmSensBipotMode(1)
    assert obj.BiPotPotential == 10.0
    assert obj.BipotRanging.MaximumCurrentRange.Description == '100 uA'
    assert obj.BipotRanging.MinimumCurrentRange.Description == '10 nA'
    assert obj.BipotRanging.StartCurrentRange.Description == '10 uA'

    new_params = ps.settings.BiPot()
    new_params._import(obj)

    assert new_params == params


def test_BipotSettings_fixed():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.BiPot(mode='constant', current_range='10mA')
    params._export(obj)

    assert obj.BipotModePS == Techniques.CyclicVoltammetry.EnumPalmSensBipotMode(0)
    assert obj.BipotRanging.MaximumCurrentRange.Description == '10 mA'
    assert obj.BipotRanging.MinimumCurrentRange.Description == '10 mA'
    assert obj.BipotRanging.StartCurrentRange.Description == '10 mA'

    new_params = ps.settings.BiPot()
    new_params._import(obj)

    assert new_params == params


def test_PostMeasurementSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.PostMeasurement(
        cell_on_after_measurement=True,
        standby_potential=123,
        standby_time=678,
    )
    params._export(obj)

    assert obj.CellOnAfterMeasurement is True
    assert obj.StandbyPotential == 123
    assert obj.StandbyTime == 678

    new_params = ps.settings.PostMeasurement()
    new_params._import(obj)

    assert new_params == params


def test_CurrentLimitSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.CurrentLimits(
        min=123.0,
        max=678.0,
    )
    params._export(obj)

    assert obj.UseLimitMinValue is True
    assert obj.LimitMinValue == 123.0
    assert obj.UseLimitMaxValue is True
    assert obj.LimitMaxValue == 678.0

    new_params = ps.settings.CurrentLimits()
    new_params._import(obj)

    assert new_params == params


def test_PotentialLimitSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.PotentialLimits(
        min=123.0,
        max=678.0,
    )
    params._export(obj)

    assert obj.UseLimitMinValue is True
    assert obj.LimitMinValue == 123.0
    assert obj.UseLimitMaxValue is True
    assert obj.LimitMaxValue == 678.0

    new_params = ps.settings.PotentialLimits()
    new_params._import(obj)

    assert new_params == params


def test_ChargeLimitSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.ChargeLimits(
        min=123.0,
        max=678.0,
    )
    params._export(obj)

    assert obj.UseChargeLimitMin is True
    assert obj.ChargeLimitMin == 123.0
    assert obj.UseChargeLimitMax is True
    assert obj.ChargeLimitMax == 678.0

    new_params = ps.settings.ChargeLimits()
    new_params._import(obj)

    assert new_params == params


def test_IrDropCompensationSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.IrDropCompensation(
        resistance=123.0,
    )
    params._export(obj)

    assert obj.UseIRDropComp is True
    assert obj.IRDropCompRes == 123

    new_params = ps.settings.IrDropCompensation()
    new_params._import(obj)

    assert new_params == params


def test_TriggerAtEquilibrationSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.EquilibrationTriggers(
        d0=True,
        d1=False,
        d2=True,
        d3=True,
    )
    params._export(obj)

    assert obj.UseTriggerOnEquil is True
    assert obj.TriggerValueOnEquil == 13

    new_params = ps.settings.EquilibrationTriggers()
    new_params._import(obj)

    assert new_params == params

    assert any(params.to_list())
    params.clear()
    assert not any(params.to_list())


def test_TriggerAtMeasurementSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.MeasurementTriggers(
        d0=True,
        d1=True,
        d2=False,
        d3=True,
    )
    params._export(obj)

    assert obj.UseTriggerOnStart is True
    assert obj.TriggerValueOnStart == 11

    new_params = ps.settings.MeasurementTriggers()
    new_params._import(obj)

    assert new_params == params

    assert any(params.to_list())
    params.clear()
    assert not any(params.to_list())


def test_TriggerAtDelaySettings():
    obj = Techniques.PulsedAmpDetection()

    params = ps.settings.DelayTriggers(
        delay=1.0,
        d0=True,
        d1=True,
        d2=False,
        d3=True,
    )
    params._export(obj)

    assert obj.UseTriggerOnDelay is True
    assert obj.TriggerValueOnDelay == 11
    assert obj.TriggerDelayPeriod == 1.0

    new_params = ps.settings.DelayTriggers()
    new_params._import(obj)

    assert new_params == params

    assert any(params.to_list())
    params.clear()
    assert not any(params.to_list())


def test_TriggerAtEquilibrationSettings_all_false():
    obj = Techniques.CyclicVoltammetry()
    params = ps.settings.EquilibrationTriggers(
        d0=False,
        d1=False,
        d2=False,
        d3=False,
    )
    params._export(obj)
    assert obj.UseTriggerOnEquil is False
    assert obj.TriggerValueOnEquil == 0


def test_TriggerAtMeasurementSettings_all_false():
    obj = Techniques.CyclicVoltammetry()
    params = ps.settings.MeasurementTriggers(
        d0=False,
        d1=False,
        d2=False,
        d3=False,
    )
    params._export(obj)
    assert obj.UseTriggerOnStart is False
    assert obj.TriggerValueOnStart == 0


def test_TriggerAtDelaySettings_all_false():
    obj = Techniques.PulsedAmpDetection()
    params = ps.settings.DelayTriggers(
        d0=False,
        d1=False,
        d2=False,
        d3=False,
    )
    params._export(obj)
    assert obj.UseTriggerOnDelay is False
    assert obj.TriggerValueOnDelay == 0


def test_MultiplexerSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.Multiplexer(
        mode='consecutive',
        channels=[1, 3, 5],
        connect_se_we=True,
        combine_re_ce=True,
        common_re_ce=True,
        unused_we='ground',
    )
    params._export(obj)

    assert int(obj.MuxMethod) == 0
    for i, v in enumerate([True, False, True, False, True]):
        assert obj.UseMuxChannel[i] is v

    assert obj.MuxSett.ConnSEWE is True
    assert obj.MuxSett.ConnectCERE is True
    assert obj.MuxSett.CommonCERE is True
    assert int(obj.MuxSett.UnselWE) == 1

    new_params = ps.settings.Multiplexer()
    new_params._import(obj)

    assert new_params == params


@pytest.mark.parametrize('channels', ([1, 128], [1], []))
def test_MultiplexerSettings_channel_numbers(channels: list[int]):
    params = ps.settings.Multiplexer(mode='consecutive', channels=channels)

    obj = Techniques.CyclicVoltammetry()
    params._export(obj)

    ret = [i + 1 for i, v in enumerate(obj.UseMuxChannel) if v]
    assert ret == channels


@pytest.mark.parametrize('channels', ([0], [0, 1, 2], [129], [-1]))
def test_MultiplexerSettings_channel_numbers_fail(channels: list[int]):
    with pytest.raises(ValidationError, match='1-based'):
        _ = ps.settings.Multiplexer(mode='consecutive', channels=channels)


def test_PeakSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.DataProcessing(
        smooth_level=1,
        min_width=13,
        min_height=37,
    )
    params._export(obj)

    assert obj.SmoothLevel == 1
    assert obj.MinPeakWidth == 13
    assert obj.MinPeakHeight == 37

    new_params = ps.settings.DataProcessing()
    new_params._import(obj)

    assert new_params == params


def test_GeneralSettings():
    obj = Techniques.CyclicVoltammetry()

    params = ps.settings.General(
        save_on_internal_storage=True,
        use_hardware_sync=True,
        notes='testtest',
        power_frequency=60,
    )
    params._export(obj)

    assert obj.SaveOnDevice
    assert obj.UseHWSync
    assert obj.Notes == 'testtest'
    assert obj.PowerFreq == 60

    new_params = ps.settings.General()
    new_params._import(obj)

    assert new_params == params


@pytest.mark.parametrize(
    'params,expected',
    [
        ({'id': 'cv', 'general': {'use_hardware_sync': True}}, True),
        ({'id': 'cv', 'general': {'use_hardware_sync': False}}, False),
        ({'id': 'ms', 'script': 'set_channel_sync 1\n'}, True),
        ({'id': 'ms', 'script': 'set_channel_sync 0\n'}, False),
    ],
)
def test_hardware_sync_flag(params: dict[str, Any], expected: bool):
    method = technique_adapter.validate_python(params)

    assert method._use_hardware_sync is expected


def test_MaterialSettings():
    obj = CorrosionTechniques.LinearPolarization()

    params = ps.settings.Material(
        surface_area=123.0,
        weight=456.0,
        density=789.0,
        b_anodic=111.0,
        b_cathodic=222.0,
    )
    params._export(obj)

    assert obj.Area == 123
    assert obj.Weight == 456
    assert obj.Density == 789
    assert obj.Ba == 111.0
    assert obj.Bc == 222.0

    new_params = ps.settings.Material()
    new_params._import(obj)

    assert new_params == params
