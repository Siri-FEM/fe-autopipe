# Verification

## Cantilever against Timoshenko beam theory

L = 100 mm, H = 10 mm, t = 1 mm, E = 210 000 MPa, nu = 0.3, P = 10 N, plane stress.
Reference tip deflection 0.191962 mm (bending 0.190476 + shear 0.001486).
Solver: CalculiX 2.24.

| Element | h [mm] | Nodes | Tip deflection [mm] | Error [%] | Equilibrium error |
|---|---|---|---|---|---|
| CPS3 | 5 | 63 | 0.098407 | -48.736 | 4.8e-06 |
| CPS3 | 2 | 306 | 0.165840 | -13.608 | 4.0e-07 |
| CPS3 | 1 | 1111 | 0.184299 | -3.992 | 6.4e-07 |
| CPS3 | 0.5 | 4221 | 0.189663 | -1.198 | 2.4e-06 |
| CPS4 | 5 | 63 | 0.169877 | -11.505 | 1.0e-06 |
| CPS4 | 2 | 306 | 0.187582 | -2.282 | 6.0e-07 |
| CPS4 | 1 | 1111 | 0.190515 | -0.754 | 4.6e-13 |
| CPS4 | 0.5 | 4221 | 0.191287 | -0.352 | 8.4e-08 |
| CPS6 | 5 | 205 | 0.191207 | -0.393 | 4.7e-07 |
| CPS6 | 2 | 1111 | 0.191486 | -0.248 | 2.8e-07 |
| CPS6 | 1 | 4221 | 0.191536 | -0.222 | 1.1e-07 |
| CPS6 | 0.5 | 16441 | 0.191554 | -0.213 | 2.3e-07 |
| CPS8 | 5 | 165 | 0.191233 | -0.380 | 1.6e-06 |
| CPS8 | 2 | 861 | 0.191486 | -0.248 | 3.0e-07 |
| CPS8 | 1 | 3221 | 0.191534 | -0.223 | 1.1e-07 |
| CPS8 | 0.5 | 12441 | 0.191553 | -0.213 | 1.4e-07 |

**Reading the table**

- The quadratic elements (CPS6, CPS8) are already close on coarse meshes.
- The linear elements (CPS3, CPS4) are too stiff on coarse meshes: they cannot bend without
  spurious shear strain (shear locking), and converge as the mesh is refined.
- The reference is beam theory, not an exact 2D solution: the fully clamped end also stops the
  Poisson contraction, so the FE result need not converge to it exactly.

## Patch test

Uniform tension on distorted CPS3, CPS4, CPS6 and CPS8 meshes (`tests/test_patch.py`):
displacements match the exact field within 1e-5 and nodal stresses within 1e-4 (relative).
CalculiX's integration-point stresses are exact; its extrapolation to nodes causes the remainder.
