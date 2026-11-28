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
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "<email>"),
    (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"), "<ip>"),
    (re.compile(r"(?i)(password|passwd|secret|token|api[_-]?key)\s*[=:]\s*\S+"), r"\1=<hidden>"),
    (re.compile(r"\b(?:sk|pk|ghp|xox[bp])[-_][A-Za-z0-9_-]{10,}\b"), "<key>"),
    (re.compile(r"\b\d{9,}\b"), "<number>"),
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
