from odoo_log_doctor.rules import match


def test_odoo20_binary_value_and_is_small():
    binary = "TypeError: ir.attachment.datas: use BinaryValue instead of bytes"
    assert match(binary).id == "UPG-BINARY-VALUE"
    small = 'Error: "env.isSmall" was removed when the ui service became UIPlugin. Use useService("ui")'
    assert match(small).id == "UPG-ENV-ISSMALL"
