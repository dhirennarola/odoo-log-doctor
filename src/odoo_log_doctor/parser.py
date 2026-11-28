"""Split an Odoo server log into entries (one log line plus its traceback or extra lines)."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field

# 2026-11-21 22:00:28,644 75818 ERROR dbname odoo.addons.sale.models.x: message
LINE_RE = re.compile(
    r"^(?P<time>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d+ (?P<pid>\d+) "
    r"(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL) (?P<db>\S+) (?P<logger>[\w.\-]+): ?(?P<message>.*)$"
)
FRAME_RE = re.compile(r'^\s*File "(?P<path>[^"]+)", line (?P<line>\d+), in (?P<func>.+)$')
EXC_RE = re.compile(
    r"^(?P<type>[A-Za-z_][\w.]*(?:Error|Exception|Warning|Exit|Interrupt|Violation)\b)(?::\s?(?P<msg>.*))?$"
)
ODOO_ROOT_RE = re.compile(r"^(.*/)odoo/(?:orm|models|fields|api|http|service|modules|tools|sql_db|tests)\b")
ADDON_RE = re.compile(
    r"/(?P<module>[a-z0-9_]+)/(?:models|controllers|wizard|wizards|report|tests|tools|lib|"
    r"services|populate|data|security|views|static|__init__\.py|__manifest__\.py|[a-z0-9_]+\.py)"
)


@dataclass
class Frame:
    path: str
    line: int
    func: str


@dataclass
class Entry:
    time: str
    pid: int
    level: str
    db: str
    logger: str
    message: str
    extra: list[str] = field(default_factory=list)

    @property
    def frames(self) -> list[Frame]:
        out = []
        for row in self.extra:
            m = FRAME_RE.match(row)
            if m:
                out.append(Frame(m["path"], int(m["line"]), m["func"].strip()))
        return out

    @property
    def exception(self) -> tuple[str, str] | None:
        """The last 'SomeError: message' line of the traceback, if any (with its follow-on lines)."""
        rows = self.extra
        for i in range(len(rows) - 1, -1, -1):
            m = EXC_RE.match(rows[i].strip())
            if m and not rows[i].startswith(" "):
                tail = " ".join(r.strip() for r in rows[i + 1 : i + 6] if r.strip())
                msg = (m["msg"] or "").strip()
                return m["type"], (msg + (" " + tail if tail else "")).strip()
        return None

    @property
    def text(self) -> str:
        return "\n".join([self.message, *self.extra])


def parse_lines(lines: Iterable[str]) -> Iterator[Entry]:
    current: Entry | None = None
    for raw in lines:
        line = raw.rstrip("\n")
        m = LINE_RE.match(line)
        if m:
            if current:
                yield current
            current = Entry(m["time"], int(m["pid"]), m["level"], m["db"], m["logger"], m["message"].rstrip())
        elif line.startswith("Traceback (most recent call last)") and (
            current is None or current.level in ("INFO", "DEBUG")
        ):
            # A crash outside the logger (for example at start-up) prints a bare traceback.
            if current:
                yield current
            current = Entry("", 0, "CRITICAL", "", "python", "Uncaught exception (not logged by Odoo)", [line])
        elif current is not None and line.strip():
            current.extra.append(line)
    if current:
        yield current


SUBFOLDERS = {
    "models",
    "controllers",
    "wizard",
    "wizards",
    "report",
    "reports",
    "tests",
    "tools",
    "lib",
    "services",
    "populate",
    "data",
    "security",
    "views",
    "static",
    "migrations",
    "hooks",
}


def _module_from_path(path: str) -> str | None:
    """The addon folder in a file path: the folder right before a known subfolder, or the file's own folder."""
    parts = path.split("/")
    for i in range(len(parts) - 2, 0, -1):
        if parts[i] in SUBFOLDERS and re.fullmatch(r"[a-z0-9_]+", parts[i - 1]):
            return parts[i - 1]
    parent = parts[-2] if len(parts) > 1 else ""
    if re.fullmatch(r"[a-z0-9_]+", parent) and parent not in {"odoo", "addons", "site-packages"}:
        return parent
    return None


def module_of(entry: Entry, core_markers: tuple[str, ...] = ()) -> str | None:
    """Best guess at the custom module that caused this entry.

    Prefer the deepest traceback frame that is not in Odoo core or a Python library;
    fall back to the logger name (odoo.addons.<module>....).
    """
    paths = [frame.path.replace("\\", "/") for frame in entry.frames]
    # Find Odoo's own install folder from frames inside the ORM/server code, e.g. /opt/odoo19/odoo/orm/models.py
    roots = {m.group(1) for p in paths if (m := ODOO_ROOT_RE.search(p))}
    core = ("/site-packages/", "/dist-packages/", "/lib/python", "/odoo/addons/", "/odoo/odoo/", *roots, *core_markers)
    for path in reversed(paths):
        if not path.endswith(".py") or any(marker in path for marker in core):  # skip core, libraries, .pyx
            continue
        module = _module_from_path(path)
        if module:
            return module
    m = re.search(r'(?:install|load) module "?([a-z0-9_]+)"?', entry.text)
    if m:
        return m.group(1)
    # ParseError / XML errors mention the file being loaded
    m = re.search(r"/([a-z0-9_]+)/(?:views|security|data|report|wizard)/[\w.\-]+\.xml", entry.text)
    if m:
        return m.group(1)
    parts = entry.logger.split(".")
    if len(parts) > 2 and parts[0] == "odoo" and parts[1] == "addons":
        return parts[2]
    m = re.search(r"for '([a-z0-9_]+)'", entry.message)  # "Missing `license` key in manifest for 'x'"
    if m:
        return m.group(1)
    return None
