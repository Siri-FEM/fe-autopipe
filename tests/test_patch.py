"""Patch test: uniform tension on distorted meshes must give a uniform stress state.

Integration-point stresses from CalculiX are exact here, but the nodal values it
extrapolates into the .frd file are off by up to 5e-5 relative, hence the 1e-4
stress tolerance. Displacements are limited by the 7 printed digits.
"""

from dataclasses import replace

import gmsh
import numpy as np
import pytest

from fe_autopipe import geometry
from fe_autopipe.backends.base import SolverError
from fe_autopipe.backends.calculix import CalculixBackend
from fe_autopipe.mesh import read_mesh
from fe_autopipe.model import Constraint, EdgeTraction, Material, Model
from helpers import two_element_tension

E, NU, SIGMA = 210_000.0, 0.3, 100.0
L, H, T = 20.0, 10.0, 2.0

pytestmark = pytest.mark.solver


def irregular_rectangle(element, path):
    with geometry.gmsh_model("patch"):
        geo = gmsh.model.geo
        # Unequal point spacings force an unstructured, distorted mesh.
        corners = [(0, 0, 3.0), (L, 0, 6.0), (L, H, 2.5), (0, H, 5.0)]
        points = [geo.addPoint(x, y, 0, size) for x, y, size in corners]
        bottom, right, top, left = (geo.addLine(points[i], points[(i + 1) % 4]) for i in range(4))
        surface = geo.addPlaneSurface([geo.addCurveLoop([bottom, right, top, left])])
        geo.synchronize()
        if element in geometry.QUADS:
            gmsh.model.mesh.setRecombine(2, surface)
        for name, curve in (("bottom", bottom), ("right", right), ("left", left)):
            gmsh.model.addPhysicalGroup(1, [curve], name=name)
        gmsh.model.addPhysicalGroup(2, [surface], name="body")
        geometry.mesh_and_write(element, path)


@pytest.mark.parametrize("element", ["CPS3", "CPS4", "CPS6", "CPS8"])
def test_uniform_tension(tmp_path, element):
    irregular_rectangle(element, tmp_path / "patch.msh")
    mesh = read_mesh(tmp_path / "patch.msh")
    model = Model(
        mesh.nodes,
        mesh.elements,
        Material(E, NU),
        T,
        mesh.node_sets,
        mesh.edge_sets,
        constraints=(Constraint("left", (1,)), Constraint("bottom", (2,))),
        loads=(EdgeTraction("right", tx_MPa=SIGMA),),
    )
    results = CalculixBackend().solve(model, tmp_path)

    exact = model.nodes * [SIGMA / E, -NU * SIGMA / E]
    np.testing.assert_allclose(results.displacement, exact, atol=1e-5 * SIGMA * L / E)
    np.testing.assert_allclose(results.stress, [[SIGMA, 0, 0]] * model.n_nodes, atol=1e-4 * SIGMA)
    np.testing.assert_allclose(results.reactions["left"], [-SIGMA * H * T, 0], atol=1e-3)
    np.testing.assert_allclose(results.reactions["bottom"], [0, 0], atol=1e-3)


def test_reaction_excludes_load_applied_at_a_supported_node(tmp_path):
    # Holding the loaded edge in y, where no load acts in y, and loading a held
    # direction: the reported reaction must be the support force alone.
    base = two_element_tension()
    model = replace(
        base,
        edge_sets={**base.edge_sets, "pushed": np.array([[0, 3]])},
        loads=(*base.loads, EdgeTraction("pushed", tx_MPa=25.0)),
    )
    results = CalculixBackend().solve(model, tmp_path)
    total_x = model.nodal_forces()[:, 0].sum()
    assert results.reactions["left"][0] == pytest.approx(-total_x)


def test_inside_out_element_raises_the_solver_message(tmp_path):
    base = two_element_tension()
    clockwise = {"CPS4": base.elements["CPS4"][:, ::-1]}
    with pytest.raises(SolverError, match="ccx failed"):
        CalculixBackend().solve(replace(base, elements=clockwise), tmp_path)
