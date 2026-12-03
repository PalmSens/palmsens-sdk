"""Single source of truth for lablink technique metadata."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .models._builders import (
    _build_acvoltammetry,
    _build_chronoamperometry,
    _build_chronocoulometry,
    _build_chronopotentiometry,
    _build_cyclicvoltammetry,
    _build_differentialpulsevoltammetry,
    _build_eis,
    _build_fastamperometry,
    _build_gis,
    _build_linearsweeppotentiometry,
    _build_linearsweepvoltammetry,
    _build_methodscript,
    _build_mixed_mode,
    _build_multiplepulseamperometry,
    _build_multistepamperometry,
    _build_multistepotentiometry,
    _build_normalpulsevoltammetry,
    _build_opencircuitpotentiometry,
    _build_pulsedamperometricdetection,
    _build_squarewavevoltammetry,
    _build_strippingchronopotentiometry,
)
from .models._wire import TechniqueId

if TYPE_CHECKING:
    from .._types import MethodTypeCompatible
    from .models._builders import ParamDict


@dataclass(frozen=True)
class CoordSpec:
    dim: str
    """Dimension to promote to."""
    source: str | None = None
    """Variable holding it."""
    sort: bool = False
    """Ascending rewrite needed."""


@dataclass(frozen=True)
class TechniqueSpec:
    id: str
    """Core technique id, matching `BaseTechnique._registry`."""
    wire: TechniqueId
    """Wire technique enum member (write + read authority)."""
    coord: CoordSpec | None = None
    """Defines measurement coordinate dimensions."""
    builder: Callable[[MethodTypeCompatible], ParamDict] | None = None
    """Builds the wire parameter dict for writes; `None` when unsupported."""

    @property
    def acronym(self) -> str:
        """`measurement.type` value, e.g. 'lsv' -> 'LSV'."""
        return self.id.upper()


_SPECS: tuple[TechniqueSpec, ...] = (
    # potential sweeps: applied_potential is monotonic, promote directly
    TechniqueSpec(
        id='lsv',
        wire=TechniqueId.LinearSweepVoltammetry,
        coord=CoordSpec('potential', 'applied_potential'),
        builder=_build_linearsweepvoltammetry,
    ),
    TechniqueSpec(
        id='dpv',
        wire=TechniqueId.DifferentialPulseVoltammetry,
        coord=CoordSpec('potential', 'applied_potential'),
        builder=_build_differentialpulsevoltammetry,
    ),
    TechniqueSpec(
        id='swv',
        wire=TechniqueId.SquareWaveVoltammetry,
        coord=CoordSpec('potential', 'applied_potential'),
        builder=_build_squarewavevoltammetry,
    ),
    TechniqueSpec(
        id='npv',
        wire=TechniqueId.NormalPulseVoltammetry,
        coord=CoordSpec('potential', 'applied_potential'),
        builder=_build_normalpulsevoltammetry,
    ),
    TechniqueSpec(
        id='acv',
        wire=TechniqueId.ACVoltammetry,
        coord=CoordSpec('potential', 'applied_potential'),
        builder=_build_acvoltammetry,
    ),
    # cyclic sweeps: potential is non-monotonic, attach as coordinate only
    TechniqueSpec(
        id='cv',
        wire=TechniqueId.CyclicVoltammetry,
        coord=CoordSpec('point', 'applied_potential'),
        builder=_build_cyclicvoltammetry,
    ),
    TechniqueSpec(
        id='fcv',
        wire=TechniqueId.FastCyclicVoltammetry,
        coord=CoordSpec('point', 'applied_potential'),
    ),
    # current sweep
    TechniqueSpec(
        id='lsp',
        wire=TechniqueId.LinearSweepPotentiometry,
        coord=CoordSpec('current', 'applied_current'),
        builder=_build_linearsweeppotentiometry,
    ),
    # time-based
    TechniqueSpec(
        id='ad',
        wire=TechniqueId.Chronoamperometry,
        coord=CoordSpec('time_rel', 'time_rel'),
        builder=_build_chronoamperometry,
    ),
    TechniqueSpec(
        id='fam',
        wire=TechniqueId.FastAmperometry,
        coord=CoordSpec('time_rel', 'time_rel'),
        builder=_build_fastamperometry,
    ),
    TechniqueSpec(
        id='pot',
        wire=TechniqueId.Chronopotentiometry,
        coord=CoordSpec('time_rel', 'time_rel'),
        builder=_build_chronopotentiometry,
    ),
    TechniqueSpec(
        id='ocp',
        wire=TechniqueId.OpenCircuitPotentiometry,
        coord=CoordSpec('time_rel', 'time_rel'),
        builder=_build_opencircuitpotentiometry,
    ),
    TechniqueSpec(
        id='scp',
        wire=TechniqueId.StrippingChronopotentiometry,
        coord=CoordSpec('time_rel', 'time_rel'),
        builder=_build_strippingchronopotentiometry,
    ),
    TechniqueSpec(
        id='cc',
        wire=TechniqueId.Chronocoulometry,
        coord=CoordSpec('time_rel', 'time_rel'),
        builder=_build_chronocoulometry,
    ),
    TechniqueSpec(
        id='pad',
        wire=TechniqueId.PulsedAmperometricDetection,
        coord=CoordSpec('time_rel', 'time_rel'),
        builder=_build_pulsedamperometricdetection,
    ),
    TechniqueSpec(
        id='mpad',
        wire=TechniqueId.MultiplePulseAmperometry,
        coord=CoordSpec('time_rel', 'time_rel'),
        builder=_build_multiplepulseamperometry,
    ),
    TechniqueSpec(
        id='ma',
        wire=TechniqueId.MultiStepAmperometry,
        coord=CoordSpec('time_rel', 'time_rel'),
        builder=_build_multistepamperometry,
    ),
    TechniqueSpec(
        id='mp',
        wire=TechniqueId.MultiStepPotentiometry,
        coord=CoordSpec('time_rel', 'time_rel'),
        builder=_build_multistepotentiometry,
    ),
    TechniqueSpec(
        id='mm',
        wire=TechniqueId.MixedMode,
        coord=CoordSpec('time_rel', 'time_rel'),
        builder=_build_mixed_mode,
    ),
    # frequency-based (sort ascending on promote)
    TechniqueSpec(
        id='eis',
        wire=TechniqueId.ElectrochemicalImpedanceSpectroscopy,
        coord=CoordSpec('frequency', 'frequency', sort=True),
        builder=_build_eis,
    ),
    TechniqueSpec(
        id='gis',
        wire=TechniqueId.GalvanostaticImpedanceSpectroscopy,
        coord=CoordSpec('frequency', 'frequency', sort=True),
        builder=_build_gis,
    ),
    # scripts: coordinate only
    TechniqueSpec(
        id='ms',
        wire=TechniqueId.MethodScriptSandbox,
        coord=CoordSpec('point', 'point'),
        builder=_build_methodscript,
    ),
    # corrosion: no builders yet
    TechniqueSpec(
        id='cpot',
        wire=TechniqueId.CorrosionPotential,
    ),
    TechniqueSpec(
        id='cp',
        wire=TechniqueId.CyclicPolarization,
    ),
    TechniqueSpec(
        id='gs',
        wire=TechniqueId.GalvanostaticDetection,
    ),
    TechniqueSpec(
        id='lp',
        wire=TechniqueId.LinearPolarization,
    ),
    TechniqueSpec(
        id='ps',
        wire=TechniqueId.PotentiostaticDetection,
    ),
)

_TECHNIQUES: dict[str, TechniqueSpec] = {spec.id: spec for spec in _SPECS}
TECHNIQUE_BY_ID: dict[str, TechniqueSpec] = _TECHNIQUES

ID_TO_TECHNIQUE: dict[str, TechniqueId] = {spec.id: spec.wire for spec in _SPECS}
WIRE_TO_SPEC: dict[TechniqueId, TechniqueSpec] = {spec.wire: spec for spec in _SPECS}
COORD_SPEC_BY_ACRONYM: dict[str, CoordSpec] = {
    spec.acronym: spec.coord for spec in _SPECS if spec.coord is not None
}


def acronym_for_wire(wire: TechniqueId) -> str:
    """`measurement.type` acronym for a wire technique."""
    return WIRE_TO_SPEC[wire].acronym
