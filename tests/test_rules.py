from odoo_log_doctor.rules import match


def test_odoo20_binary_value_and_is_small():
    binary = "TypeError: ir.attachment.datas: use BinaryValue instead of bytes"
    assert match(binary).id == "UPG-BINARY-VALUE"
    small = 'Error: "env.isSmall" was removed when the ui service became UIPlugin. Use useService("ui")'
    assert match(small).id == "UPG-ENV-ISSMALL"


def test_odoo20_attachment_datas():
    assert match("AttributeError: 'ir.attachment' object has no attribute 'datas'").id == "UPG-ATTACHMENT-DATAS"


def test_odoo20_create_column_type():
    text = 'psycopg2.errors.UndefinedObject: type "boolean" does not exist'
    assert match(text).id == "UPG-CREATE-COLUMN-TYPE"


def test_odoo20_table_sql():
    assert match("odoo.registry: Model auditlog.log.line.view has no table.").id == "UPG-TABLE-SQL"


def test_odoo20_self_fields():
    text = "AttributeError: 'super' object has no attribute 'SELF_WRITEABLE_FIELDS'"
    assert match(text).id == "UPG-USER-WRITEABLE"


def test_odoo20_tracking_hooks():
    assert match("AttributeError: 'super' object has no attribute '_track_subtype'").id == "UPG-TRACKING-HOOKS"
