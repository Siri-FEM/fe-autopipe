"""Shared pytest setup.

Tests marked ``@pytest.mark.solver`` need the CalculiX executable. They are
skipped (not failed) when it cannot be found, so the unit tests stay green on
machines without ccx.
"""

import pytest

from fe_autopipe.backends.calculix import find_ccx

CCX = find_ccx()


def pytest_collection_modifyitems(config, items):
    if CCX is not None:
        return
    skip = pytest.mark.skip(reason="CalculiX not found (set FE_AUTOPIPE_CCX or put ccx on PATH)")
    for item in items:
        if "solver" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def ccx_path() -> str:
    assert CCX is not None
    return CCX
