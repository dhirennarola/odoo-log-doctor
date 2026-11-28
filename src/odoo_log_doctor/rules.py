"""Known Odoo log problems: what they mean and how to fix them.

Each rule is a regex on the entry text (log message + traceback). The first matching
rule wins, so put specific rules before general ones. Facts about renames were checked
in the Odoo 19 source.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    pattern: re.Pattern[str]
    title: str
    cause: str
    fix: str
    category: str  # upgrade, code, data, security, config, performance, test, server


def _r(id: str, pattern: str, title: str, cause: str, fix: str, category: str) -> Rule:
    return Rule(id, re.compile(pattern, re.S | re.I | re.M), title, cause, fix, category)


RULES: list[Rule] = [
    # --- Upgrade to Odoo 18/19: renamed or removed APIs -------------------------------------
    _r(
        "UPG-GROUPS-ID",
        r"has no attribute 'groups_id'|Invalid field 'groups_id'|groups_id.{0,40}(not exist|unknown)",
        "res.users.groups_id was renamed",
        "Since Odoo 19 the user's groups field is `group_ids` (and `all_group_ids` for implied groups).",
        "Replace `groups_id` with `group_ids` in Python, XML views, domains and data files.",
        "upgrade",
    ),
    _r(
        "UPG-GROUP-USERS",
        r"'res\.groups' object has no attribute 'users'|Invalid field 'users' on model 'res\.groups'",
        "res.groups.users was renamed",
        "Since Odoo 19 the users of a group are `user_ids` (and `all_user_ids` including implied groups).",
        "Replace `group.users` with `group.user_ids` (or `all_user_ids`).",
        "upgrade",
    ),
    _r(
        "UPG-GROUP-CATEGORY",
        r"model=\"res\.groups\".{0,400}category_id|Invalid field 'category_id' on model 'res\.groups'",
        "res.groups.category_id was replaced by privileges",
        "Odoo 19 groups belong to a `res.groups.privilege` (field `privilege_id`), not directly to a module category.",
        "Create a `res.groups.privilege` record with `category_id`, then set `privilege_id` on the group.",
        "upgrade",
    ),
    _r(
        "UPG-REGISTRY-CACHE",
        r"'Registry' object has no attribute '(clear_cache|clear_all_caches)'",
        "registry.clear_cache() was removed",
        "Odoo 20 removed `Registry.clear_cache()` and `clear_all_caches()`.",
        "Use `self.env.transaction.invalidate_ormcache()` (see odoo/orm/environments.py).",
        "upgrade",
    ),
    _r(
        "UPG-ATTACHMENT-DATAS",
        r"'ir\.attachment' object has no attribute 'datas'|Invalid field 'datas' on model 'ir\.attachment'",
        "ir.attachment.datas was removed",
        "Odoo 20 removed the `datas` field of `ir.attachment` (only `raw` and `db_datas` are left).",
        "Read and write `raw`. Reading gives a `BinaryValue`: its bytes are in `.content`.",
        "upgrade",
    ),
    _r(
        "UPG-CREATE-COLUMN-TYPE",
        r'type "(boolean|integer|varchar|text|numeric|date|timestamp|jsonb|int4|float8)" does not exist',
        "create_column got a plain string type",
        "Odoo 20's `odoo.tools.sql.create_column` quotes a plain string type as a name, so PostgreSQL looks for "
        'a type called "boolean" (with quotes) and fails. This usually comes from a pre_init or migration hook.',
        'Pass the type as SQL: `create_column(cr, table, column, SQL("boolean"))`.',
        "upgrade",
    ),
    _r(
        "UPG-TABLE-SQL",
        r"Model [\w.]+ has no table",
        "An SQL view model has no table",
        "Odoo found a model without a table. Since Odoo 20, models built on an SQL query (`_auto = False`) must "
        "override `_table_sql`; the old `_table_query` property is no longer read.",
        'Rename `_table_query` to `_table_sql` (keep @property) and return `SQL("(%s)", query)`. On older '
        "versions, check the model's `init()` creates its view.",
        "upgrade",
    ),
    _r(
        "UPG-USER-WRITEABLE",
        r"SELF_(READABLE|WRITEABLE)_FIELDS",
        "res.users SELF_*_FIELDS were removed",
        "Odoo 20 removed `SELF_READABLE_FIELDS` and `SELF_WRITEABLE_FIELDS` on res.users; an override that calls "
        "super() fails, and users cannot change their own preference.",
        "Delete the property and add `user_writeable=True` to the field.",
        "upgrade",
    ),
    _r(
        "UPG-TRACKING-HOOKS",
        r"has no attribute '(_track_subtype|_track_template|_track_get_default_log_message|_track_set_author|_message_track)'",
        "Mail tracking hooks were renamed",
        "Odoo 20 rewrote mail tracking: `_track_subtype`, `_track_template`, `_track_get_default_log_message` and "
        "`_track_set_author` no longer exist, so an override that calls super() fails.",
        "Use `_track_log_get_default_subtype(track_init_values)` (returns a subtype record), "
        "`_track_template_parameters(tracked_fields)`, `_track_log_get_default_body(track_init_values)` and "
        "`_track_set_log_author(author)` (see addons/mail/models/mail_thread.py).",
        "upgrade",
    ),
    _r(
        "UPG-FIELDS-20",
        r"(has no attribute|Invalid field|Field) '?(acc_number|acc_holder_name|sanitized_acc_number|holiday_status_id|"
        r"bank_acc_number|require_payment|company_type|product_uom)'?|Model 'res\.(bank|leave\.type)' does not exist|"
        r"KeyError: '(res\.bank|hr\.leave\.type)'",
        "A field or model renamed in Odoo 20",
        "Odoo 20 renamed or removed these: res.bank is gone (bank details are on res.partner.bank); "
        "acc_number -> account_number, acc_holder_name -> holder_name; hr.leave.type is gone (hr.work.entry.type, "
        "holiday_status_id -> work_entry_type_id); journal bank_acc_number -> bank_account_number; "
        "stock.move product_uom -> uom_id; res.partner company_type is gone (is_company is computed); "
        "sale.order require_payment is gone.",
        "Use the new name in Python, views and data files, and move stored values in a migration script.",
        "upgrade",
    ),
    _r(
        "UPG-IMAGE-BYTES",
        r"UnidentifiedImageError: cannot identify image file",
        "An image could not be read",
        "PIL got bytes that are not an image. After an upgrade to Odoo 20 this is usually base64 decoding of a "
        "binary field: fields now hold a `BinaryValue`, so `base64.b64decode(record.image)` gives garbage.",
        "Read the bytes with `record.field.content`. On older versions, check the field really holds an image.",
        "upgrade",
    ),
    _r(
        "TEST-JS-FAILED",
        r"\[HOOT\] Test .{1,300} failed|Error received after termination: Some tests failed",
        "JavaScript unit tests failed",
        "One or more hoot (JS unit) tests failed in the browser. The lines before this one in the log name the "
        "test and show the failed assertion (Expected / Received).",
        "Open the failed-tests link from the log with `debugTest=true`, or run `/web/tests?filter=<module>` in a "
        "browser, and fix the test or the code it checks.",
        "test",
    ),
    _r(
        "UPG-BINARY-VALUE",
        r"use BinaryValue instead of (bytes|bytearray|memoryview)",
        "Binary fields no longer take base64 bytes",
        "Since Odoo 20, binary fields hold a `BinaryValue`. Writing bytes is refused (except on "
        "`ir.attachment.raw`), and reading a field gives the object, not a base64 string.",
        "Write raw bytes to `raw` (attachments) or pass a base64 `str` (`.decode()` the b64encode result). "
        "When reading, use `record.field.content` for the bytes or `.to_base64()` instead of b64decode.",
        "upgrade",
    ),
    _r(
        "UPG-ENV-ISSMALL",
        r'"env\.isSmall" was removed',
        "env.isSmall was removed",
        "Odoo 20 removed `env.isSmall` when the ui service became UIPlugin.",
        'Use `useService("ui").isSmall` in a component, or `env.services.ui.isSmall` with a plain env.',
        "upgrade",
    ),
    _r(
        "UPG-TRACKING-VALUE",
        r"Model 'mail\.tracking\.value' does not exist",
        "mail.tracking.value was removed",
        "Odoo 20 no longer has the `mail.tracking.value` model; field tracking is stored differently.",
        "Remove the `_inherit = 'mail.tracking.value'` class and port the logic to the 20 tracking code "
        "(see mail/models/mail_track_mixin.py and mail_message.py).",
        "upgrade",
    ),
    _r(
        "UPG-MODEL-REMOVED",
        r"Model '[\w.]+' does not exist in registry",
        "Module extends a model that no longer exists",
        "A class uses `_inherit` on a model that was renamed or removed in this Odoo version, or its module is not "
        "in `depends`.",
        "Search the target Odoo source for the model; add the right module to `depends` or port to the new model.",
        "upgrade",
    ),
    _r(
        "UPG-OWL",
        r"OwlError: ",
        "Front-end component crashed (Owl)",
        "An Owl component or template failed in the browser. After an upgrade this is usually an API change in the "
        "web client, for example Owl 3 in Odoo 20 (refs, props, t-call and component patches changed).",
        "Compare the component with how the target version's own components do it (in Odoo 20, refs are "
        '`name = signal.ref()` with `t-ref="this.name"`, and template names need `this.`), then fix the '
        "ref or prop named in the error. Never run upgrade tools on the live code.",
        "upgrade",
    ),
    _r(
        "UPG-IR-ACCESS",
        r"KeyError: '(ir\.model\.access|ir\.rule)'|model '?(ir\.model\.access|ir\.rule)'? (does not exist|not found)",
        "ir.model.access / ir.rule were replaced by ir.access",
        "Odoo 20 has one access model, `ir.access`. Loading `security/ir.model.access.csv` or `ir.rule` records "
        "fails, so the module cannot install.",
        "Rename the file to `security/ir.access.csv` with columns `id,name,model_id,group_id/id,operation,domain` "
        "(operation is a subset of 'crud', e.g. 'r' or 'cru'), and turn record rules into ir.access rows with a domain.",
        "upgrade",
    ),
    _r(
        "UPG-SQL-CONSTRAINTS",
        r"'_sql_constraints' is no longer supported",
        "_sql_constraints is ignored in Odoo 19",
        "Odoo 19 no longer reads `_sql_constraints`, so your unique/check constraints are silently not created.",
        "Define each one as `_name_uniq = models.Constraint('UNIQUE(name)', 'message')` on the model.",
        "upgrade",
    ),
    _r(
        "UPG-NAME-GET",
        r"has no attribute 'name_get'|name_get.{0,40}(deprecated|removed)",
        "name_get() was removed",
        "Odoo 17+ uses the computed `display_name` field instead of `name_get()`.",
        "Override `_compute_display_name` and read `record.display_name`.",
        "upgrade",
    ),
    _r(
        "UPG-ATTRS",
        r"\"attrs\" and \"states\" attributes are no longer used|attrs.{0,30}no longer used",
        "attrs/states in views are gone",
        "Since Odoo 17, view modifiers are plain Python expressions on `invisible`, `readonly`, `required`.",
        "Rewrite `attrs=\"{'invisible': [('state','=','done')]}\"` as `invisible=\"state == 'done'\"`.",
        "upgrade",
    ),
    _r(
        "UPG-TREE-LIST",
        r"Invalid view type: 'tree'|view_mode.{0,20}tree",
        "'tree' views are now 'list'",
        "Odoo 18 renamed the tree view type to `list`.",
        "Use `<list>` instead of `<tree>` and `view_mode='list,form'` in actions.",
        "upgrade",
    ),
    _r(
        "UPG-READ-GROUP",
        r"read_group.{0,60}deprecated",
        "read_group() is deprecated",
        "Odoo 19 deprecates `read_group` in favour of `_read_group` / `formatted_read_group`.",
        "Use `_read_group(domain, groupby, aggregates)` in Python code.",
        "upgrade",
    ),
    _r(
        "CODE-EMPTY-VALUE",
        r"AttributeError: '(?:NoneType|bool)' object has no attribute",
        "A value was empty",
        "The code used a field or record that was empty (None or False), for example a Many2one with no value "
        "or a search that found nothing.",
        "Check the value before using it (`if record.partner_id:`), or make sure the data is set.",
        "code",
    ),
    _r(
        "UPG-NO-ATTRIBUTE",
        r"AttributeError: ('(?!NoneType'|bool')[\w.]+' object|module '[\w.]+') has no attribute '\w+'",
        "Method or field no longer exists",
        "The code calls a field or method that is not on this model. Often it was renamed in a newer Odoo "
        "version, or the model is missing an `_inherit` (for example `mail.thread`).",
        "Look up the model in the target Odoo version's source and use the new name, or add the missing `_inherit`.",
        "upgrade",
    ),
    _r(
        "UPG-PARTNER-MOBILE",
        r"Invalid field '?mobile'? (?:on|in) (?:model )?'?res\.partner",
        "res.partner.mobile no longer exists",
        "Odoo 19 has no `mobile` field on contacts; there is one `phone` field.",
        "Use `phone` instead of `mobile` in code, views, imports and domains (move old mobile numbers into phone).",
        "upgrade",
    ),
    _r(
        "MANIFEST-LICENSE",
        r"Wrong value for ir\.module\.module\.license",
        "Manifest licence is not one Odoo accepts",
        "Odoo only accepts: GPL-2, GPL-3, AGPL-3, LGPL-3, OEEL-1, OPL-1, 'Other OSI approved licence' or "
        "'Other proprietary'. Values like 'MIT' stop the module from loading.",
        "For MIT or Apache code use `'license': 'Other OSI approved licence'` in `__manifest__.py`.",
        "code",
    ),
    _r(
        "UPG-INVALID-FIELD",
        r"Invalid field '?\w+'? (?:on|in) (?:model )?'?[\w.]+'?|Field \"?\w+\"? does not exist in model",
        "View or data uses a field that does not exist",
        "A view, domain or data file refers to a field that is not on the model (renamed, removed, or its module "
        "is not a dependency).",
        "Fix the field name, or add the module that defines it to `depends` in the manifest.",
        "upgrade",
    ),
    _r(
        "VIEW-XPATH",
        r"Element '.{0,200}' cannot be located in parent view",
        "View inheritance xpath no longer matches",
        "The parent view changed (often after an upgrade), so the xpath in your inherited view finds nothing.",
        "Open the parent view in the target version and update the xpath to an element that still exists.",
        "upgrade",
    ),
    _r(
        "DATA-XMLID",
        r"No matching record found for external id '[^']*' in field|External ID not found in the system",
        "Data file points to a record that does not exist",
        "A CSV or XML data file refers to an external id (group, model, menu...) that is not defined, "
        "or the module that defines it is not in `depends`.",
        "Use the full id `module.xml_id` (e.g. `base.group_user`, `model_library_book`) and add its module to `depends`.",
        "code",
    ),
    _r(
        "XML-PARSE",
        r"odoo\.tools\.convert\.ParseError|lxml\.etree\.XMLSyntaxError|XMLSyntaxError",
        "XML data or view file could not be loaded",
        "A view or data file has invalid XML, a bad reference, or a field the model does not accept.",
        "Open the file and line named in the error; check tags are closed and every `ref` exists.",
        "code",
    ),
    # --- Data and database --------------------------------------------------------------------
    _r(
        "DB-UNIQUE",
        r"UniqueViolation|duplicate key value violates unique constraint",
        "Duplicate value blocked by a unique constraint",
        "A record was created with a value that must be unique (code, name, reference) and already exists.",
        "Find the existing record with that value; make the code generate unique values or merge duplicates.",
        "data",
    ),
    _r(
        "DB-NOT-NULL",
        r"NotNullViolation|null value in column .{0,80}violates not-null",
        "Required column left empty",
        "A record was saved without a value for a required database column.",
        "Set a default or fill the field before create/write; check imports for empty columns.",
        "data",
    ),
    _r(
        "DB-FK",
        r"ForeignKeyViolation|violates foreign key constraint",
        "Linked record missing or still in use",
        "A record points to another record that does not exist, or you tried to delete a record still in use.",
        "Archive instead of delete, or fix the link to a record that exists.",
        "data",
    ),
    _r(
        "DB-SERIALIZE",
        r"could not serialize access|SerializationFailure|concurrent update",
        "Two jobs changed the same rows at once",
        "Concurrent transactions touched the same records (common with crons and busy users). Odoo retries a few "
        "times, then fails.",
        "Spread out heavy crons, keep transactions short, avoid writing the same record from many workers.",
        "performance",
    ),
    _r(
        "DB-READONLY",
        r"ReadOnlySqlTransaction|cannot execute \w+ in a read-only transaction|read/write test cursor from a readonly one",
        "Write attempted in a read-only transaction",
        "Code wrote to the database during a request or job that Odoo runs read-only (for example a route with "
        "`readonly=True`, or a read-only replica).",
        "Do the write in a separate request or cursor, or remove `readonly=True` from that route.",
        "data",
    ),
    _r(
        "DATA-FILE-MISSING",
        r"FileNotFoundError: .{0,40}No such file or directory: '[^']+\.(?:xml|csv)'",
        "Manifest lists a file that does not exist",
        "A file in the manifest's `data` or `demo` list is missing or misspelt.",
        "Fix the path in `__manifest__.py`, or add the file.",
        "code",
    ),
    _r(
        "DB-BAD-QUERY",
        r"^bad query:",
        "SQL query failed",
        "Raw SQL or an ORM call produced a query PostgreSQL rejected; the next error lines say why.",
        "Read the PostgreSQL error after this line; check raw SQL, column names and types.",
        "data",
    ),
    _r(
        "DB-MISSING",
        r'database "[^"]+" does not exist|FATAL:\s+database',
        "Database not found",
        "Odoo was started for a database that does not exist on this PostgreSQL server.",
        "Check `db_name` / `--database` and the PostgreSQL host in the config.",
        "config",
    ),
    _r(
        "DB-AUTH",
        r"password authentication failed|role \"[^\"]+\" does not exist",
        "Odoo cannot log in to PostgreSQL",
        "The database user or password in the Odoo config is wrong.",
        "Fix `db_user` / `db_password` in the config, or create the PostgreSQL role.",
        "config",
    ),
    # --- Security -----------------------------------------------------------------------------
    _r(
        "SEC-ACCESS",
        r"odoo\.exceptions\.AccessError|You are not allowed to (access|modify|create|delete)",
        "User lacks access rights",
        "The user (or a scheduled job) tried to read or change records that their groups or record rules do not allow.",
        "Add the right group to the user, or fix `ir.model.access.csv` / record rules. Use `sudo()` only with a reason.",
        "security",
    ),
    _r(
        "SEC-NO-ACCESS-RULES",
        r"has no access rules, consider adding one",
        "New model has no access rights",
        "A model has no line in `ir.model.access.csv`, so only the superuser can use it.",
        "Add access lines in `security/ir.model.access.csv` for the right groups.",
        "security",
    ),
    _r(
        "SEC-FAILED-READ",
        r"Failed to read field [\w.]+",
        "A field could not be read for this user",
        "A form or API call read a field the user may not access (often a field added by another app).",
        "Check the field's `groups` and the user's groups; hide the field for users who should not see it.",
        "security",
    ),
    # --- Code quality warnings ----------------------------------------------------------------
    _r(
        "TEST-SETUP",
        r"ERROR: setUpClass|setUpClass.{0,40}Error",
        "Test set-up failed",
        "The shared set-up of a test class crashed, so none of its tests ran.",
        "Fix the error in `setUpClass` first; often missing demo data or a renamed field.",
        "test",
    ),
    _r(
        "JS-ERROR",
        r"TypeError: (?:Cannot read propert|Cannot set propert|[\w.$]+ is not a function|[\w.$]+ is undefined)"
        r"|ReferenceError: \w+ is not defined",
        "JavaScript error in the browser",
        "Front-end code used something that does not exist, often a component, service or prop that changed in "
        "the new version.",
        "Open the page with ?debug=assets, read the stack trace in the browser console and fix the named file.",
        "code",
    ),
    _r(
        "CODE-NO-DESCRIPTION",
        r"The model [\w.]+ has no _description",
        "Model has no _description",
        "Every model should set `_description`; Odoo warns on each start-up.",
        "Add `_description = 'Readable name'` to the model class.",
        "code",
    ),
    _r(
        "CODE-MANIFEST-KEY",
        r"Missing `(license|author)` key in manifest",
        "Manifest is missing license or author",
        "Odoo falls back to LGPL-3 / empty author and warns on every start.",
        "Add `'license': 'LGPL-3'` (or your licence) and `'author'` to `__manifest__.py`.",
        "code",
    ),
    _r(
        "CODE-TRANSLATE",
        r"no translation language detected, skipping translation",
        "Translation called without a language",
        "`_()` was called where Odoo cannot find the user's language (often at import time or in a class body).",
        "Call `_()` inside methods, or use `self.env._()` in Odoo 18+.",
        "code",
    ),
    _r(
        "CODE-DEPRECATED",
        r"DeprecationWarning|deprecated since|is deprecated(?:,| and| since| in favou?r| use)",
        "Deprecated API used",
        "The code uses something that still works but will be removed in a later Odoo version.",
        "Follow the replacement named in the warning now, before the next upgrade.",
        "upgrade",
    ),
    _r(
        "CODE-FIELD-PARAM",
        r"Field [\w.]+: unknown parameter '\w+'",
        "Field defined with an unknown parameter",
        "A field definition uses an argument this Odoo version does not know (renamed or removed).",
        "Remove or rename the parameter (for example `track_visibility` became `tracking`).",
        "upgrade",
    ),
    _r(
        "CODE-SAME-LABEL",
        r"Two fields \([\w, ]+\) of [\w.]+\(\) have the same label",
        "Two fields share a label",
        "Users cannot tell the fields apart in filters and exports.",
        "Give each field its own `string`.",
        "code",
    ),
    _r(
        "DEP-EXTERNAL",
        r"external dependency is not met: [\w.\-<>=!~ ]+",
        "Python package missing or wrong version",
        "The module's manifest lists an `external_dependencies` Python package that is not installed in Odoo's "
        "environment, or not in the required version range.",
        "Install it in the same virtualenv, e.g. `pip install 'paramiko<4'`, then install the module again.",
        "config",
    ),
    _r(
        "DEP-MISSING",
        r"depends on module \"?[\w]+\"?\.?\s*But the latter module is not available|"
        r"that depends on module .{0,60}not available",
        "A required module is missing",
        "The module lists a dependency in its manifest that is not in the addons path.",
        "Add the folder of the missing module to `addons_path`, or remove it from `depends` if it is not needed.",
        "config",
    ),
    _r(
        "CODE-USERERROR",
        r"odoo\.exceptions\.(UserError|ValidationError)",
        "Business rule stopped the action",
        "Odoo or a custom module refused the action with a message meant for the user.",
        "Read the message: it usually says which value to fix. If it appears in a cron or test, the data set-up is wrong.",
        "data",
    ),
    _r(
        "CODE-KEYERROR",
        r"\bKeyError: ",
        "Missing key (model, field or dictionary entry)",
        "Code looked up a model, field or dict key that does not exist; for `env['x']` the module that defines "
        "the model is probably not installed or not in `depends`.",
        "Check the key in the error; add the missing module to `depends`, or guard the lookup.",
        "code",
    ),
    _r(
        "CODE-IMPORT",
        r"ModuleNotFoundError|ImportError|No module named",
        "Python library missing",
        "A module imports a Python package that is not installed in Odoo's environment.",
        "Install it in the same virtualenv (`pip install <package>`) and list it in `external_dependencies`.",
        "config",
    ),
    _r(
        "CODE-NAME",
        r"\bNameError: ",
        "Name not defined",
        "The code uses a variable, function or import that does not exist (typo or missing import).",
        "Fix the name or add the missing import.",
        "code",
    ),
    _r(
        "CODE-TYPE-VALUE",
        r"\b(TypeError|ValueError): ",
        "Wrong type or value passed",
        "A function got an argument of the wrong type or an invalid value (often a changed method signature after "
        "an upgrade).",
        "Compare the call with the method signature in the target Odoo version.",
        "code",
    ),
    # --- Server and performance ---------------------------------------------------------------
    _r(
        "SRV-LOAD-MODULE",
        r"Couldn't load module \w+",
        "A module failed to import",
        "Python raised an error while importing the module's code; the real error is in the lines just before.",
        "Fix the first error above (often a renamed field type or import), then restart.",
        "server",
    ),
    _r(
        "SRV-INTERRUPT",
        r"^KeyboardInterrupt|KeyboardInterrupt:\s*$",
        "Odoo was stopped while working",
        "The process was interrupted (Ctrl+C, a service stop, or a wrapper timeout) before it finished.",
        "Check what stopped it; if a test or upgrade was killed by a timeout, run it again with more time.",
        "server",
    ),
    _r(
        "CODE-NO-TABLE",
        r"Model [\w.]+ has no table",
        "Model has no database table",
        "A model with `_auto = False` (a SQL view) did not create its view, often because `init()` failed or the "
        "view's SQL uses a column that changed in the new version.",
        "Check the model's `init()` / SQL view query against the target version's tables.",
        "code",
    ),
    _r(
        "SRV-REGISTRY",
        r"Failed to load registry",
        "Odoo could not load the database",
        "A module failed to load, so the whole registry failed. The real error is in the lines just before this one.",
        "Fix the first ERROR above this line (often a ParseError or ImportError), then restart.",
        "server",
    ),
    _r(
        "SRV-PORT",
        r"Address already in use",
        "Port already in use",
        "Another Odoo (or other program) is already listening on this port.",
        "Stop the other process or change `http_port` / `gevent_port`.",
        "server",
    ),
    _r(
        "SRV-MEMORY",
        r"virtual memory limit|MemoryError|limit_memory",
        "Worker hit the memory limit",
        "A request or cron used more memory than `limit_memory_soft/hard` allows (large exports, reports, imports).",
        "Process in batches, or raise the limits carefully for the server size.",
        "performance",
    ),
    _r(
        "SRV-TIMEOUT",
        r"virtual real time limit|CPU time limit|limit_time_real|WorkerTimeout|Worker \(\d+\) timeout",
        "Request or cron took too long",
        "A request or scheduled job ran past `limit_time_real` / `limit_time_cpu` and was killed.",
        "Find the slow code (often searches or writes in a loop); batch it, or move it to a queued job.",
        "performance",
    ),
    _r(
        "SRV-CRON-LOCK",
        r"cron .{0,60}(already running|could not acquire)|Job .{0,60}skipped",
        "Scheduled job overlapped",
        "A cron was still running when its next run was due.",
        "Make the job faster or less frequent.",
        "performance",
    ),
    _r(
        "SRV-WKHTMLTOPDF",
        r"wkhtmltopdf",
        "PDF report engine problem",
        "Odoo could not run wkhtmltopdf (missing, wrong version, or cannot reach the web URL).",
        "Install the patched 0.12.6 build and set `report.url` / `web.base.url` to an address the server can reach.",
        "config",
    ),
    _r(
        "SRV-CONFIG-VALUE",
        r"odoo\.tools\.config: option \w+: .{0,60}invalid",
        "Invalid value in the Odoo config",
        "A config option has a value this Odoo version does not accept.",
        "Fix the option named in the warning in `odoo.conf` or the command line.",
        "config",
    ),
    # --- Tests --------------------------------------------------------------------------------
    _r(
        "TEST-HOOT",
        r"\[HOOT\] Test .{0,300} failed",
        "A JavaScript unit test (Hoot) failed",
        "A front-end test written for Odoo's Hoot test framework failed, often because a component, template or "
        "selector changed in the new version (for example Owl 3 in Odoo 20).",
        "Run the test in the browser at /web/tests?debug=assets, read the first failing assertion and update the "
        "component or the test.",
        "test",
    ),
    _r(
        "TEST-JS-SUMMARY",
        r"^Some tests failed: see above",
        "JavaScript test run summary",
        "Summary line of a front-end test run; see the individual Hoot failures above it.",
        "Fix the listed Hoot failures.",
        "test",
    ),
    _r(
        "TEST-ASSERT",
        r"\bAssertionError\b",
        "A test check failed",
        "A test expected one result and got another. Either the code changed behaviour or the test is out of date.",
        "Read the expected vs actual values; fix the code if the behaviour is wrong, otherwise update the test.",
        "test",
    ),
    _r(
        "TEST-SUMMARY",
        r"\d+ failed, \d+ error\(s\) of \d+ tests",
        "Test run summary",
        "Summary line of the test run; see the individual failures above it.",
        "Fix the listed failures one by one.",
        "test",
    ),
    _r(
        "TEST-TOUR",
        r"tour .{0,80}(failed|timeout)|Tour \w+ failed|FAILED: \[\d+/\d+\] Tour",
        "Browser tour failed",
        "A UI tour step could not find its element or timed out, often after a view change.",
        "Run the tour in debug mode in the browser and update the step's selector.",
        "test",
    ),
]


def match(text: str) -> Rule | None:
    for rule in RULES:
        if rule.pattern.search(text):
            return rule
    return None
