"""Read a Gmsh mesh: nodes, 2D elements, and node and edge sets from physical groups."""

from dataclasses import dataclass
from pathlib import Path

import meshio
import numpy as np

from fe_autopipe.model import FloatArray, IntArray

SURFACE_TYPES = {"triangle": "CPS3", "triangle6": "CPS6", "quad": "CPS4", "quad8": "CPS8"}
EDGE_TYPES = ("line", "line3")

# Node permutation that reverses the orientation of each element type.
_REVERSED = {
    "CPS3": [0, 2, 1],
    "CPS4": [0, 3, 2, 1],
    "CPS6": [0, 2, 1, 5, 4, 3],
    "CPS8": [0, 3, 2, 1, 7, 6, 5, 4],
}


@dataclass(frozen=True)
class Mesh:
    nodes: FloatArray
    elements: dict[str, IntArray]
    node_sets: dict[str, IntArray]
    edge_sets: dict[str, IntArray]


def signed_areas(nodes: FloatArray, connectivity: IntArray, kind: str) -> FloatArray:
    """Signed area of each element from its corner nodes (positive = counter-clockwise)."""
    n_corners = 3 if kind in ("CPS3", "CPS6") else 4
    xy = nodes[connectivity[:, :n_corners]]
    x, y = xy[..., 0], xy[..., 1]
    return 0.5 * np.sum(x * np.roll(y, -1, axis=1) - y * np.roll(x, -1, axis=1), axis=1)


def read_mesh(path: Path) -> Mesh:
    """Read a .msh file whose edges of interest carry named physical groups.

    Nodes that no 2D element uses are dropped, and clockwise elements are
    reordered because CalculiX requires positive Jacobians.
    """
    raw = meshio.read(path)
    names = {int(tag): name for name, (tag, dim) in raw.field_data.items() if dim == 1}

    blocks: dict[str, list[IntArray]] = {}
    edges: dict[str, list[IntArray]] = {}
    for block, tags in zip(raw.cells, raw.cell_data["gmsh:physical"], strict=True):
        if block.type in SURFACE_TYPES:
            blocks.setdefault(SURFACE_TYPES[block.type], []).append(block.data)
        elif block.type in EDGE_TYPES:
            for tag in np.unique(tags):
                if int(tag) in names:
                    edges.setdefault(names[int(tag)], []).append(block.data[tags == tag])
        elif block.type != "vertex":
            raise ValueError(f"unsupported cell type {block.type!r} in {path.name}")
    if not blocks:
        raise ValueError(f"no 2D elements in {path.name}")

    elements = {kind: np.vstack(parts).astype(np.int64) for kind, parts in blocks.items()}
    used = np.unique(np.concatenate([c.ravel() for c in elements.values()]))
    new_index = np.full(len(raw.points), -1, dtype=np.int64)
    new_index[used] = np.arange(len(used))
    nodes = np.asarray(raw.points[used, :2], dtype=np.float64)

    for kind, connectivity in elements.items():
        connectivity = new_index[connectivity]
        clockwise = signed_areas(nodes, connectivity, kind) < 0
        connectivity[clockwise] = connectivity[clockwise][:, _REVERSED[kind]]
        elements[kind] = connectivity

    edge_sets = {name: new_index[np.vstack(parts)] for name, parts in edges.items()}
    node_sets = {name: np.unique(conn) for name, conn in edge_sets.items()}
    return Mesh(nodes, elements, node_sets, edge_sets)
