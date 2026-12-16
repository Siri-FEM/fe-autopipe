"""Gmsh helpers: session handling, element settings and mesh export."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import gmsh

from fe_autopipe.model import NODES_PER_ELEMENT

QUADRATIC = ("CPS6", "CPS8")
QUADS = ("CPS4", "CPS8")


def check_element(element: str) -> None:
    if element not in NODES_PER_ELEMENT:
        raise ValueError(f"element must be one of {sorted(NODES_PER_ELEMENT)}, got {element!r}")


@contextmanager
def gmsh_model(name: str) -> Iterator[None]:
    """A quiet Gmsh session that is always finalised."""
    gmsh.initialize(interruptible=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add(name)
        yield
    finally:
        gmsh.finalize()


def mesh_and_write(element: str, msh_path: Path) -> None:
    """Mesh the current geometry with the order the element needs and write it to msh_path.

    Recombination into quads must already be set on the surfaces. Only entities in
    physical groups are written, so every surface needs one too.
    """
    # Without this, second-order quads come out as 9-node elements instead of 8-node ones.
    gmsh.option.setNumber("Mesh.SecondOrderIncomplete", 1)
    gmsh.option.setNumber("Mesh.ElementOrder", 2 if element in QUADRATIC else 1)
    gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
    gmsh.model.mesh.generate(2)
    gmsh.write(str(msh_path))
