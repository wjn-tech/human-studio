"""Development contracts only. No rig, solver, garment or implicit dispatch."""
from dataclasses import dataclass
from typing import Mapping, Protocol, Literal
import numpy as np

Stage=Literal['static','skeletal','pose_corrective','muscle','simulation','skin','clothing']
@dataclass(frozen=True)
class IndexedSurface:
    part: str
    topology_id: str
    positions_m: np.ndarray  # canonical or character-local as declared by frame.space
@dataclass(frozen=True)
class Frame:
    revision: str
    morph_layout_revision: str
    space: str
    surfaces: Mapping[str,IndexedSurface]
@dataclass(frozen=True)
class Controls:
    sliders: Mapping[str,float]
@dataclass(frozen=True)
class BonePose:
    transforms_local: np.ndarray  # Nx4x4; schema/name order declared by skeleton revision
    skeleton_revision: str
@dataclass(frozen=True)
class StageDelta:
    input_revision: str
    part: str
    topology_id: str
    delta_m: np.ndarray  # same index order as frame, not rest positions
@dataclass(frozen=True)
class ProxyBinding:
    proxy_revision: str
    mesh_topology_id: str
    tet_indices: np.ndarray            # Mx4 proxy particle indices
    canonical_tet_id: np.ndarray       # N render vertices; -1 requires explicit fallback
    canonical_barycentric: np.ndarray  # Nx4
    fallback_policy: str               # e.g. documented boundary projection; never guess inside solver
@dataclass(frozen=True)
class ProxyRest:
    revision: str
    rest_positions_m: np.ndarray
    tetrahedra: np.ndarray
    inverse_masses_per_kg: np.ndarray
    # Fields of heterogeneous units enter only after validation/calibration outside this P2.2 package.
@dataclass(frozen=True)
class ProxyFrame:
    revision: str
    positions_m: np.ndarray
    velocities_m_s: np.ndarray
@dataclass(frozen=True)
class ContactFrame:
    revision: str
    frame_revision: str
    positions_m: np.ndarray
    normals: np.ndarray
    source_ids: np.ndarray
@dataclass(frozen=True)
class MuscleTargets:
    revision: str
    rest_length_scale: Mapping[str,float]
    volume_target_scale: Mapping[str,float]

class StaticMorphSystem(Protocol):
    def evaluate(self, controls: Controls) -> Frame: ...
class SkeletalDeformationSystem(Protocol):
    def deform(self, neutral_morph: Frame, pose: BonePose) -> Frame: ...
class PoseCorrectiveSystem(Protocol):
    def correct(self, deformed: Frame, pose: BonePose) -> tuple[StageDelta,...]: ...
class MuscleDeformationSystem(Protocol):
    def targets(self, frame: Frame, pose: BonePose, activation01: Mapping[str,float]) -> MuscleTargets: ...
class SoftTissueSimulationSystem(Protocol):
    def step(self, rest: ProxyRest, previous: ProxyFrame, driver: ProxyFrame,
             targets: MuscleTargets, contacts: ContactFrame, dt_s: float) -> ProxyFrame: ...
class SkinDeformationSystem(Protocol):
    def map(self, driver: Frame, proxy_rest: ProxyRest, previous: ProxyFrame,
            solved: ProxyFrame, binding: Mapping[str,ProxyBinding]) -> tuple[StageDelta,...]: ...
class ClothingInteractionSystem(Protocol):
    def contact_inputs(self, previous_body_surface: Frame, garment_frame: Frame) -> ContactFrame: ...
    def cloth_against_body(self, body_surface: Frame, garment_previous: Frame, dt_s: float) -> Frame: ...
# FEM/backends and neural surrogates can implement the proxy step contract, not mutate the canonical mesh.
