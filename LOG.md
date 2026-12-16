# Engineering log

Decisions, solver quirks and verification misses.

## 2026-12-16
- `ccx -v` exits with code 201 even when it works, so `ccx_version` judges by the output.
- A wrong `FE_AUTOPIPE_CCX` is reported as "not found" rather than falling back to another ccx on PATH.
- Windows development uses CalculiX 2.24; every result will record its solver version.
- The Timoshenko tip deflection for the reference cantilever is 0.191962 mm. An earlier hand value of 0.19197 added two rounded terms.
- ccx 2.24, uniform stress on CPS8: integration-point values are exact, but nodal values in `.frd` are off by up to 5e-5 relative (its extrapolation). The patch test therefore allows 1e-4 on nodal stress.
- ccx prints `RF` as support reaction plus applied load, so applied loads are subtracted on the held dofs.
- ccx solves an unsupported model "successfully" with displacements around 1e11 mm. `Model.check_supported` rejects it first.
