"""Meshing tests on a 2-element cantilever; no solver needed."""

import numpy as np
import pytest

from fe_autopipe.cases.cantilever import CantileverParams, build_model
from fe_autopipe.mesh import read_mesh, signed_areas

SMALL = CantileverParams(L_mm=20, H_mm=10)


@pytest.mark.parametrize(
    "element, n_nodes, n_elements",
    [("CPS3", 6, 4), ("CPS4", 6, 2), ("CPS6", 15, 4), ("CPS8", 13, 2)],
)
def test_two_cell_mesh(tmp_path, element, n_nodes, n_elements):
    model = build_model(SMALL, element, 10.0, tmp_path)
    assert list(model.elements) == [element]
    assert (model.n_nodes, model.n_elements) == (n_nodes, n_elements)
    assert np.all(signed_areas(model.nodes, model.elements[element], element) > 0)
    np.testing.assert_allclose(model.nodes[model.node_sets["fixed"], 0], 0, atol=1e-9)
    np.testing.assert_allclose(model.nodes[model.node_sets["load"], 0], 20, atol=1e-9)


@pytest.mark.parametrize("element", ["CPS4", "CPS8"])
def test_tip_load_adds_up_to_P(tmp_path, element):
    model = build_model(SMALL, element, 5.0, tmp_path)
    np.testing.assert_allclose(model.nodal_forces().sum(axis=0), [0, -10], atol=1e-9)


def test_clockwise_elements_are_reordered(tmp_path):
    msh = tmp_path / "clockwise.msh"
    msh.write_text(
        "$MeshFormat\n2.2 0 8\n$EndMeshFormat\n"
        "$Nodes\n3\n1 0 0 0\n2 0 1 0\n3 1 0 0\n$EndNodes\n"
        "$Elements\n1\n1 2 2 1 1 1 2 3\n$EndElements\n"
    )
    mesh = read_mesh(msh)
    assert signed_areas(mesh.nodes, mesh.elements["CPS3"], "CPS3")[0] == pytest.approx(0.5)


def test_bad_inputs_are_rejected(tmp_path):
    with pytest.raises(ValueError, match="element"):
        build_model(SMALL, "C3D8", 1.0, tmp_path)
    with pytest.raises(ValueError, match="positive"):
        build_model(SMALL, "CPS4", 0.0, tmp_path)
