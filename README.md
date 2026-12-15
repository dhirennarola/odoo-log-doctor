# odoo-log-doctor

> Built by Dhiren Narola, Odoo Architect & AI Engineer. Want this on your system? [dhirennarola.com/contact](https://dhirennarola.com/contact?ref=odoo-log-doctor)

Turn a long Odoo server log into a short list of problems, each with **what it means**, **which custom module caused it** and **how to fix it**.

- Groups repeats, so 4,000 copies of the same traceback become one line with a count.
- Finds the culprit module from the traceback. It skips Odoo core and Python libraries, and detects Odoo's install folder by itself.
- 45+ known causes, including the Odoo 17/18/19 upgrade breakages that teams hit most. Examples: `groups_id` renamed to `group_ids`, `res.groups.users` renamed to `user_ids`, group categories replaced by privileges, `_sql_constraints` ignored, `res.partner.mobile` removed, `attrs` removed, `tree` renamed to `list`, `name_get` removed. Each rename was checked in the Odoo source.
- Also covers database, access-rights, server and performance problems: unique and not-null violations, serialization conflicts, timeouts, memory limits, wkhtmltopdf, ports, missing Python libraries, missing dependency modules and invalid manifest licences.
- **Optional AI explanation** for errors no rule knows, on a **free local model** (Ollama) by default. Emails, IP addresses, long numbers, passwords and API keys are masked before anything is sent.
- Text, JSON or a single HTML report. Reads `.log` and `.log.gz`, or stdin. Exit code 1 when there are errors.

Works with Odoo 14 to 20 logs. The upgrade hints focus on Odoo 17, 18 and 19.

## Install

```bash
pip install git+https://github.com/dhirennarola/odoo-log-doctor
```

Python 3.11+, no dependencies.

## Use

```bash
odoo-log-doctor /var/log/odoo/odoo-server.log
odoo-log-doctor odoo.log.gz --level ERROR --format html -o report.html
journalctl -u odoo --since today | odoo-log-doctor -
odoo-log-doctor odoo.log --explain            # AI for unknown errors (local Ollama)
```

Example (from a real Odoo 19 test run; paths shortened):

```text
examples/odoo.log: 5 problems (5 errors), 5 with a known cause

1. [ERROR] x1 in ai_credit_meter: AttributeError: 'res.groups' object has no attribute 'users'
   res.groups.users was renamed (UPG-GROUP-USERS)
   Why: Since Odoo 19 the users of a group are `user_ids` (and `all_user_ids` including implied groups).
   Fix: Replace `group.users` with `group.user_ids` (or `all_user_ids`).

4. [ERROR] x1 in ai_credit_meter: AttributeError: 'res.users' object has no attribute 'groups_id'
   res.users.groups_id was renamed (UPG-GROUPS-ID)
   Fix: Replace `groups_id` with `group_ids` in Python, XML views, domains and data files.
```

See [examples/sample-report.html](examples/sample-report.html) for the HTML report.

### AI with a free or hosted model

```bash
ollama pull qwen3.5:9b                                   # free, local (default)
export LOGDOCTOR_AI_BASE=https://api.groq.com/openai/v1   # or any OpenAI-compatible server
export LOGDOCTOR_AI_MODEL=llama-3.3-70b-versatile
export LOGDOCTOR_AI_KEY=...
```

At most 5 problems are sent by default (`--explain-limit`).

## How accurate is it?

Measured on real install-and-test logs:

| Check | Odoo 19 (83 logs of module builds) | Odoo 20 (OCA 19 modules installed on 20; the log set has grown since the first numbers) |
|---|---|---|
| Error problems with a known cause | 64/64 (100%) | 65/68 (95.6%) |
| Right culprit module (errors with a traceback) | 53/53 (100%) | 29/30 (96.7%) |

These logs were also used to write and tune the rules, so treat them as a tuning set, not an unseen test: on new logs expect lower numbers. An independent code review then found and fixed parser and privacy issues (chained tracebacks, ids splitting groups, more secret types masked). The first version scored 78% on culprit and 93% on known cause, and the misses led to four fixes. Reproduce with `python evals/gate_logs.py <log folder>`. On Odoo 20, the test was to install 20 OCA modules written for Odoo 19 (version bumped only) on Odoo 20 Community. The first 6 logs turned up the new Odoo 20 breakages: `ir.access` replacing `ir.model.access`/`ir.rule`, missing Python packages, `registry.clear_cache`, `mail.tracking.value` and bare tracebacks. Rules were added for them, so this set is also partly tuning. The scores are in [evals/GATE_LOGS_20.md](evals/GATE_LOGS_20.md).

## GitHub Action

Read an Odoo log in CI, for example the output of your module tests. The action installs the tool,
prints the problems in the job log, adds a table (level, count, module, title; top 15) to the job
summary, uploads the HTML report, and fails the job when problems are found.

Copy this into `.github/workflows/odoo-log.yml` (the log must exist on the runner, for example from an
earlier step):

```yaml
name: Odoo log doctor

on:
  pull_request:

permissions:
  contents: read

jobs:
  logs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      # ... a step here that runs your Odoo tests and writes odoo.log ...

      - uses: dhirennarola/odoo-log-doctor/action@main
        with:
          log: odoo.log
          level: ERROR            # or WARNING
```

Inputs: `log` (path to the log, required), `level` (`ERROR` or `WARNING`, default `ERROR`),
`python-version` (default `3.12`). See [.github/workflows/example.yml](.github/workflows/example.yml).

## Need help with the findings?

Rescuing broken Odoo upgrades and failing ERP projects is what I do. [Book a call](https://dhirennarola.com/contact?ref=odoo-log-doctor).

## License

MIT
