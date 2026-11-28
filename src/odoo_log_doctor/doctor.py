"""Group log entries into problems, match each to a known cause, and rank them."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from .parser import Entry, module_of, parse_lines
from .rules import Rule, match

LEVEL_RANK = {"CRITICAL": 0, "ERROR": 1, "WARNING": 2}
# Follow-up lines Odoo prints after the real error when the registry cannot load.
FOLLOW_UP_RE = re.compile(r"^(Failed to load registry|Failed to initialize database)")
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
    follow_ups: dict[str, int] = field(default_factory=dict)  # follow-up message -> how many times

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
            "follow_ups": self.follow_ups,
            "sample": self.sample,
        }


def _summary(entry: Entry) -> str:
    exc = entry.exception
    if exc:
        return f"{exc[0].split('.')[-1]}: {exc[1]}"[:300]
    return entry.message[:300]


def _real_cause(entries: list[Entry], i: int) -> int | None:
    """Index of the entry that holds the real error behind a follow-up line, or None.

    Odoo usually prints the traceback right after the follow-up lines (same second), so look
    forward first. Otherwise take the nearest earlier traceback in the same database.
    """
    entry = entries[i]
    if entry.exception or not FOLLOW_UP_RE.match(entry.message):
        return None
    same_db = [
        j for j, e in enumerate(entries) if e.db == entry.db and e.exception and e.level in ("ERROR", "CRITICAL")
    ]
    after = [j for j in same_db if j > i and entries[j].time == entry.time]
    before = [j for j in same_db if j < i]
    return after[0] if after else (before[-1] if before else None)


def diagnose(lines: Iterable[str], min_level: str = "WARNING") -> list[Problem]:
    """Read log lines and return problems, most serious and most frequent first."""
    limit = LEVEL_RANK[min_level]
    groups: dict[str, Problem] = {}
    entries = list(parse_lines(lines))
    causes = {i: _real_cause(entries, i) for i in range(len(entries))}
    for i, entry in enumerate(entries):
        rank = LEVEL_RANK.get(entry.level)
        if rank is None or rank > limit or (entry.level == "WARNING" and entry.logger.startswith(NOISE_LOGGERS)):
            continue
        if causes[i] is not None:
            continue  # counted under the real error below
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
    for i, cause in causes.items():
        problem = groups.get(signature(entries[cause])) if cause is not None else None
        if problem is not None:
            text = _summary(entries[i])
            problem.follow_ups[text] = problem.follow_ups.get(text, 0) + 1
    # Rank: errors first, then how often, then known problems before unknown ones.
    return sorted(groups.values(), key=lambda p: (LEVEL_RANK[p.level], -p.count, p.rule is None, p.first))


def diagnose_text(text: str, min_level: str = "WARNING") -> list[Problem]:
    return diagnose(text.splitlines(), min_level=min_level)
