# Engineering log

Decisions, solver quirks and verification misses.

## 2026-12-16
- `ccx -v` exits with code 201 even when it works, so `ccx_version` judges by the output.
- A wrong `FE_AUTOPIPE_CCX` is reported as "not found" rather than falling back to another ccx on PATH.
- Windows development uses CalculiX 2.24; every result will record its solver version.
