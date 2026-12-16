"""Command-line entry point: ``fe-autopipe``."""

import argparse

from fe_autopipe import __version__, doctor


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fe-autopipe", description=__doc__)
    parser.add_argument("--version", action="version", version=f"fe-autopipe {__version__}")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("doctor", help="check that Python packages and CalculiX are usable")
    args = parser.parse_args(argv)

    if args.command == "doctor":
        return doctor.main()
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
