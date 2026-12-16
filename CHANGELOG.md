# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.0] - 2026-12-16

### Added
- Package skeleton with a `fe-autopipe` command-line entry point.
- `fe-autopipe doctor`, which checks the Python packages and the CalculiX executable.
- CI: lint, format, type check, tests and coverage on Ubuntu with CalculiX; unit tests on Windows.
- Reference solutions: Euler-Bernoulli and Timoshenko cantilever, Kirsch, Heywood and the NAFEMS LE1 target.
- Solver-independent `Model` with work-equivalent edge loads, and structured cantilever meshing with Gmsh.
- CalculiX backend: input-deck writer, solver runner with error reporting, `.dat`/`.frd` parsers and reaction recovery.
- Check that rejects models whose supports allow rigid-body motion.
- Patch test on distorted CPS3, CPS4, CPS6 and CPS8 meshes.
- `run_case` pipeline, `fe-autopipe run`, and the backend interface.
- Cantilever case verified against Timoshenko beam theory (-0.25 % with CPS8 at h = 2 mm).
