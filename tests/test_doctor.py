from __future__ import annotations

import gzip
import json

import pytest

from odoo_log_doctor import diagnose_text
from odoo_log_doctor.cli import main
from odoo_log_doctor.explain import explain, mask
from odoo_log_doctor.parser import parse_lines
from odoo_log_doctor.report import to_html, to_json, to_text
from odoo_log_doctor.rules import RULES, match

HEAD = "2026-11-29 10:00:0{s},123 4242 {lvl} shopdb {logger}: {msg}"


def line(msg: str, lvl: str = "ERROR", logger: str = "odoo.http", s: int = 1) -> str:
    return HEAD.format(s=s, lvl=lvl, logger=logger, msg=msg)


def tb(*frames: str, exc: str) -> list[str]:
    out = ["Traceback (most recent call last):"]
    for path in frames:
        out += [f'  File "{path}", line 10, in do_it', "    something()"]
    return [*out, exc]


CUSTOM = "/opt/custom/acme_sale/models/sale_order.py"
CORE = "/opt/odoo/odoo/orm/models.py"

LOG = "\n".join(
    [
        line("Odoo version 19.0", lvl="INFO", logger="odoo"),
        line("Exception during request handling.", s=1),
        *tb(CUSTOM, CORE, exc="AttributeError: 'res.users' object has no attribute 'groups_id'"),
        line("Exception during request handling.", s=2),
        *tb(CUSTOM, CORE, exc="AttributeError: 'res.users' object has no attribute 'groups_id'"),
        line("Exception during request handling.", s=3),
        *tb(CUSTOM, exc="AttributeError: 'res.users' object has no attribute 'name_get'"),
        line("The model acme.thing has no _description", lvl="WARNING", logger="odoo.registry"),
        line(
            "Model attribute '_sql_constraints' is no longer supported, please define models.Constraint on the model.",
            lvl="WARNING",
            logger="odoo.registry",
        ),
        line(
            "bad query: b'INSERT INTO x' ERROR: duplicate key value violates unique constraint \"x_uniq\"",
            logger="odoo.sql_db",
        ),
        line("something strange happened in acme", logger="odoo.addons.acme_sale.models.x"),
    ]
)


def test_parse_entries_and_traceback():
    entries = list(parse_lines(LOG.splitlines()))
    assert len(entries) == 8
    first = entries[1]
    assert first.level == "ERROR" and first.db == "shopdb" and first.logger == "odoo.http"
    assert first.exception == ("AttributeError", "'res.users' object has no attribute 'groups_id'")
    assert [f.path for f in first.frames] == [CUSTOM, CORE]


def test_groups_repeats_and_keeps_different_errors_apart():
    problems = diagnose_text(LOG)
    groups = [p for p in problems if "groups_id" in p.summary]
    assert len(groups) == 1 and groups[0].count == 2
    assert groups[0].rule.id == "UPG-GROUPS-ID"
    assert groups[0].module == "acme_sale"
    assert any(p.rule and p.rule.id == "UPG-NAME-GET" for p in problems)


def test_ranking_and_levels():
    problems = diagnose_text(LOG)
    assert problems[0].level == "ERROR" and problems[0].count == 2
    assert problems[-1].level == "WARNING"
    assert all(p.level != "WARNING" for p in diagnose_text(LOG, min_level="ERROR"))


def test_warnings_and_db_rules():
    ids = {p.rule.id for p in diagnose_text(LOG) if p.rule}
    assert {"CODE-NO-DESCRIPTION", "UPG-SQL-CONSTRAINTS", "DB-UNIQUE"} <= ids


def test_unknown_problem_has_module_from_logger():
    unknown = [p for p in diagnose_text(LOG) if p.rule is None]
    assert len(unknown) == 1 and unknown[0].module == "acme_sale"


@pytest.mark.parametrize(
    ("text", "rule"),
    [
        (
            "odoo.tools.convert.ParseError: Element '<xpath expr=\"//field[@name='x']\">' cannot be located in parent view",
            "VIEW-XPATH",
        ),
        ("ValueError: Invalid field 'mobile' in 'res.partner'", "UPG-PARTNER-MOBILE"),
        ("ValueError: Wrong value for ir.module.module.license: 'MIT'", "MANIFEST-LICENSE"),
        (
            'UserError: You try to install module "a" that depends on module "b". But the latter module is not available',
            "DEP-MISSING",
        ),
        ("psycopg2.errors.SerializationFailure: could not serialize access due to concurrent update", "DB-SERIALIZE"),
        ("Thread <x> virtual real time limit (121/120s) reached.", "SRV-TIMEOUT"),
        ("OSError: [Errno 48] Address already in use", "SRV-PORT"),
        ("ModuleNotFoundError: No module named 'pandas'", "CODE-IMPORT"),
        ('Since 17.0, the "attrs" and "states" attributes are no longer used.', "UPG-ATTRS"),
        ("The model x has no access rules, consider adding one.", "SEC-NO-ACCESS-RULES"),
        ("FAILED: [1/4] Tour my_tour → Step Open", "TEST-TOUR"),
        ('FATAL:  database "prod" does not exist', "DB-MISSING"),
    ],
)
def test_rule_examples(text, rule):
    found = match(text)
    assert found is not None and found.id == rule


def test_rule_ids_are_unique():
    ids = [r.id for r in RULES]
    assert len(ids) == len(set(ids))


def test_core_and_library_frames_are_not_blamed():
    log = "\n".join(
        [
            line("boom"),
            *tb(
                "/venv/lib/python3.12/site-packages/lxml/x.py",
                "src/lxml/parser.pxi",
                CORE,
                exc="lxml.etree.XMLSyntaxError: bad",
            ),
        ]
    )
    (problem,) = diagnose_text(log)
    assert problem.module is None and problem.rule.id == "XML-PARSE"


def test_reports_render_and_escape():
    problems = diagnose_text(LOG + "\n" + line("<script>alert(1)</script>"))
    text = to_text(problems, "odoo.log")
    assert "groups_id was renamed" in text and "x2" in text
    data = json.loads(to_json(problems, "odoo.log"))
    assert data["problems"][0]["rule"] == "UPG-GROUPS-ID"
    html = to_html(problems, "<b>odoo.log</b>")
    assert "<script>alert" not in html and "<b>odoo.log" not in html and "acme_sale" in html


def test_cli(tmp_path, capsys):
    plain = tmp_path / "odoo.log"
    plain.write_text(LOG)
    packed = tmp_path / "odoo.log.gz"
    with gzip.open(packed, "wt") as handle:
        handle.write(LOG)
    clean = tmp_path / "clean.log"
    clean.write_text(line("all good", lvl="INFO"))
    assert main([str(plain)]) == 1
    assert main([str(packed), "--format", "json"]) == 1
    assert main([str(clean)]) == 0
    out = tmp_path / "r.html"
    assert main([str(plain), "--format", "html", "-o", str(out)]) == 1 and "Odoo log report" in out.read_text()
    assert main([str(tmp_path / "missing.log")]) == 2
    capsys.readouterr()


def test_mask_hides_personal_data():
    text = "user bob@example.com from 10.1.2.3 password=hunter2 key sk-abcdefghijklmnop card 4111111111111111"
    masked = mask(text)
    for secret in ("bob@example.com", "10.1.2.3", "hunter2", "sk-abcdefghijklmnop", "4111111111111111"):
        assert secret not in masked


def test_explain_masks_and_calls_server(monkeypatch):
    problem = next(p for p in diagnose_text(LOG) if p.rule is None)
    problem.sample += "\ncontact bob@example.com"
    sent = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": "Check acme_sale."}}]}).encode()

    def fake(request, timeout):
        sent["body"] = json.loads(request.data)
        return Response()

    monkeypatch.setattr("urllib.request.urlopen", fake)
    assert explain(problem) == "Check acme_sale."
    assert "bob@example.com" not in sent["body"]["messages"][1]["content"]
    assert sent["body"]["reasoning_effort"] == "none"


def test_explain_unreachable():
    problem = diagnose_text(LOG)[0]
    with pytest.raises(RuntimeError, match="Could not reach"):
        explain(problem, base_url="http://127.0.0.1:9", timeout=2)


def test_odoo_root_found_from_traceback_for_any_install_folder():
    log = "\n".join(
        [
            line("boom"),
            *tb(
                "/srv/custom/acme_budget/models/budget.py",
                "/opt/odoo19/addons/mail/models/mail_activity.py",
                "/opt/odoo19/odoo/orm/models.py",
                "/opt/odoo19/addons/mail/models/mail_thread.py",
                exc="AttributeError: 'acme.budget' object has no attribute 'message_notify'",
            ),
        ]
    )
    (problem,) = diagnose_text(log)
    assert problem.module == "acme_budget"


def test_odoo20_access_model_and_external_dependency():
    assert match("KeyError: 'ir.model.access'").id == "UPG-IR-ACCESS"
    text = 'odoo.exceptions.UserError: Unable to install module "auto_backup" because an external dependency is not met: paramiko<4.0.0'
    assert match(text).id == "DEP-EXTERNAL"
    (problem,) = diagnose_text("\n".join([line("Failed to init"), *tb(CORE, exc=text)]))
    assert problem.module == "auto_backup"


def test_bare_traceback_without_log_header():
    text = "\n".join(
        [
            "Traceback (most recent call last):",
            '  File "/opt/odoo/odoo/sql_db.py", line 693, in borrow',
            "    result = psycopg2.connect(",
            'psycopg2.OperationalError: connection failed: FATAL:  role "odoo" does not exist',
        ]
    )
    (problem,) = diagnose_text(text)
    assert problem.level == "CRITICAL" and problem.rule.id == "DB-AUTH"


def test_review_loading_errors_are_kept():
    log = line(
        "Some modules are not loaded, some dependencies or manifest may be missing: ['x']",
        logger="odoo.modules.loading",
    )
    assert len(diagnose_text(log)) == 1
    assert diagnose_text(line("Transient module states were reset", lvl="WARNING", logger="odoo.modules.loading")) == []


def test_review_info_with_exc_info_is_not_critical():
    log = "\n".join([line("retrying after failure", lvl="INFO"), *tb(CUSTOM, exc="ValueError: boom")])
    assert diagnose_text(log) == []


def test_review_grouping_normalises_ids_and_keys_but_splits_modules():
    log = "\n".join(
        [
            line("x"),
            *tb(CUSTOM, exc="UserError: Order 'S00042' is locked"),
            line("x"),
            *tb(CUSTOM, exc="UserError: Order 'S00043' is locked"),
            line("x"),
            *tb(
                CUSTOM,
                exc='UniqueViolation: duplicate key value violates unique constraint "u" '
                "DETAIL:  Key (email)=(a@x.com) already exists.",
            ),
            line("x"),
            *tb(
                CUSTOM,
                exc='UniqueViolation: duplicate key value violates unique constraint "u" '
                "DETAIL:  Key (email)=(b@x.com) already exists.",
            ),
            line("x"),
            *tb("/opt/custom/other_mod/models/a.py", exc="UserError: Order 'S00042' is locked"),
        ]
    )
    counts = sorted(p.count for p in diagnose_text(log))
    assert counts == [1, 2, 2]


def test_review_chained_traceback_uses_final_error():
    log = "\n".join(
        [
            line("boom"),
            *tb(CUSTOM, exc="KeyError: 'foo'"),
            "",
            "During handling of the above exception, another exception occurred:",
            "",
            *tb(CUSTOM, exc='psycopg2.errors.UndefinedColumn: column "x" does not exist'),
        ]
    )
    (problem,) = diagnose_text(log)
    assert problem.summary.startswith("UndefinedColumn")


def test_review_custom_addons_inside_odoo_root():
    log = "\n".join(
        [line("boom"), *tb("/opt/odoo/custom/my_mod/models/a.py", "/opt/odoo/odoo/orm/models.py", exc="ValueError: x")]
    )
    assert diagnose_text(log)[0].module == "my_mod"


def test_review_rule_precision():
    assert match("AttributeError: 'NoneType' object has no attribute 'id'").id != "UPG-NO-ATTRIBUTE"
    assert match("odoo.exceptions.UserError: This payment method is deprecated").id == "CODE-USERERROR"
    assert match("TypeError: Cannot read properties of undefined (reading 'x')").id == "JS-ERROR"
    assert match("message\nKeyboardInterrupt").id == "SRV-INTERRUPT"
    assert match("ERROR: setUpClass (x.Test)\nAssertionError: 1 != 2").id == "TEST-SETUP"


def test_review_mask_more_secrets():
    text = (
        'Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abc client_secret": "abcdEFGH12345678" '
        "password = 'my secret pass' session_id=deadbeefcafe postgresql://odoo:Pa55w0rd@db:5432/x "
        "2001:db8::ff00:42:8329 Key (name)=(Acme Trading LLC) AKIAABCDEFGHIJKLMNOP /home/alice/odoo "
        "BE71096123456769 +32 470 12 34 56"
    )
    masked = mask(text)
    for secret in (
        "eyJhbGci",
        "abcdEFGH12345678",
        "my secret pass",
        "deadbeefcafe",
        "Pa55w0rd",
        "2001:db8",
        "Acme Trading",
        "AKIAABCDEFGHIJKLMNOP",
        "alice",
        "BE71096123456769",
        "470 12 34",
    ):
        assert secret not in masked, secret
