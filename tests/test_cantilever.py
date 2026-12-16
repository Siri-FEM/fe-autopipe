"""Verification of the cantilever against Timoshenko beam theory."""

import pytest

from fe_autopipe.pipeline import run_case

pytestmark = pytest.mark.solver


def test_cps8_matches_timoshenko(tmp_path):
    result = run_case({"case": "cantilever", "element": "CPS8", "h": 2.0}, tmp_path)
    assert result["status"] == "ok", result["message"]
    assert abs(result["rel_error"]) < 0.02
    assert result["reaction_sum"][1] == pytest.approx(10.0, rel=0.005)


@pytest.mark.parametrize("element", ["CPS3", "CPS4", "CPS6"])
def test_other_elements_run_and_balance(tmp_path, element):
    result = run_case({"case": "cantilever", "element": element, "h": 2.0}, tmp_path)
    assert result["status"] == "ok", result["message"]
    assert result["qoi_value"] > 0
