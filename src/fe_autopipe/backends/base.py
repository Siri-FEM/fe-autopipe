"""The interface every solver backend implements."""

from pathlib import Path
from typing import Protocol

from fe_autopipe.model import Model, Results


class SolverError(RuntimeError):
    """A solver could not be run, or ran and failed."""


class Backend(Protocol):
    name: str

    def available(self) -> bool:
        """Whether the solver can be run on this machine."""
        ...

    def version(self) -> str: ...

    def solve(self, model: Model, workdir: Path) -> Results:
        """Solve the model, keeping any solver files in workdir."""
        ...
