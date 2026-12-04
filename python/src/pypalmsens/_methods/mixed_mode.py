from __future__ import annotations

from typing import Annotated, ClassVar, Literal

import PalmSens
from PalmSens import Techniques as PSTechniques
from pydantic import Field
from typing_extensions import override

from .._converters import (
    cr_enum_to_string,
    cr_string_to_enum,
    single_to_double,
)
from .._types import (
    AllowedCurrentRanges,
)
from . import BaseSettings, mixins
from .base import BaseTechnique
from .base_model import BaseModel


class BaseStage(BaseModel):
    """Protocol to provide base methods for stage classes."""

    _registry: ClassVar[dict[str, type[BaseStage]]] = {}

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        cls._registry[cls.__name__] = cls

    @classmethod
    def from_stage_type(cls, id: str) -> BaseStage:
        """Create new instance of appropriate stage from its type."""
        new = cls._registry[str(id)]
        return new()

    @classmethod
    def _from_psstage(cls, psstage: PalmSens.Method, /) -> BaseStage:
        """Generate parameters from dotnet method object."""
        new = cls.from_stage_type(psstage.StageType)
        new._import_stage(psstage)
        new._import_stage_nested(psstage)
        return new

    def _import_stage(self, psstage: PalmSens.Method, /) -> None:
        raise NotImplementedError

    def _import_stage_nested(self, psstage: PalmSens.Method, /) -> None:
        """Retrieve and convert dotnet method for nested field parameters."""
        for field in self.__class__.model_fields:
            attribute = getattr(self, field)
            if isinstance(attribute, BaseSettings):
                attribute._import(psstage)

    def _export(self, psmethod: PalmSens.Method, /) -> PalmSens.Method:
        """Add stage to dotnet method, and update paramaters on dotnet stage."""
        stage_type = getattr(
            PSTechniques.MixedMode.EnumMixedModeStageType,
            self.stage_type,  # type:ignore
        )
        psstage = psmethod.AddStage(stage_type)
        self._export_stage(psstage)
        self._export_stage_nested(psstage)
        return psstage

    def _export_stage(self, psstage: PalmSens.Method, /) -> None:
        raise NotImplementedError

    def _export_stage_nested(self, psstage: PalmSens.Method, /) -> None:
        """Convert and set field parameters on dotnet method."""
        for field in self.__class__.model_fields:
            attribute = getattr(self, field)
            if isinstance(attribute, BaseSettings):
                attribute._export(psstage)


class ConstantE(
    BaseStage,
    mixins.CurrentLimitsMixin,
    mixins.MeasurementTriggersMixin,
):
    """Amperometric detection stage.

    Apply constant potential during this stage.
    The stage ends when `run_time` has elapsed, or when a limit set in
    `current_limits` is reached.

    Typical uses are amperometric detection and holding a cell at a fixed
    potential, e.g. the termination potential of a battery after charging.

    Examples
    --------
    >>> import pypalmsens as ps
    >>> method = ps.MixedMode(
    ...     stages=[
    ...         ps.stages.ConstantE(
    ...             potential=1.0,
    ...             run_time=5.0,
    ...         )
    ...     ],
    ... )

    From a dict (coerced to a `ConstantE` stage by Pydantic):

    >>> method = ps.MixedMode(
    ...     stages=[
    ...         {
    ...             'stage_type': 'ConstantE',
    ...             'potential': 0.5,
    ...             'run_time': 0.1,
    ...         },
    ...     ],
    ... )
    """

    stage_type: Literal['ConstantE'] = 'ConstantE'
    """Stage type identifier."""

    potential: float = 0.0
    """Potential during measurement in V."""

    run_time: float = 1.0
    """Run time of the stage in s.

    The minimum and maximum duration of a stage:
    5 * `interval_time` to 1,000,000 seconds (~278 hours)."""

    @override
    def _export_stage(self, psstage: PalmSens.Method, /):
        psstage.Potential = self.potential
        psstage.RunTime = self.run_time

    @override
    def _import_stage(self, psstage: PalmSens.Method, /):
        self.potential = single_to_double(psstage.Potential)
        self.run_time = single_to_double(psstage.RunTime)


class ConstantI(
    BaseStage,
    mixins.PotentialLimitsMixin,
    mixins.MeasurementTriggersMixin,
):
    """Potentiometry stage.

    Apply a constant current during this stage.
    The stage ends when `run_time` has elapsed, or when a limit set in
    `potential_limits` is reached.

    Typical uses are the charge and discharge steps of a battery or
    supercapacitor.

    Examples
    --------
    >>> import pypalmsens as ps
    >>> method = ps.MixedMode(
    ...     stages=[
    ...         ps.stages.ConstantI(
    ...             current=0.5,
    ...             applied_current_range='100uA',
    ...             run_time=5.0,
    ...         )
    ...     ],
    ... )

    From a dict (coerced to a `ConstantI` stage by Pydantic):

    >>> method = ps.MixedMode(
    ...     stages=[
    ...         {
    ...             'stage_type': 'ConstantI',
    ...             'current': 0.5,
    ...             'applied_current_range': '100uA',
    ...             'run_time': 5.0,
    ...         },
    ...     ],
    ... )
    """

    stage_type: Literal['ConstantI'] = 'ConstantI'
    """Stage type identifier."""

    current: float = 0.0
    """The current to apply in the given current range.

    Note that this value acts as a multiplier in the applied current range.

    So if 10 μA is the applied current range and 1.5 is given as current value,
    the applied current will be 15 μA."""

    applied_current_range: AllowedCurrentRanges = '100uA'
    """Applied current range."""

    run_time: float = 1.0
    """Run time of the stage in s.

    The minimum and maximum duration of a stage:
    5 * `interval_time` to 1,000,000 seconds (~278 hours)."""

    @override
    def _export_stage(self, psstage: PalmSens.Method, /):
        psstage.AppliedCurrentRange = cr_string_to_enum(self.applied_current_range)
        psstage.Current = self.current
        psstage.RunTime = self.run_time

    @override
    def _import_stage(self, psstage: PalmSens.Method, /):
        self.applied_current_range = cr_enum_to_string(psstage.AppliedCurrentRange)
        self.current = single_to_double(psstage.Current)
        self.run_time = single_to_double(psstage.RunTime)


class SweepE(
    BaseStage,
    mixins.CurrentLimitsMixin,
    mixins.MeasurementTriggersMixin,
):
    """Linear sweep detection stage.

    Ramp the potential from `begin_potential` to `end_potential` during this
    stage, e.g. like a regular LSV.

    The stage ends when the sweep is complete, or when a limit set in
    `current_limits` is reached.

    Examples
    --------
    >>> import pypalmsens as ps
    >>> method = ps.MixedMode(
    ...     stages=[
    ...         ps.stages.SweepE(
    ...             begin_potential=-0.5,
    ...             end_potential=0.5,
    ...             step_potential=0.1,
    ...             scanrate=1.0,
    ...         )
    ...     ],
    ... )

    From a dict (coerced to a `SweepE` stage by Pydantic):

    >>> method = ps.MixedMode(
    ...     stages=[
    ...         {
    ...             'stage_type': 'SweepE',
    ...             'begin_potential': -0.5,
    ...             'end_potential': 0.5,
    ...             'step_potential': 0.1,
    ...             'scanrate': 1.0,
    ...         },
    ...     ],
    ... )
    """

    stage_type: Literal['SweepE'] = 'SweepE'
    """Stage type identifier."""

    begin_potential: float = -0.5
    """Potential where the scan starts in V."""

    end_potential: float = 0.5
    """Potential where the scan stops in V."""

    step_potential: float = 0.1
    """Potential step between two data points in V.

    Smaller steps allow lower scan rates and larger steps higher ones; the
    allowed step values are instrument dependent."""

    scanrate: float = 1.0
    """The applied scan rate in V/s.

    The applicable range depends on the value of `step_potential`
    since the data acquisition rate is limited by the connected
    instrument.
    """

    @override
    def _export_stage(self, psstage: PalmSens.Method, /):
        psstage.BeginPotential = self.begin_potential
        psstage.EndPotential = self.end_potential
        psstage.StepPotential = self.step_potential
        psstage.Scanrate = self.scanrate

    @override
    def _import_stage(self, psstage: PalmSens.Method, /):
        self.begin_potential = single_to_double(psstage.BeginPotential)
        self.end_potential = single_to_double(psstage.EndPotential)
        self.step_potential = single_to_double(psstage.StepPotential)
        self.scanrate = single_to_double(psstage.Scanrate)


class OpenCircuit(
    BaseStage,
    mixins.PotentialLimitsMixin,
    mixins.MeasurementTriggersMixin,
):
    """Open Circuit stage.

    Measure the open circuit potential during this stage: no current is
    applied, only the WE potential is recorded.

    Use this stage after a charge or discharge step to let the cell relax and
    measure its OCP. It ends when `run_time` has elapsed, or earlier if a limit
    set in `potential_limits` is reached.

    Examples
    --------
    >>> import pypalmsens as ps
    >>> method = ps.MixedMode(
    ...     stages=[
    ...         ps.stages.OpenCircuit(
    ...             run_time=10.0,
    ...         )
    ...     ],
    ... )

    From a dict (coerced to a `OpenCircuit` stage by Pydantic):

    >>> method = ps.MixedMode(
    ...     stages=[
    ...         {
    ...             'stage_type': 'OpenCircuit',
    ...             'run_time': 10.0,
    ...         },
    ...     ],
    ... )
    """

    stage_type: Literal['OpenCircuit'] = 'OpenCircuit'
    """Stage type identifier."""

    run_time: float = 1.0
    """Run time of the stage in s.

    The minimum and maximum duration of a stage:
    5 * `interval_time` to 1,000,000 seconds (~278 hours)."""

    @override
    def _export_stage(self, psstage: PalmSens.Method, /):
        psstage.RunTime = self.run_time

    @override
    def _import_stage(self, psstage: PalmSens.Method, /):
        self.run_time = single_to_double(psstage.RunTime)


class Impedance(
    BaseStage,
):
    """Single frequency impedance stage.

    The impedance is measured by applying a small AC potential superimposed on
    a DC potential, which corresponds to an EIS single frequency step
    (`scan_type = 'fixed'`, `freq_type = 'fixed'`).

    Unlike the other stages, `Impedance` has neither current nor potential
    limits, and no measurement triggers.

    For example, insert one of these stages between charge and discharge
    stages to follow the state of charge and state of health of a battery.

    Examples
    --------
    >>> import pypalmsens as ps
    >>> method = ps.MixedMode(
    ...     stages=[
    ...         ps.stages.Impedance(
    ...             run_time=10.0,
    ...             dc_potential=0.0,
    ...             ac_potential=0.01,
    ...             frequency=50000.0,
    ...             min_sampling_time=0.5,
    ...             max_equilibration_time=5.0,
    ...         )
    ...     ],
    ... )

    From a dict (coerced to a `Impedance` stage by Pydantic):

    >>> method = ps.MixedMode(
    ...     stages=[
    ...         {
    ...             'stage_type': 'Impedance',
    ...             'run_time': 10.0,
    ...             'dc_potential': 0.0,
    ...             'ac_potential': 0.01,
    ...             'frequency': 50000.0,
    ...             'min_sampling_time': 0.5,
    ...             'max_equilibration_time': 5.0,
    ...         },
    ...     ],
    ... )

    """

    stage_type: Literal['Impedance'] = 'Impedance'
    """Stage type identifier."""

    run_time: float = 10.0
    """Total run time of the scan in s."""

    dc_potential: float = 0.0
    """DC potential applied during the scan in V."""

    ac_potential: float = 0.01
    """AC potential in V RMS.

    The amplitude of the AC signal has a range of 0.0001 V to 0.25 V
    (RMS). In many applications, a value of 0.010 V (RMS) is used. The
    actual amplitude must be small enough to prevent a current response
    with considerable higher harmonics of the applied ac frequency.
    """

    frequency: float = 50000.0
    """Fixed frequency in Hz."""

    min_sampling_time: float = Field(0.5, gt=0)
    """Minimum sampling time in s.

    Each measurement point of the impedance spectrum is performed
    during the period specified by `min_sampling_time`.

    This means that the number of measured sine waves is equal to `min_sampling_time * frequency`.
    If this value is less than 1 sine wave, the sampling is extended to `1 / frequency`.

    So for a measurement at a `frequency`, at least one complete sine wave is measured.
    Reasonable values for the sampling are in the range of 0.1 to 1 s."""

    max_equilibration_time: float = 5.0
    """Max equilibration time in s.

    The EIS measurement requires a stationary state.
    This means that before the actual measurement starts, the sine wave is
    applied during `max_equilibration_time` only to reach the stationary state.

    The maximum number of equilibration sine waves is however 5.

    The minimum number of equilibration sines is set to 1, but for very
    low frequencies, this time is limited by `max_equilibration_time`.

    The maximum time to wait for stationary state is determined by the
    value of this parameter. A reasonable value might be 5 seconds.
    In this case this parameter is only relevant when the lowest frequency
    is less than 1/5 s so 0.2 Hz.
    """

    @override
    def _export_stage(self, psstage: PalmSens.Method, /):
        psstage.Potential = self.dc_potential
        psstage.Eac = self.ac_potential

        psstage.RunTime = self.run_time
        psstage.FixedFrequency = self.frequency

        psstage.SamplingTime = self.min_sampling_time
        psstage.MaxEqTime = self.max_equilibration_time

    @override
    def _import_stage(self, psstage: PalmSens.Method, /):
        self.dc_potential = single_to_double(psstage.Potential)
        self.ac_potential = single_to_double(psstage.Eac)

        self.run_time = single_to_double(psstage.RunTime)
        self.frequency = single_to_double(psstage.FixedFrequency)

        self.min_sampling_time = single_to_double(psstage.SamplingTime)
        self.max_equilibration_time = single_to_double(psstage.MaxEqTime)


StageType = Annotated[
    ConstantE | ConstantI | SweepE | OpenCircuit | Impedance,
    Field(discriminator='stage_type'),
]


class MixedMode(
    mixins.CurrentRangeMixin,
    mixins.PretreatmentMixin,
    mixins.PostMeasurementMixin,
    mixins.DataProcessingMixin,
    mixins.MultiplexerMixin,
    mixins.GeneralMixin,
    BaseTechnique,
):
    """Create mixed mode method parameters.

    Mixed mode is a flexible technique that allows for switching between potentiostatic,
    galvanostatic, and open circuit measurements during a single run. Its stages are like
    the levels of Multistep Amperometry or Potentiometry, but each stage can be
    galvanostatic or potentiostatic independent of the previous one, and can use the
    potential reached in the previous stage as its reference point. A multistep technique
    is fine for a fixed list of levels. Mixed mode takes over once the next stage depends
    on the measured values.

    The available stage types are:
    - [ConstantE][pypalmsens.stages.ConstantE]
    - [ConstantI][pypalmsens.stages.ConstantI]
    - [SweepE][pypalmsens.stages.SweepE]
    - [OpenCircuit][pypalmsens.stages.OpenCircuit]
    - [Impedance][pypalmsens.stages.Impedance]

    Each stage ends when its `run_time`
    elapses, or earlier when a maximum or minimum current or potential is reached,
    i.e. a limit set in that stage's `current_limits` or `potential_limits`.

    Mixed mode is useful for energy conversion and storage research, i.e.
    battery, solar cell, or supercapacitor research. A classic battery test charges with
    a constant current until a termination potential is reached, keeps that potential
    constant until the current drops below a limit, and then discharges with the inverted
    current, repeated over `cycles`. Inserting `Impedance` stages in between determines
    the state of charge and state of health.

    Mixed mode is supported on the Nexus, PalmSens series and the EmStat4 series, and
    with limitations on EmStat 1, 2 and 3(+). Switching stages takes overhead time on top
    of `interval_time`: around 0.4 ms on Nexus and 1 ms on EmStat4, but roughly 80 ms on
    the PalmSens and EmStat 1 to 3(+) series.

    Examples
    --------
    Loop through all stages 3 times:

    >>> import pypalmsens as ps
    >>> method = ps.MixedMode(
    ...     interval_time=0.1,
    ...     cycles=3,
    ...     stages=[
    ...         ps.stages.ConstantI(run_time=5, current=1.0),
    ...         ps.stages.ConstantE(run_time=5, potential=0.5),
    ...         ps.stages.OpenCircuit(run_time=30),
    ...     ],
    ... )
    """

    id: Literal['mm'] = 'mm'
    """Unique method identifier."""

    interval_time: float = 0.1
    """Time between two samples in s.

    The minimum interval time is instrument dependent: 1 ms for PalmSens 1 and
    2, EmStat 1, 2, 3(+) and EmStat Pico, 0.2 ms for PalmSens 3, and 0.4 ms for
    PalmSens 4, Nexus and EmStat4."""

    cycles: int = 1
    """Number of times to go through all stages."""

    stages: list[StageType] = Field(
        default_factory=list,
    )
    """List of stages to run through, in order.
    """

    @property
    def use_triggers(self):
        """True if any of the stages has measurement triggers set."""
        return any(
            any(stage.measurement_triggers)
            for stage in self.stages
            if stage.stage_type != 'Impedance'
        )

    @override
    def _export(self, psmethod: PalmSens.Method, /):
        """Update method with mixed mode settings."""
        psmethod.nCycles = self.cycles
        psmethod.IntervalTime = self.interval_time

        if self.use_triggers:
            psmethod.UseTriggerOnStart = True

        for stage in self.stages:
            _ = stage._export(psmethod)

    @override
    def _import(self, psmethod: PalmSens.Method, /):
        self.cycles = psmethod.nCycles
        self.interval_time = single_to_double(psmethod.IntervalTime)

        for psstage in psmethod.Stages:
            stage = BaseStage._from_psstage(psstage)

            self.stages.append(stage)  # type: ignore

        if not psmethod.UseTriggerOnStart:
            for stage in self.stages:
                # triggers are not supported by Impedance stage
                if stage.stage_type == 'Impedance':
                    continue
                stage.measurement_triggers.clear()
