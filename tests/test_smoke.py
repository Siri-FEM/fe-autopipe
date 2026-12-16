"""Toolchain smoke tests: the environment is wired up correctly."""


def test_package_imports():
    import fe_autopipe

    assert fe_autopipe.__version__


def test_scientific_stack_imports():
    import meshio  # noqa: F401
    import numpy  # noqa: F401
    import scipy  # noqa: F401
    import skfem  # noqa: F401


def test_gmsh_initialises():
    import gmsh

    gmsh.initialize()
    try:
        gmsh.model.add("smoke")
        assert gmsh.model.getCurrent() == "smoke"
    finally:
        gmsh.finalize()
