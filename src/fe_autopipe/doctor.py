"""Environment check behind ``fe-autopipe doctor``."""

import importlib
import platform
import sys
from dataclasses import dataclass
from importlib import metadata

from fe_autopipe.backends import calculix
from fe_autopipe.backends.base import SolverError

# (distribution name, import name)
REQUIRED_PACKAGES = (
    ("numpy", "numpy"),
    ("scipy", "scipy"),
    ("matplotlib", "matplotlib"),
    ("pandas", "pandas"),
    ("gmsh", "gmsh"),
    ("meshio", "meshio"),
    ("scikit-fem", "skfem"),
)


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


def check_python() -> Check:
    return Check("python", sys.version_info >= (3, 11), platform.python_version())


def check_package(distribution: str, module: str) -> Check:
    # Importing, not just reading metadata, catches missing system libraries (Gmsh on Linux).
    try:
        importlib.import_module(module)
        return Check(distribution, True, metadata.version(distribution))
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        return Check(distribution, False, str(exc))


def check_ccx() -> Check:
    path = calculix.find_ccx()
    if path is None:
        return Check("ccx", False, f"not found: set {calculix.CCX_ENV_VAR} or put ccx on PATH")
    try:
        return Check("ccx", True, f"{calculix.ccx_version(path)} ({path})")
    except SolverError as exc:
        return Check("ccx", False, str(exc))


def run_checks() -> list[Check]:
    return [check_python(), *(check_package(*p) for p in REQUIRED_PACKAGES), check_ccx()]


def main() -> int:
    """Print one line per check. Return 1 if anything required is missing."""
    checks = run_checks()
    for check in checks:
        print(f"{'ok  ' if check.ok else 'FAIL'}  {check.name:<12} {check.detail}")
    return 0 if all(check.ok for check in checks) else 1
