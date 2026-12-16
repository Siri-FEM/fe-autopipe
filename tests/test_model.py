import numpy as np
import pytest

from fe_autopipe.model import Constraint, EdgeTraction, Material, Model

STEEL = Material(210_000.0, 0.3)


def edge_model(nodes, edge, **kwargs):
    """A model that only needs its edge load evaluated."""
    return Model(
        nodes=np.array(nodes, dtype=float),
        elements={},
        material=STEEL,
        thickness_mm=2.0,
        edge_sets={"load": np.array([edge])},
        **kwargs,
    )


def test_linear_edge_splits_the_load_in_half():
    model = edge_model([[0, 0], [0, 10]], [0, 1], loads=(EdgeTraction("load", tx_MPa=100),))
    np.testing.assert_allclose(model.nodal_forces(), [[1000, 0], [1000, 0]])


def test_quadratic_edge_splits_the_load_one_sixth_four_sixths():
    nodes = [[0, 0], [0, 6], [0, 3]]  # end, end, middle
    model = edge_model(nodes, [0, 1, 2], loads=(EdgeTraction("load", ty_MPa=-1),))
    np.testing.assert_allclose(model.nodal_forces()[:, 1], [-2, -2, -8])


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"loads": (EdgeTraction("nope"),)}, "edge set"),
        ({"constraints": (Constraint("nope", (1,)),)}, "node set"),
    ],
)
def test_unknown_set_names_are_rejected(kwargs, message):
    with pytest.raises(ValueError, match=message):
        edge_model([[0, 0], [1, 0]], [0, 1], **kwargs)


def test_wrong_connectivity_width_is_rejected():
    with pytest.raises(ValueError, match="CPS4"):
        Model(np.zeros((3, 2)), {"CPS4": np.array([[0, 1, 2]])}, STEEL, 1.0)


def test_bad_dofs_thickness_and_material_are_rejected():
    nodes = np.zeros((2, 2))
    with pytest.raises(ValueError, match="dofs"):
        Model(nodes, {}, STEEL, 1.0, {"a": np.array([0])}, constraints=(Constraint("a", (3,)),))
    with pytest.raises(ValueError, match="thickness"):
        Model(nodes, {}, STEEL, 0.0)
    with pytest.raises(ValueError, match="unphysical"):
        Material(210_000.0, 0.5)


def test_support_check_needs_all_three_rigid_body_modes():
    nodes = np.array([[0.0, 0.0], [10.0, 0.0], [0.0, 10.0]])
    sets = {"a": np.array([0]), "b": np.array([1]), "left": np.array([0, 2])}

    def model(*constraints):
        return Model(nodes, {}, STEEL, 1.0, sets, constraints=constraints)

    model(Constraint("left", (1,)), Constraint("a", (2,))).check_supported()
    for constraints in ((), (Constraint("a", (1, 2)),), (Constraint("b", (1,)),)):
        with pytest.raises(ValueError, match="rigid-body"):
            model(*constraints).check_supported()
