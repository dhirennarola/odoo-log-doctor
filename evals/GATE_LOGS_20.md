# odoo-log-doctor on real install-gate logs

Logs: Odoo 20 install-gate logs

- ERROR problems (excluding summary lines): **39**
- With a known cause: **39/39** (100.0%)
- Right culprit module (errors with a traceback): **15/16** (93.8%)

Rules used: TEST-HOOT (14), SEC-ACCESS (6), UPG-IR-ACCESS (5), TEST-ASSERT (4), UPG-NO-ATTRIBUTE (3), CODE-NO-TABLE (2), TEST-JS-SUMMARY (2), DEP-EXTERNAL (1), UPG-REGISTRY-CACHE (1), UPG-TRACKING-VALUE (1)

## Wrong culprit

| Log | Expected | Found | Error |
|---|---|---|---|
| `autopilot_20_0_tracking_manager_b0c8d2.install.log` | tracking_manager | None | TypeError: Model 'mail.tracking.value' does not exist in registry. |

