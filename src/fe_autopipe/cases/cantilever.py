"""Cantilever plate, clamped at x = 0 and loaded in shear at x = L.

Verified against Timoshenko tip deflection (see ``fe_autopipe.references``).
"""

from dataclasses import dataclass
from pathlib import Path

import gmsh

from fe_autopipe import geometry, references
from fe_autopipe.mesh import read_mesh
from fe_autopipe.model import Constraint, EdgeTraction, Material, Model, Results

QOI_NAME = "tip_deflection_mm"


@dataclass(frozen=True)
class Params:
    L_mm: float = 100.0
    H_mm: float = 10.0
    t_mm: float = 1.0
    P_N: float = 10.0  # total tip load, acting downwards
    E_MPa: float = 210_000.0
    nu: float = 0.3


def write_mesh(p: Params, element: str, h_mm: float, path: Path) -> None:
    """Structured mesh of the L x H rectangle with element size about h_mm."""
    geometry.check_element(element)
    if min(p.L_mm, p.H_mm, h_mm) <= 0:
        raise ValueError("L_mm, H_mm and h must be positive")
    nx = max(1, round(p.L_mm / h_mm))
    ny = max(1, round(p.H_mm / h_mm))

    with geometry.gmsh_model("cantilever"):
        geo = gmsh.model.geo
        corners = [(0, 0), (p.L_mm, 0), (p.L_mm, p.H_mm), (0, p.H_mm)]
        points = [geo.addPoint(x, y, 0) for x, y in corners]
        bottom, right, top, left = (geo.addLine(points[i], points[(i + 1) % 4]) for i in range(4))
        surface = geo.addPlaneSurface([geo.addCurveLoop([bottom, right, top, left])])
        for curve, divisions in ((bottom, nx), (top, nx), (right, ny), (left, ny)):
            geo.mesh.setTransfiniteCurve(curve, divisions + 1)
        geo.mesh.setTransfiniteSurface(surface)
        if element in geometry.QUADS:
            geo.mesh.setRecombine(2, surface)
        geo.synchronize()
        gmsh.model.addPhysicalGroup(1, [left], name="fixed")
        gmsh.model.addPhysicalGroup(1, [right], name="load")
        gmsh.model.addPhysicalGroup(2, [surface], name="body")
        geometry.mesh_and_write(element, path)


def build_model(p: Params, element: str, h_mm: float, workdir: Path) -> Model:
    """Mesh the cantilever in workdir and describe the load case."""
    msh = workdir / "cantilever.msh"
    write_mesh(p, element, h_mm, msh)
    mesh = read_mesh(msh)
    return Model(
        nodes=mesh.nodes,
        elements=mesh.elements,
        node_sets=mesh.node_sets,
        edge_sets=mesh.edge_sets,
        material=Material(p.E_MPa, p.nu),
        thickness_mm=p.t_mm,
        constraints=(Constraint("fixed", (1, 2)),),
        loads=(EdgeTraction("load", ty_MPa=-p.P_N / (p.H_mm * p.t_mm)),),
    )


def quantity_of_interest(p: Params, model: Model, results: Results) -> tuple[float, float]:
    """Return (FE value, reference) of the tip deflection, positive in the load direction.

    The FE value is the load-weighted mean over the tip edge, sum(f . u) / P, which is
    the displacement that does work against P, as in beam theory.
    """
    deflection = float((model.nodal_forces() * results.displacement).sum()) / p.P_N
    reference = references.timoshenko_tip_deflection(p.P_N, p.L_mm, p.H_mm, p.t_mm, p.E_MPa, p.nu)
    return deflection, reference
