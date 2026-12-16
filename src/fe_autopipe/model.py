"""Model and Results: the solver-independent problem description.

Units are mm, N and MPa. Analyses are 2D plane stress. Node numbers are 0-based;
backends renumber as their solver needs. Degrees of freedom are 1 (x) and 2 (y).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]

NODES_PER_ELEMENT = {"CPS3": 3, "CPS4": 4, "CPS6": 6, "CPS8": 8}

# 3-point Gauss rule on [-1, 1]
_GAUSS_POINTS = np.array([-np.sqrt(0.6), 0.0, np.sqrt(0.6)])
_GAUSS_WEIGHTS = np.array([5.0, 8.0, 5.0]) / 9.0


@dataclass(frozen=True)
class Material:
    """Isotropic linear-elastic material."""

    E_MPa: float
    nu: float

    def __post_init__(self) -> None:
        if self.E_MPa <= 0 or not -1.0 < self.nu < 0.5:
            raise ValueError(f"unphysical material: E={self.E_MPa}, nu={self.nu}")


@dataclass(frozen=True)
class Constraint:
    """Prescribed displacement on all nodes of a node set."""

    node_set: str
    dofs: tuple[int, ...]
    value_mm: float = 0.0


@dataclass(frozen=True)
class EdgeTraction:
    """Uniform traction (force per area) on the edges of an edge set."""

    edge_set: str
    tx_MPa: float = 0.0
    ty_MPa: float = 0.0


def _edge_shape(s: float, n_nodes: int) -> tuple[FloatArray, FloatArray]:
    """Shape functions and their derivatives on an edge; node order is end, end, middle."""
    if n_nodes == 2:
        return np.array([(1 - s) / 2, (1 + s) / 2]), np.array([-0.5, 0.5])
    return (
        np.array([s * (s - 1) / 2, s * (s + 1) / 2, 1 - s * s]),
        np.array([s - 0.5, s + 0.5, -2 * s]),
    )


@dataclass(frozen=True)
class Model:
    """A meshed 2D plane-stress problem."""

    nodes: FloatArray  # (n_nodes, 2)
    elements: Mapping[str, IntArray]  # element type -> (n_elements, nodes per element)
    material: Material
    thickness_mm: float
    node_sets: Mapping[str, IntArray] = field(default_factory=dict)
    edge_sets: Mapping[str, IntArray] = field(default_factory=dict)  # (n_edges, 2 or 3)
    constraints: tuple[Constraint, ...] = ()
    loads: tuple[EdgeTraction, ...] = ()

    def __post_init__(self) -> None:
        if self.thickness_mm <= 0:
            raise ValueError(f"thickness must be positive, got {self.thickness_mm}")
        for kind, connectivity in self.elements.items():
            if NODES_PER_ELEMENT.get(kind) != connectivity.shape[1]:
                raise ValueError(f"unsupported element block {kind} {connectivity.shape}")
        for constraint in self.constraints:
            if constraint.node_set not in self.node_sets:
                raise ValueError(f"unknown node set {constraint.node_set!r}")
            if not set(constraint.dofs) <= {1, 2}:
                raise ValueError(f"dofs must be 1 or 2, got {constraint.dofs}")
        for load in self.loads:
            if load.edge_set not in self.edge_sets:
                raise ValueError(f"unknown edge set {load.edge_set!r}")

    @property
    def n_nodes(self) -> int:
        return len(self.nodes)

    @property
    def n_elements(self) -> int:
        return sum(len(c) for c in self.elements.values())

    def check_supported(self) -> None:
        """Raise unless the constraints stop both translations and the in-plane rotation.

        Solvers do not reliably report an unsupported model: CalculiX exits
        successfully with enormous displacements.
        """
        centre = self.nodes.mean(axis=0)
        size = np.ptp(self.nodes, axis=0).max() or 1.0
        rows = []
        for constraint in self.constraints:
            for x, y in (self.nodes[self.node_sets[constraint.node_set]] - centre) / size:
                rows += [(1.0, 0.0, -y) if dof == 1 else (0.0, 1.0, x) for dof in constraint.dofs]
        if not rows or np.linalg.matrix_rank(np.array(rows)) < 3:
            raise ValueError("constraints do not prevent rigid-body motion")

    def nodal_forces(self) -> FloatArray:
        """Work-equivalent nodal forces of all edge loads, shape (n_nodes, 2), in N."""
        forces = np.zeros((self.n_nodes, 2))
        for load in self.loads:
            traction = np.array([load.tx_MPa, load.ty_MPa])
            for edge in self.edge_sets[load.edge_set]:
                xy = self.nodes[edge]
                for s, weight in zip(_GAUSS_POINTS, _GAUSS_WEIGHTS, strict=True):
                    shape, derivative = _edge_shape(s, len(edge))
                    length_per_s = np.linalg.norm(derivative @ xy)
                    forces[edge] += (
                        weight * length_per_s * self.thickness_mm * np.outer(shape, traction)
                    )
        return forces


@dataclass(frozen=True)
class Results:
    """What every backend returns."""

    displacement: FloatArray  # (n_nodes, 2), mm
    stress: FloatArray  # (n_nodes, 3): sxx, syy, sxy at nodes, MPa
    reactions: Mapping[str, FloatArray]  # constrained node set -> (Rx, Ry), N
    raw_files: tuple[Path, ...] = ()
