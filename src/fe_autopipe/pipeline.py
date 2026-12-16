"""Run one case: parameters in, a JSON-serialisable result dict out."""

import json
import time
import uuid
from collections.abc import Mapping
from dataclasses import fields
from pathlib import Path
from typing import Any

import numpy as np

from fe_autopipe.backends import get_backend
from fe_autopipe.cases import cantilever

CASES = {"cantilever": cantilever}
DEFAULTS = {"element": "CPS8", "h": 2.0, "backend": "calculix"}
EQUILIBRIUM_TOLERANCE = 0.005

RESULT_KEYS = (
    "case",
    "backend",
    "solver_version",
    "element",
    "h",
    "n_nodes",
    "n_elements",
    "qoi_name",
    "qoi_value",
    "reference",
    "rel_error",
    "reaction_sum",
    "applied_load",
    "equilibrium_error",
    "runtime_s",
    "status",
    "message",
    "run_dir",
)


def run_case(params: Mapping[str, Any], results_dir: Path = Path("results")) -> dict[str, Any]:
    """Mesh, solve and check one case.

    ``params`` holds ``case``, optionally ``element``, ``h`` (mm) and ``backend``,
    and any field of the case's ``Params``. This function does not raise: a failure
    is returned as ``status="failed"`` with a message, so that one bad case does not
    stop a sweep. A run whose reactions do not balance the load also fails.
    """
    start = time.perf_counter()
    result: dict[str, Any] = dict.fromkeys(RESULT_KEYS)
    try:
        _solve(dict(params), results_dir, result)
    except Exception as exc:  # by contract, every failure becomes a result
        result.update(status="failed", message=f"{type(exc).__name__}: {exc}")
    result["runtime_s"] = round(time.perf_counter() - start, 3)

    if result["run_dir"] is not None:
        try:
            path = Path(result["run_dir"]) / "result.json"
            path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        except (OSError, TypeError, ValueError) as exc:
            result.update(status="failed", message=f"could not write result.json: {exc}")
    return result


def _solve(params: dict[str, Any], results_dir: Path, result: dict[str, Any]) -> None:
    case_name = params.pop("case", None)
    result["case"] = case_name
    options = {key: params.pop(key, default) for key, default in DEFAULTS.items()}
    result.update(options)

    if case_name not in CASES:
        raise ValueError(f"case must be one of {sorted(CASES)}, got {case_name!r}")
    case = CASES[case_name]
    unknown = set(params) - {f.name for f in fields(case.Params)}
    if unknown:
        raise ValueError(f"unknown parameters: {', '.join(sorted(unknown))}")
    case_params = case.Params(**params)
    element, h = str(options["element"]), float(options["h"])

    backend = get_backend(str(options["backend"]))
    result["solver_version"] = backend.version()
    run_dir = results_dir / case_name / uuid.uuid4().hex[:10]
    run_dir.mkdir(parents=True)
    result["run_dir"] = str(run_dir)

    model = case.build_model(case_params, element, h, run_dir)
    result.update(n_nodes=model.n_nodes, n_elements=model.n_elements, qoi_name=case.QOI_NAME)
    solution = backend.solve(model, run_dir)

    applied = model.nodal_forces().sum(axis=0)
    reaction = np.sum(list(solution.reactions.values()), axis=0)
    error = float(np.linalg.norm(reaction + applied) / np.linalg.norm(applied))
    value, reference = case.quantity_of_interest(case_params, model, solution)
    result.update(
        qoi_value=value,
        reference=reference,
        rel_error=(value - reference) / reference,
        reaction_sum=reaction.tolist(),
        applied_load=applied.tolist(),
        equilibrium_error=error,
    )
    if not error <= EQUILIBRIUM_TOLERANCE:  # also catches NaN
        raise RuntimeError(f"reactions do not balance the load (error {error:.2%})")
    result.update(status="ok", message="")
