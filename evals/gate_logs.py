"""Score odoo-log-doctor on real install/test logs from Upgrade Autopilot's install gate.

Each log file is named autopilot_<version>_<module>_<hash>.install.log, so we know which
module was being installed. For every ERROR problem we check:

- culprit: did the tool name that module (when the error comes from module code)?
- known cause: did a specific rule match (not only the generic test/summary rules)?

Usage: python evals/gate_logs.py /path/to/build/gate/19.0 [more dirs] > evals/GATE_LOGS.md
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

from odoo_log_doctor import diagnose

NAME_RE = re.compile(r"autopilot_\d+_\d+_(?P<module>[a-z0-9_]+?)_[0-9a-f]{6}\.install\.log$")
GENERIC = {"TEST-SUMMARY", "SRV-REGISTRY"}  # lines that only point at other errors


def main(dirs: list[Path]) -> int:
    rows = []
    culprit_hit = culprit_total = known = errors_total = 0
    rules = Counter()
    unknown_samples: list[str] = []
    for d in dirs:
        for log in sorted(d.glob("*.install.log")):
            m = NAME_RE.search(log.name)
            if not m:
                continue
            expected = m["module"]
            problems = [p for p in diagnose(log.read_text(errors="replace").splitlines(), min_level="ERROR")]
            for p in problems:
                if p.rule and p.rule.id in GENERIC:
                    continue
                errors_total += 1
                if p.rule:
                    known += 1
                    rules[p.rule.id] += 1
                else:
                    unknown_samples.append(f"{log.name}: {p.summary[:140]}")
                if p.sample and ("Traceback" in p.sample or "ParseError" in p.sample):
                    culprit_total += 1
                    culprit_hit += p.module == expected
                    if p.module != expected:
                        rows.append(f"| `{log.name}` | {expected} | {p.module} | {p.summary[:90]} |")
    print("# odoo-log-doctor on real install-gate logs\n")
    print(f"Logs: {', '.join(str(d) for d in dirs)}\n")
    print(f"- ERROR problems (excluding summary lines): **{errors_total}**")
    print(f"- With a known cause: **{known}/{errors_total}** ({100 * known / max(errors_total, 1):.1f}%)")
    print(
        f"- Right culprit module (errors with a traceback): **{culprit_hit}/{culprit_total}** "
        f"({100 * culprit_hit / max(culprit_total, 1):.1f}%)\n"
    )
    print("Rules used: " + ", ".join(f"{r} ({n})" for r, n in rules.most_common()) + "\n")
    if rows:
        print("## Wrong culprit\n\n| Log | Expected | Found | Error |\n|---|---|---|---|")
        print("\n".join(rows) + "\n")
    if unknown_samples:
        print("## No known cause\n")
        print("\n".join(f"- {s}" for s in sorted(set(unknown_samples))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main([Path(a) for a in sys.argv[1:]]))
