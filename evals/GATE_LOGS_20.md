# odoo-log-doctor on real install-gate logs

Logs: /Users/dhiren/code/products/upgrade-autopilot/build/gate/20.0

- ERROR problems (excluding summary lines): **68**
- With a known cause: **65/68** (95.6%)
- Right culprit module (errors with a traceback): **28/30** (93.3%)

Rules used: TEST-HOOT (26), TEST-ASSERT (7), SEC-ACCESS (6), UPG-IR-ACCESS (5), UPG-NO-ATTRIBUTE (5), TEST-JS-SUMMARY (4), CODE-NO-TABLE (2), DEP-EXTERNAL (2), DEP-MISSING (2), UPG-REGISTRY-CACHE (1), UPG-TRACKING-VALUE (1), VIEW-XPATH (1), CODE-TYPE-VALUE (1), SRV-LOAD-MODULE (1), CODE-IMPORT (1)

## Wrong culprit

| Log | Expected | Found | Error |
|---|---|---|---|
| `autopilot_20_0_tracking_manager_b0c8d2.install.log` | tracking_manager | None | TypeError: Model 'mail.tracking.value' does not exist in registry. |
| `autopilot_20_0_web_company_color_105fd0.install.log` | web_company_color | None | ParseError: while parsing None:14 Error while parsing or validating view: Element '<xpath  |

## No known cause

- autopilot_20_0_web_chatter_position_0a4c08.install.log: chatter at the bottom or toggle button not found: bottom=false button=true
- autopilot_20_0_web_company_color_ff0ec5.install.log: UnidentifiedImageError: cannot identify image file <_io.BytesIO object at 0x1138ab010>
- autopilot_20_0_web_date_format_numeric_d7a647.install.log: Error received after termination: Some tests failed: see above for details
