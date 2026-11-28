# odoo-log-doctor on real install-gate logs

Logs: Odoo 19 install-gate logs

- ERROR problems (excluding summary lines): **66**
- With a known cause: **62/66** (93.9%)
- Right culprit module (errors with a traceback): **53/55** (96.4%)

Rules used: TEST-ASSERT (21), XML-PARSE (10), UPG-NO-ATTRIBUTE (4), UPG-GROUPS-ID (4), SEC-ACCESS (4), DEP-MISSING (3), MANIFEST-LICENSE (3), CODE-USERERROR (2), UPG-GROUP-USERS (1), UPG-GROUP-CATEGORY (1), DB-BAD-QUERY (1), CODE-NAME (1), UPG-PARTNER-MOBILE (1), CODE-KEYERROR (1), DATA-XMLID (1), DB-NOT-NULL (1), CODE-TYPE-VALUE (1), SRV-LOAD-MODULE (1), TEST-TOUR (1)

## Wrong culprit

| Log | Expected | Found | Error |
|---|---|---|---|
| `autopilot_19_0_library_book_39bc84.install.log` | library_book | None | FileNotFoundError: [Errno 2] No such file or directory: '/Users/dhiren/code/products/upgra |
| `autopilot_19_0_library_book_8191c6.install.log` | library_book | None | FileNotFoundError: [Errno 2] No such file or directory: '/Users/dhiren/code/products/upgra |

## No known cause

- autopilot_19_0_claude_odoo_guard_596a48.install.log: claude_odoo_guard: could not write RPC audit row
- autopilot_19_0_claude_odoo_guard_ce9b3e.install.log: claude_odoo_guard: could not write RPC audit row
- autopilot_19_0_library_book_39bc84.install.log: FileNotFoundError: [Errno 2] No such file or directory: '/Users/dhiren/code/products/upgrade-autopilot/build/gate/19.0/autopilot_addons_6ap4
- autopilot_19_0_library_book_8191c6.install.log: FileNotFoundError: [Errno 2] No such file or directory: '/Users/dhiren/code/products/upgrade-autopilot/build/gate/19.0/autopilot_addons_2e3m
