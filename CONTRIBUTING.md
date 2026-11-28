# Contributing

1. `pip install -e ".[test]"`
2. Add a rule to `src/odoo_log_doctor/rules.py` with a real log line as a test case in `tests/test_doctor.py`.
3. Check any Odoo fact (renames, removals) in the Odoo source of that version.
4. Run `ruff check . && ruff format --check . && mypy && pytest`.
