# Methodology

## Model
- 2D plane stress, isotropic linear elasticity, small displacements. Units are mm, N and MPa.
- Gmsh meshes the geometry; a solver-independent `Model` holds nodes, elements, sets,
  supports and edge loads; a backend translates it for the solver.

## Loads and supports
- Edge tractions are turned into work-equivalent nodal forces by Gauss integration
  (for a straight 3-node edge: 1/6, 4/6, 1/6). No load is applied at a single node.
- Models whose supports allow rigid-body motion are rejected before solving, because CalculiX
  does not report them.

## Checks on every run
- **Equilibrium:** support reactions must balance the applied load within 0.5%, or the run fails.
- CalculiX prints reaction plus applied load at a node, so applied loads are subtracted on the
  supported degrees of freedom.

## Cantilever
- Clamped edge: both displacements fixed. The tip load is a uniform shear traction.
- The tip deflection is the load-weighted mean over the tip edge, sum(f . u) / P.
- The clamped corners are stress singularities, so only displacement is compared, not stress.
