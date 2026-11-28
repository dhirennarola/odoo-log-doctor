"""Group log entries into problems, match each to a known cause, and rank them."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from .parser import Entry, module_of, parse_lines
from .rules import Rule, match

LEVEL_RANK = {"CRITICAL": 0, "ERROR": 1, "WARNING": 2}
NOISE_LOGGERS = ("odoo.modules.loading", "werkzeug")
VOLATILE = [
    (re.compile(r"/[\w./\-]*autopilot_addons_\w+/"), "/addons/"),  # temp folders from install runs
    (re.compile(r"0x[0-9a-f]+"), "0x…"),
    (re.compile(r"\b[0-9a-f]{6,}\b"), "…"),
    (re.compile(r"\d+(\.\d+)?"), "N"),  # also inside ids such as 'S00042' or 'name12'
    (re.compile(r"Key \(([^)]*)\)=\([^)]*\)"), r"Key (\1)=(…)"),  # PostgreSQL duplicate-key detail
    # Mask quoted free text (values), but keep quoted identifiers such as field and model names.
    (re.compile(r"'(?![\w.]+')[^']{0,80}'"), "'…'"),
    (re.compile(r'"(?![\w.]+")[^"]{0,80}"'), '"…"'),
]


def signature(entry: Entry) -> str:
    """A stable key so repeats of the same problem fall into one group."""
    exc = entry.exception
    base = f"{exc[0]}: {exc[1][:160]}" if exc else entry.message[:200]
    logger = re.sub(r"^odoo\.addons\.(\w+)\..*", r"odoo.addons.\1", entry.logger)
    for pattern, repl in VOLATILE:
        base = pattern.sub(repl, base)
    return f"{entry.level}|{logger}|{module_of(entry)}|{base}"


@dataclass
class Problem:
    key: str
    level: str
    logger: str
    summary: str
    module: str | None
    rule: Rule | None
    count: int = 0
    first: str = ""
    last: str = ""
    databases: set[str] = field(default_factory=set)
    sample: str = ""
    explanation: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "level": self.level,
            "summary": self.summary,
            "module": self.module,
            "count": self.count,
            "first": self.first,
            "last": self.last,
            "databases": sorted(self.databases),
            "rule": self.rule.id if self.rule else None,
            "title": self.rule.title if self.rule else None,
            "category": self.rule.category if self.rule else None,
            "cause": self.rule.cause if self.rule else None,
            "fix": self.rule.fix if self.rule else None,
            "explanation": self.explanation,
            "sample": self.sample,
        }


def _summary(entry: Entry) -> str:
    exc = entry.exception
    if exc:
        return f"{exc[0].split('.')[-1]}: {exc[1]}"[:300]
    return entry.message[:300]


def diagnose(lines: Iterable[str], min_level: str = "WARNING") -> list[Problem]:
    """Read log lines and return problems, most serious and most frequent first."""
    limit = LEVEL_RANK[min_level]
    groups: dict[str, Problem] = {}
    for entry in parse_lines(lines):
        rank = LEVEL_RANK.get(entry.level)
        if rank is None or rank > limit or (entry.level == "WARNING" and entry.logger.startswith(NOISE_LOGGERS)):
            continue
        key = signature(entry)
        problem = groups.get(key)
        if problem is None:
            problem = groups[key] = Problem(
                key=key,
                level=entry.level,
                logger=entry.logger,
                summary=_summary(entry),
                module=module_of(entry),
                rule=match(entry.text),
                first=entry.time,
                sample="\n".join([entry.message, *entry.extra[-25:]])[:4000],
            )
        problem.count += 1
        problem.last = entry.time
        problem.databases.add(entry.db)
    # Rank: errors first, then how often, then known problems before unknown ones.
    return sorted(groups.values(), key=lambda p: (LEVEL_RANK[p.level], -p.count, p.rule is None, p.first))


def diagnose_text(text: str, min_level: str = "WARNING") -> list[Problem]:
    return diagnose(text.splitlines(), min_level=min_level)
