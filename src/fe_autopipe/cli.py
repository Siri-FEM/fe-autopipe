"""Command-line entry point: ``fe-autopipe``."""

import argparse
from pathlib import Path
from typing import Any

from fe_autopipe import __version__, doctor, pipeline
from fe_autopipe.backends import BACKENDS
from fe_autopipe.model import NODES_PER_ELEMENT


def _summary(result: dict[str, Any]) -> str:
    if result["status"] != "ok":
        return f"FAILED  {result['message']}"
    return "\n".join(
        [
            f"{result['case']}  {result['element']}  h = {result['h']:g} mm  "
            f"({result['n_nodes']} nodes, {result['backend']} {result['solver_version']})",
            f"  {result['qoi_name']:<20} {result['qoi_value']:.6f}",
            f"  {'reference':<20} {result['reference']:.6f}",
            f"  {'relative error':<20} {result['rel_error']:+.3%}",
            f"  {'equilibrium error':<20} {result['equilibrium_error']:.2e}",
            f"  {'runtime':<20} {result['runtime_s']:.2f} s",
            f"  files in {result['run_dir']}",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fe-autopipe", description=__doc__)
    parser.add_argument("--version", action="version", version=f"fe-autopipe {__version__}")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("doctor", help="check that Python packages and CalculiX are usable")
    run = commands.add_parser("run", help="mesh, solve and verify one case")
    run.add_argument("case", choices=sorted(pipeline.CASES))
    defaults = pipeline.DEFAULTS
    run.add_argument("--element", choices=list(NODES_PER_ELEMENT), default=defaults["element"])
    run.add_argument("--h", type=float, default=defaults["h"], help="element size in mm")
    run.add_argument("--backend", choices=sorted(BACKENDS), default=defaults["backend"])
    run.add_argument("--results-dir", type=Path, default=Path("results"))
    args = parser.parse_args(argv)

    if args.command == "doctor":
        return doctor.main()
    if args.command == "run":
        params = {key: getattr(args, key) for key in ("case", "element", "h", "backend")}
        result = pipeline.run_case(params, args.results_dir)
        print(_summary(result))
        return 0 if result["status"] == "ok" else 1
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
