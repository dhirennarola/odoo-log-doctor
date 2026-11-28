"""Optional AI explanation for problems that no rule knows.

Works with any OpenAI-compatible server; the default is a local Ollama, so logs stay on
the machine. Before anything is sent, e-mail addresses, IP addresses, long numbers and
secrets that look like keys or passwords are masked.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Any

from .doctor import Problem

DEFAULT_BASE = "http://localhost:11434/v1"
DEFAULT_MODEL = "qwen3.5:9b"
SYSTEM = (
    "You are a senior Odoo developer. You get one error from an Odoo server log with its traceback. "
    "In at most 5 short lines of plain English say: (1) what went wrong, (2) the most likely cause, "
    "(3) the exact fix (file, field or method to change). If the error looks like an Odoo version "
    "upgrade issue, say which API changed. Do not invent file names that are not in the traceback."
)
MASKS = [
    (re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}"), r"\1 <hidden>"),
    (re.compile(r"(?i)([a-z]+://)[^\s:/@]+:[^\s@/]+@"), r"\1<user>:<hidden>@"),  # credentials in URLs
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "<email>"),
    (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"), "<ip>"),
    # IPv6: the short "::" form, or 6-8 groups (clock times like 10:15:00 have only 3).
    (
        re.compile(
            r"(?<![\w:])(?:[0-9a-f]{1,4}:){1,6}:(?:[0-9a-f]{1,4}(?::[0-9a-f]{1,4})*)?(?![\w:])"
            r"|(?<![\w:])(?:[0-9a-f]{1,4}:){5,7}[0-9a-f]{1,4}(?![\w:])",
            re.I,
        ),
        "<ip>",
    ),
    (
        re.compile(
            r"""(?i)(["']?(?:password|passwd|pwd|secret|client_secret|token|access_token|api[_-]?key|session_id)["']?)"""
            r"""\s*[=:]\s*(?:"[^"]*"|'[^']*'|\S+)"""
        ),
        r"\1=<hidden>",
    ),
    (re.compile(r"\b(?:sk|pk|ghp|xox[bp])[-_][A-Za-z0-9_-]{10,}\b|\bAKIA[0-9A-Z]{16}\b"), "<key>"),
    (re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"), "<iban>"),
    (re.compile(r"\+?\d[\d ()-]{8,}\d"), "<number>"),
    (re.compile(r"Key \(([^)]*)\)=\([^)]*\)"), r"Key (\1)=(<value>)"),
    (re.compile(r"/(?:home|Users)/[^/\s]+"), "/home/<user>"),
]


def mask(text: str) -> str:
    for pattern, repl in MASKS:
        text = pattern.sub(repl, text)
    return text


def explain(
    problem: Problem,
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    timeout: int = 180,
) -> str:
    base = (base_url or os.environ.get("LOGDOCTOR_AI_BASE") or DEFAULT_BASE).rstrip("/")
    payload: dict[str, Any] = {
        "model": model or os.environ.get("LOGDOCTOR_AI_MODEL") or DEFAULT_MODEL,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": mask(problem.sample)},
        ],
    }
    if base.startswith(("http://localhost", "http://127.0.0.1")):
        payload["reasoning_effort"] = "none"  # local reasoning models answer much faster without "thinking"
    headers = {"content-type": "application/json"}
    key = api_key or os.environ.get("LOGDOCTOR_AI_KEY")
    if key:
        headers["authorization"] = f"Bearer {key}"
    request = urllib.request.Request(f"{base}/chat/completions", data=json.dumps(payload).encode(), headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read())
    except OSError as exc:
        raise RuntimeError(f"Could not reach the AI server at {base}: {exc}") from exc
    content = ((body.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    if not content.strip():
        raise RuntimeError("The AI server returned an empty answer.")
    return str(content).strip()
