# odoo-log-doctor on real install-gate logs

Logs: /Users/dhiren/code/products/upgrade-autopilot/build/gate/19.0

- ERROR problems (excluding summary lines): **64**
- With a known cause: **64/64** (100.0%)
- Right culprit module (errors with a traceback): **51/53** (96.2%)

Rules used: TEST-ASSERT (21), XML-PARSE (10), UPG-NO-ATTRIBUTE (4), UPG-GROUPS-ID (4), DB-READONLY (3), DEP-MISSING (3), MANIFEST-LICENSE (3), SEC-ACCESS (2), CODE-USERERROR (2), DATA-FILE-MISSING (2), UPG-GROUP-USERS (1), UPG-GROUP-CATEGORY (1), CODE-NAME (1), UPG-PARTNER-MOBILE (1), CODE-KEYERROR (1), DATA-XMLID (1), DB-NOT-NULL (1), CODE-TYPE-VALUE (1), SRV-LOAD-MODULE (1), TEST-TOUR (1)

## Wrong culprit

| Log | Expected | Found | Error |
|---|---|---|---|
| `autopilot_19_0_library_book_39bc84.install.log` | library_book | None | FileNotFoundError: [Errno 2] No such file or directory: '/Users/dhiren/code/products/upgra |
| `autopilot_19_0_library_book_8191c6.install.log` | library_book | None | FileNotFoundError: [Errno 2] No such file or directory: '/Users/dhiren/code/products/upgra |

