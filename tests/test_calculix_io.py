"""Deck writer, result parsers and runner error handling; no solver needed."""

import subprocess
from pathlib import Path

import numpy as np
import pytest

from fe_autopipe.backends import calculix
from fe_autopipe.backends.base import SolverError
from helpers import two_element_tension

FIXTURES = Path(__file__).parent / "fixtures"


def test_deck_matches_golden_file(tmp_path):
    deck = tmp_path / "job.inp"
    calculix.write_deck(two_element_tension(), deck)
    assert deck.read_text() == (FIXTURES / "two_element.inp").read_text()


def test_dat_tables():
    tables = calculix.read_dat(FIXTURES / "two_element.dat")
    assert set(tables) == {("displacements", "NALL"), ("forces", "LEFT"), ("forces", "BOTTOM")}
    # u_x = sigma L / E at the loaded end
    assert tables[("displacements", "NALL")][3][0] == pytest.approx(100 * 20 / 210_000, rel=1e-6)
    assert sum(row[0] for row in tables[("forces", "LEFT")].values()) == pytest.approx(-2000)


def test_dat_handles_fortran_exponents_without_e(tmp_path):
    dat = tmp_path / "job.dat"
    dat.write_text(
        " displacements (vx,vy,vz) for set NALL and time  0.1E+01\n\n"
        "         1  1.000000-100  2.000000E+00  0.000000E+00\n"
    )
    assert calculix.read_dat(dat)[("displacements", "NALL")][1] == (1e-100, 2.0, 0.0)


def test_frd_stress():
    stress = calculix.read_frd_stress(FIXTURES / "two_element.frd")
    assert sorted(stress) == [1, 2, 3, 4, 5, 6]
    np.testing.assert_allclose(list(stress.values()), [[100, 0, 0]] * 6, atol=1e-2)


def test_missing_nodes_are_an_error():
    with pytest.raises(SolverError, match="node 2"):
        calculix._nodal_array({1: (0.0, 0.0, 0.0)}, 2, 2)


@pytest.mark.parametrize(
    "outcome, message",
    [
        (subprocess.CompletedProcess([], 201, " *ERROR reading *ELASTIC", ""), "ELASTIC"),
        (subprocess.CompletedProcess([], 1, "crash", ""), "exit code 1"),
        (subprocess.TimeoutExpired("ccx", 5), "within 5 s"),
        (FileNotFoundError("no ccx"), "could not run"),
    ],
)
def test_solver_failures_raise(monkeypatch, tmp_path, outcome, message):
    def fake_run(*args, **kwargs):
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(calculix.subprocess, "run", fake_run)
    with pytest.raises(SolverError, match=message):
        calculix.run_ccx("ccx", tmp_path, timeout_s=5)


def test_solving_without_ccx_raises(monkeypatch, tmp_path):
    monkeypatch.setattr(calculix, "find_ccx", lambda: None)
    backend = calculix.CalculixBackend()
    assert not backend.available()
    with pytest.raises(SolverError, match="not found"):
        backend.solve(two_element_tension(), tmp_path)
