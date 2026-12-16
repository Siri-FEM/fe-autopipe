"""CalculiX backend: input-deck writer, solver runner and result parser.

The executable is taken from the ``FE_AUTOPIPE_CCX`` environment variable if it
is set, otherwise from PATH as ``ccx``.

CalculiX expands plane-stress elements into 3D ones internally. ``OUTPUT=2D``
and ``*NODE PRINT`` report results under the original node numbers.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np

from fe_autopipe.backends.base import SolverError
from fe_autopipe.model import FloatArray, Model, Results

CCX_ENV_VAR = "FE_AUTOPIPE_CCX"
JOB = "job"

# Fortran drops the "E" from three-digit exponents, e.g. 1.000000-100.
_MISSING_E = re.compile(r"(?<=\d)(?=[+-]\d{3}\b)")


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


def _lines_of(values: list[int], per_line: int = 8) -> list[str]:
    return [", ".join(map(str, values[i : i + per_line])) for i in range(0, len(values), per_line)]


def write_deck(model: Model, path: Path) -> None:
    """Write the model as a CalculiX input deck (node and element numbers are 1-based)."""
    lines = ["*NODE, NSET=NALL"]
    lines += [f"{i}, {x:.12g}, {y:.12g}" for i, (x, y) in enumerate(model.nodes, start=1)]

    element_id = 0
    for kind, connectivity in model.elements.items():
        lines.append(f"*ELEMENT, TYPE={kind}, ELSET=EALL")
        for element in connectivity:
            element_id += 1
            lines.append(", ".join(map(str, [element_id, *(element + 1).tolist()])))

    for name in dict.fromkeys(c.node_set for c in model.constraints):
        lines.append(f"*NSET, NSET={name.upper()}")
        lines += _lines_of((model.node_sets[name] + 1).tolist())

    lines += [
        "*MATERIAL, NAME=MAT",
        "*ELASTIC",
        f"{model.material.E_MPa:.12g}, {model.material.nu:.12g}",
        "*SOLID SECTION, ELSET=EALL, MATERIAL=MAT",
        f"{model.thickness_mm:.12g}",
        "*STEP",
        "*STATIC",
        "*BOUNDARY",
    ]
    for c in model.constraints:
        lines += [f"{c.node_set.upper()}, {dof}, {dof}, {c.value_mm:.12g}" for dof in c.dofs]

    forces = model.nodal_forces()
    loaded = [(n, dof, forces[n, dof]) for n, dof in np.argwhere(forces != 0).tolist()]
    if loaded:
        lines.append("*CLOAD")
        lines += [f"{n + 1}, {dof + 1}, {value:.12g}" for n, dof, value in loaded]

    lines += ["*NODE PRINT, NSET=NALL", "U"]
    for name in dict.fromkeys(c.node_set for c in model.constraints):
        lines += [f"*NODE PRINT, NSET={name.upper()}", "RF"]
    lines += ["*NODE FILE, OUTPUT=2D", "U", "*EL FILE, OUTPUT=2D", "S", "*END STEP"]
    path.write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")


def run_ccx(ccx: str, workdir: Path, timeout_s: float = 600.0) -> None:
    """Solve ``workdir/job.inp``. The solver log is kept in ``workdir/job.log``."""
    try:
        proc = subprocess.run(
            [ccx, "-i", JOB], cwd=workdir, capture_output=True, text=True, timeout=timeout_s
        )
    except subprocess.TimeoutExpired as exc:
        raise SolverError(f"ccx did not finish within {timeout_s:g} s") from exc
    except OSError as exc:
        raise SolverError(f"could not run {ccx}: {exc}") from exc
    log = proc.stdout + proc.stderr
    (workdir / f"{JOB}.log").write_text(log, encoding="utf-8")
    if proc.returncode != 0 or "*ERROR" in log:
        start = max(log.find("*ERROR"), 0)
        raise SolverError(f"ccx failed (exit code {proc.returncode}): {log[start : start + 400]}")


def read_dat(path: Path) -> dict[tuple[str, str], dict[int, tuple[float, ...]]]:
    """Parse nodal tables of a .dat file.

    Returns ``{(quantity, SET): {node number: (v1, v2, v3)}}`` where quantity is
    ``"displacements"`` or ``"forces"``.
    """
    header = re.compile(r"^\s*(displacements|forces) \(.*\) for set (\S+) and time")
    tables: dict[tuple[str, str], dict[int, tuple[float, ...]]] = {}
    current: dict[int, tuple[float, ...]] | None = None
    for line in path.read_text().splitlines():
        match = header.match(line)
        if match:
            current = tables.setdefault((match[1], match[2]), {})
        elif current is not None and line.strip():
            fields = _MISSING_E.sub("E", line).split()
            if len(fields) == 4 and fields[0].isdigit():
                current[int(fields[0])] = tuple(float(v) for v in fields[1:])
            else:
                current = None
    return tables


def read_frd_stress(path: Path) -> dict[int, tuple[float, ...]]:
    """Return ``{node number: (sxx, syy, sxy)}`` from the last STRESS block of a .frd file."""
    stress: dict[int, tuple[float, ...]] = {}
    in_block = False
    for line in path.read_text().splitlines():
        if line.startswith(" -4"):
            in_block = line.split()[1] == "STRESS"
            if in_block:
                stress = {}
        elif line.startswith(" -3"):
            in_block = False
        elif in_block and line.startswith(" -1"):
            # Fixed-width record: node number, then SXX SYY SZZ SXY SYZ SZX, 12 columns each.
            values = [float(_MISSING_E.sub("E", line[13 + 12 * i : 25 + 12 * i])) for i in range(4)]
            stress[int(line[3:13])] = (values[0], values[1], values[3])
    return stress


def _nodal_array(table: dict[int, tuple[float, ...]], n_nodes: int, n_columns: int) -> FloatArray:
    missing = [n for n in range(1, n_nodes + 1) if n not in table]
    if missing:
        raise SolverError(f"no results for {len(missing)} nodes, e.g. node {missing[0]}")
    return np.array([table[n][:n_columns] for n in range(1, n_nodes + 1)])


class CalculixBackend:
    """Solve a Model with CalculiX."""

    name = "calculix"

    def available(self) -> bool:
        return find_ccx() is not None

    def version(self) -> str:
        return ccx_version(self._executable())

    def _executable(self) -> str:
        ccx = find_ccx()
        if ccx is None:
            raise SolverError(f"CalculiX not found: set {CCX_ENV_VAR} or put ccx on PATH")
        return ccx

    def solve(self, model: Model, workdir: Path) -> Results:
        model.check_supported()
        ccx = self._executable()
        workdir.mkdir(parents=True, exist_ok=True)
        deck, dat, frd = (workdir / f"{JOB}.{ext}" for ext in ("inp", "dat", "frd"))
        for stale in (dat, frd):
            stale.unlink(missing_ok=True)
        write_deck(model, deck)
        run_ccx(ccx, workdir)
        if not (dat.is_file() and frd.is_file()):
            raise SolverError("ccx wrote no result files")

        tables = read_dat(dat)
        displacement = _nodal_array(tables[("displacements", "NALL")], model.n_nodes, 2)
        stress = _nodal_array(read_frd_stress(frd), model.n_nodes, 3)

        # ccx prints the total nodal force (support reaction + applied load).
        applied = model.nodal_forces()
        reactions: dict[str, FloatArray] = {}
        for constraint in model.constraints:
            table = tables[("forces", constraint.node_set.upper())]
            total = reactions.setdefault(constraint.node_set, np.zeros(2))
            for node in model.node_sets[constraint.node_set]:
                for dof in constraint.dofs:
                    total[dof - 1] += table[int(node) + 1][dof - 1] - applied[node, dof - 1]
        return Results(displacement, stress, reactions, (deck, dat, frd))
