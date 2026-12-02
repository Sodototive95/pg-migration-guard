"""CLI entrypoint for pg-migration-guard."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analyzer import Severity, analyze_sql


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pg-migration-guard",
        description="Check PostgreSQL migration files for table-locking operations.",
    )
    parser.add_argument("paths", nargs="+", type=Path, help="SQL migration file(s) to check")
    parser.add_argument(
        "--fail-on",
        choices=["HIGH", "MEDIUM"],
        default="HIGH",
        help="Minimum severity that causes a non-zero exit code (default: HIGH)",
    )
    args = parser.parse_args(argv)

    exit_code = 0
    for path in args.paths:
        if not path.is_file():
            print(f"Error: {path} is not a file", file=sys.stderr)
            return 2
        findings = analyze_sql(path.read_text(encoding="utf-8"))
        for f in findings:
            print(f"{path}:{f.line}: [{f.severity.value}] {f.rule}: {f.message}")
            print(f"  -> {f.suggestion}")
            if f.severity == Severity.HIGH or args.fail_on == "MEDIUM":
                exit_code = 1

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
