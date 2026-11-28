"""Command line: odoo-log-doctor odoo.log [--format html -o report.html] [--explain]."""

from __future__ import annotations

import argparse
import gzip
import sys
from pathlib import Path

from . import __version__
from .doctor import diagnose
from .explain import explain
from .report import to_html, to_json, to_text


def _read(path: str) -> list[str]:
    if path == "-":
        return sys.stdin.read().splitlines()
    p = Path(path)
    opener = gzip.open if p.suffix == ".gz" else open
    with opener(p, "rt", encoding="utf-8", errors="replace") as handle:
        return handle.read().splitlines()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="odoo-log-doctor", description="Explain the problems in an Odoo server log.")
    parser.add_argument("log", help="log file (.log or .gz), or - for stdin")
    parser.add_argument("--level", choices=["ERROR", "WARNING"], default="WARNING", help="lowest level to show")
    parser.add_argument("--format", choices=["text", "json", "html"], default="text")
    parser.add_argument("--output", "-o", help="write the report to this file")
    parser.add_argument(
        "--explain", action="store_true", help="ask an AI about errors with no known cause (local Ollama by default)"
    )
    parser.add_argument("--explain-limit", type=int, default=5, help="max problems sent to the AI (default 5)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    try:
        lines = _read(args.log)
    except OSError as exc:
        print(f"Cannot read {args.log}: {exc}", file=sys.stderr)
        return 2
    problems = diagnose(lines, min_level=args.level)

    if args.explain:
        unknown = [p for p in problems if p.level != "WARNING" and (p.rule is None or p.rule.id.startswith("CODE-"))]
        for problem in unknown[: args.explain_limit]:
            try:
                problem.explanation = explain(problem)
            except RuntimeError as exc:
                print(f"AI explanation skipped: {exc}", file=sys.stderr)
                break

    render = {"text": to_text, "json": to_json, "html": to_html}[args.format]
    output = render(problems, args.log)
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"Report written to {args.output}")
    else:
        print(output)
    return 1 if any(p.level in ("ERROR", "CRITICAL") for p in problems) else 0


if __name__ == "__main__":
    raise SystemExit(main())
