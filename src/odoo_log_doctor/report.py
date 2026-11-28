"""Show diagnosed problems as text, JSON or one self-contained HTML page."""

from __future__ import annotations

import json
from collections import Counter
from html import escape

from .doctor import Problem


def to_text(problems: list[Problem], source: str) -> str:
    errors = sum(1 for p in problems if p.level in ("ERROR", "CRITICAL"))
    known = sum(1 for p in problems if p.rule)
    out = [f"{source}: {len(problems)} problems ({errors} errors), {known} with a known cause", ""]
    for i, p in enumerate(problems, start=1):
        where = f" in {p.module}" if p.module else ""
        out.append(f"{i}. [{p.level}] x{p.count}{where}: {p.summary[:200]}")
        if p.rule:
            out.append(f"   {p.rule.title} ({p.rule.id})")
            out.append(f"   Why: {p.rule.cause}")
            out.append(f"   Fix: {p.rule.fix}")
        for text, n in p.follow_ups.items():
            out.append(f"   Follow-up of this error: {text[:120]} (x{n})")
        if p.explanation:
            out.extend("   AI: " + row for row in p.explanation.splitlines() if row.strip())
        out.append("")
    return "\n".join(out).rstrip()


def to_json(problems: list[Problem], source: str) -> str:
    return json.dumps({"source": source, "problems": [p.as_dict() for p in problems]}, indent=2)


CSS = """
:root{--bg:#f6f7fb;--card:#fff;--ink:#16202f;--muted:#5d6778;--line:#e1e5ee;--bad:#c2372f;--warn:#a86a00;--acc:#2456d6}
@media (prefers-color-scheme:dark){:root{--bg:#0f1522;--card:#172033;--ink:#e8ecf5;--muted:#9aa5b8;--line:#26324a;
--bad:#ff7b72;--warn:#e3b341;--acc:#6ea0ff}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:960px;margin:0 auto;padding:32px 16px}h1{font-size:1.5rem;margin:0 0 4px}.muted{color:var(--muted)}
.stats{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}.stat{background:var(--card);border:1px solid var(--line);
border-radius:10px;padding:10px 14px}.stat b{display:block;font-size:1.3rem}
section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-top:12px}
h2{font-size:1rem;margin:0;display:flex;gap:8px;flex-wrap:wrap;align-items:baseline}
.lvl{font-size:.72rem;font-weight:700;padding:1px 7px;border-radius:99px;border:1px solid currentColor}
.ERROR,.CRITICAL{color:var(--bad)}.WARNING{color:var(--warn)}.mod{color:var(--acc);font-weight:600}
dl{margin:8px 0 0;display:grid;grid-template-columns:max-content 1fr;gap:4px 12px}dt{color:var(--muted)}dd{margin:0}
details{margin-top:8px}pre{white-space:pre-wrap;font-size:.78rem;overflow-x:auto;background:var(--bg);padding:8px;
border-radius:6px;max-height:320px}
"""


def to_html(problems: list[Problem], source: str) -> str:
    errors = sum(1 for p in problems if p.level in ("ERROR", "CRITICAL"))
    known = sum(1 for p in problems if p.rule)
    modules = Counter(p.module for p in problems if p.module and p.level != "WARNING")
    top = ", ".join(f"{m} ({n})" for m, n in modules.most_common(3)) or "none"
    parts = [
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1'><title>Odoo log report</title>",
        f"<style>{CSS}</style></head><body><main><h1>Odoo log report</h1><p class='muted'>{escape(source)}</p>",
        "<div class='stats'>",
        f"<div class='stat'><b>{len(problems)}</b>problems</div><div class='stat'><b>{errors}</b>errors</div>",
        f"<div class='stat'><b>{known}</b>with a known cause</div>",
        f"<div class='stat'><b>{escape(top)}</b>modules with most errors</div></div>",
    ]
    for p in problems:
        parts.append(f"<section><h2><span class='lvl {p.level}'>{p.level}</span><span>x{p.count}</span>")
        if p.module:
            parts.append(f"<span class='mod'>{escape(p.module)}</span>")
        parts.append(f"<span>{escape(p.rule.title if p.rule else p.summary[:140])}</span></h2>")
        parts.append(f"<p class='muted'>{escape(p.summary[:300])}</p><dl>")
        if p.rule:
            parts.append(f"<dt>Why</dt><dd>{escape(p.rule.cause)}</dd><dt>Fix</dt><dd>{escape(p.rule.fix)}</dd>")
        for text, n in p.follow_ups.items():
            parts.append(f"<dt>Follow-up</dt><dd>{escape(text[:200])} (x{n})</dd>")
        if p.explanation:
            parts.append(f"<dt>AI</dt><dd>{escape(p.explanation)}</dd>")
        parts.append(f"<dt>Seen</dt><dd>{escape(p.first)} to {escape(p.last)}</dd></dl>")
        parts.append(f"<details><summary>Log sample</summary><pre>{escape(p.sample)}</pre></details></section>")
    parts.append(
        "<p class='muted'>Made with odoo-log-doctor. Need help fixing these? "
        "<a href='https://dhirennarola.com/contact?ref=odoo-log-doctor'>dhirennarola.com</a></p>"
        "</main></body></html>"
    )
    return "".join(parts)
