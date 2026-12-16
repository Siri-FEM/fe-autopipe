"""Solver backends."""

from fe_autopipe.backends.base import Backend, SolverError
from fe_autopipe.backends.calculix import CalculixBackend

BACKENDS: dict[str, type[Backend]] = {CalculixBackend.name: CalculixBackend}


def get_backend(name: str) -> Backend:
    if name not in BACKENDS:
        raise ValueError(f"backend must be one of {sorted(BACKENDS)}, got {name!r}")
    return BACKENDS[name]()


__all__ = ["BACKENDS", "Backend", "SolverError", "get_backend"]
