"""Types shared by all solver backends."""


class SolverError(RuntimeError):
    """A solver could not be run, or ran and failed."""
