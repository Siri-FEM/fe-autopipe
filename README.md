# fe-autopipe

[![CI](https://github.com/Siri-FEM/fe-autopipe/actions/workflows/ci.yml/badge.svg)](https://github.com/Siri-FEM/fe-autopipe/actions/workflows/ci.yml)

Parametric linear-elastic FE studies driven from Python: Gmsh meshing, CalculiX solve and automated post-processing, to be verified on NAFEMS LE1.

> **Status:** early development. The tooling is in place; no FE results yet.

## Quick start

Requires Python 3.11+ and [CalculiX](http://www.calculix.de/) (`ccx`).

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
$env:FE_AUTOPIPE_CCX = "C:\path\to\ccx.exe"   # not needed if ccx is on PATH
fe-autopipe doctor
pytest
```

On Ubuntu: `sudo apt-get install calculix-ccx libglu1-mesa libxcursor1 libxft2 libxinerama1`.

## Planned verification
- Cantilever: tip deflection against Timoshenko beam theory
- NAFEMS LE1: σyy at point D against 92.7 MPa, with mesh convergence for four element types
- Plate with a hole: Kt against Heywood and Kirsch

## Licence
MIT
