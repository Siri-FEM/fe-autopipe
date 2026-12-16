# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Package skeleton with a `fe-autopipe` command-line entry point.
- `fe-autopipe doctor`, which checks the Python packages and the CalculiX executable.
- CI: lint, format, type check, tests and coverage on Ubuntu with CalculiX; unit tests on Windows.
- Reference solutions: Euler-Bernoulli and Timoshenko cantilever, Kirsch, Heywood and the NAFEMS LE1 target.
- Solver-independent `Model` with work-equivalent edge loads, and structured cantilever meshing with Gmsh.
