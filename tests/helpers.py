"""Small hand-built models shared by tests."""

import numpy as np

from fe_autopipe.model import Constraint, EdgeTraction, Material, Model


def two_element_tension(sigma_MPa: float = 100.0) -> Model:
    """Two CPS4 squares, 20 x 10 mm, t = 2 mm, pulled along x, on symmetry supports."""
    nodes = np.array([[0, 0], [10, 0], [20, 0], [0, 10], [10, 10], [20, 10]], dtype=float)
    return Model(
        nodes=nodes,
        elements={"CPS4": np.array([[0, 1, 4, 3], [1, 2, 5, 4]])},
        material=Material(210_000.0, 0.3),
        thickness_mm=2.0,
        node_sets={"left": np.array([0, 3]), "bottom": np.array([0, 1, 2])},
        edge_sets={"right": np.array([[2, 5]])},
        constraints=(Constraint("left", (1,)), Constraint("bottom", (2,))),
        loads=(EdgeTraction("right", tx_MPa=sigma_MPa),),
    )
