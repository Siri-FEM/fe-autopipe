"""CalculiX backend.

The executable is taken from the ``FE_AUTOPIPE_CCX`` environment variable if it
is set, otherwise from PATH as ``ccx``.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

from fe_autopipe.backends.base import SolverError

CCX_ENV_VAR = "FE_AUTOPIPE_CCX"


def find_ccx() -> str | None:
    """Return the path of the ccx executable, or None if it cannot be found.

    A set but wrong ``FE_AUTOPIPE_CCX`` returns None instead of silently falling
    back to a different solver on PATH.
    """
    configured = os.environ.get(CCX_ENV_VAR)
    if configured:
        return configured if Path(configured).is_file() else None
    return shutil.which("ccx")


def ccx_version(ccx: str) -> str:
    """Return the version string reported by ``ccx -v``."""
    try:
        proc = subprocess.run([ccx, "-v"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SolverError(f"could not run {ccx}: {exc}") from exc
    # ccx -v exits with code 201 even on success, so the output decides.
    match = re.search(r"Version\s+(\d+(?:\.\d+)*)", proc.stdout + proc.stderr)
    if match is None:
        raise SolverError(f"{ccx} -v printed no version (exit code {proc.returncode})")
    return match.group(1)
