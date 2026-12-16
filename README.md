# fe-autopipe

[![CI](https://github.com/Siri-FEM/fe-autopipe/actions/workflows/ci.yml/badge.svg)](https://github.com/Siri-FEM/fe-autopipe/actions/workflows/ci.yml)

Parametric linear-elastic FE studies driven from Python: Gmsh meshing, CalculiX solve, automated post-processing and verification.

**Cantilever tip deflection: 0.191486 mm vs 0.191962 mm from Timoshenko beam theory (-0.25 % error, CPS8, h = 2 mm).** Details and all element types: [docs/verification.md](docs/verification.md).

> **Status:** v0.1.0. The cantilever case runs end to end. NAFEMS LE1 is next.

## Quick start

Requires Python 3.11+ and [CalculiX](http://www.calculix.de/) (`ccx`).

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
$env:FE_AUTOPIPE_CCX = "C:\path\to\ccx.exe"   # not needed if ccx is on PATH
fe-autopipe doctor
fe-autopipe run cantilever --element CPS8 --h 2.0
pytest
```

From Python (`status` is `"failed"` with a message instead of an exception when a case goes wrong):

```python
from fe_autopipe.pipeline import run_case

result = run_case({"case": "cantilever", "element": "CPS8", "h": 2.0, "L_mm": 200.0})
print(result["qoi_value"], result["rel_error"])
```

## How it works

```
parameters -> Gmsh mesh -> Model -> CalculiX deck -> ccx -> parsed results -> error + equilibrium check
```

On Ubuntu: `sudo apt-get install calculix-ccx libglu1-mesa libxcursor1 libxft2 libxinerama1`.

## Next
- NAFEMS LE1: σyy at point D against 92.7 MPa, with mesh convergence for four element types
- Plate with a hole: Kt against Heywood and Kirsch

## Licence
MIT
