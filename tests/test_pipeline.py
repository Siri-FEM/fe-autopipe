"""run_case and the run command with a stand-in solver."""

import json

import numpy as np
import pytest

from fe_autopipe import cli, pipeline
from fe_autopipe.backends import SolverError, get_backend
from fe_autopipe.model import Results


class FakeBackend:
    name = "calculix"

    def __init__(self, reaction_y=10.0, error=None):
        self.reaction_y, self.error = reaction_y, error

    def available(self):
        return True

    def version(self):
        return "0.0"

    def solve(self, model, workdir):
        if self.error:
            raise self.error
        displacement = np.zeros((model.n_nodes, 2))
        displacement[:, 1] = -0.19
        reactions = {"fixed": np.array([0.0, self.reaction_y])}
        return Results(displacement, np.zeros((model.n_nodes, 3)), reactions)


def use(monkeypatch, backend):
    monkeypatch.setattr(pipeline, "get_backend", lambda name: backend)


def test_successful_run(monkeypatch, tmp_path):
    use(monkeypatch, FakeBackend())
    result = pipeline.run_case({"case": "cantilever", "h": 5.0}, tmp_path)
    assert result["status"] == "ok", result["message"]
    assert set(result) == set(pipeline.RESULT_KEYS)
    assert result["qoi_value"] == pytest.approx(0.19)
    assert result["rel_error"] == pytest.approx(0.19 / 0.191962 - 1, rel=1e-4)
    assert result["equilibrium_error"] == pytest.approx(0, abs=1e-12)
    stored = json.loads((tmp_path / "cantilever").glob("*/result.json").__next__().read_text())
    assert stored == result


def test_unbalanced_reactions_fail_the_run(monkeypatch, tmp_path):
    use(monkeypatch, FakeBackend(reaction_y=9.0))
    result = pipeline.run_case({"case": "cantilever"}, tmp_path)
    assert result["status"] == "failed"
    assert "balance" in result["message"]


def test_solver_error_is_returned_not_raised(monkeypatch, tmp_path):
    use(monkeypatch, FakeBackend(error=SolverError("boom")))
    result = pipeline.run_case({"case": "cantilever"}, tmp_path)
    assert (result["status"], result["message"]) == ("failed", "SolverError: boom")


@pytest.mark.parametrize(
    "params, message",
    [
        ({}, "case must be"),
        ({"case": "bridge"}, "case must be"),
        ({"case": "cantilever", "length": 5}, "unknown parameters: length"),
        ({"case": "cantilever", "element": "C3D8"}, "element must be"),
        ({"case": "cantilever", "h": "fine"}, "could not convert"),
        ({"case": "cantilever", "h": -1}, "positive"),
    ],
)
def test_bad_input_is_returned_not_raised(monkeypatch, tmp_path, params, message):
    use(monkeypatch, FakeBackend())
    result = pipeline.run_case(params, tmp_path)
    assert result["status"] == "failed"
    assert message in result["message"]


def test_unknown_backend(tmp_path):
    with pytest.raises(ValueError, match="backend must be"):
        get_backend("abacus")
    result = pipeline.run_case({"case": "cantilever", "backend": "abacus"}, tmp_path)
    assert "backend must be" in result["message"]


@pytest.mark.parametrize(
    "reaction_y, code, text", [(10.0, 0, "relative error"), (0.0, 1, "FAILED")]
)
def test_run_command(monkeypatch, tmp_path, capsys, reaction_y, code, text):
    use(monkeypatch, FakeBackend(reaction_y))
    assert cli.main(["run", "cantilever", "--h", "5", "--results-dir", str(tmp_path)]) == code
    assert text in capsys.readouterr().out
