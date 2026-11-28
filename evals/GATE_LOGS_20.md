# odoo-log-doctor on real install-gate logs

Logs: Odoo 20 install logs of 20 OCA 19 modules (version bump only)

- ERROR problems (excluding summary lines): **28**
- With a known cause: **27/28** (96.4%)
- Right culprit module (errors with a traceback): **12/13** (92.3%)

Rules used: TEST-HOOT (7), UPG-IR-ACCESS (5), SEC-ACCESS (4), UPG-NO-ATTRIBUTE (3), TEST-ASSERT (3), CODE-NO-TABLE (1), DEP-EXTERNAL (1), UPG-REGISTRY-CACHE (1), UPG-TRACKING-VALUE (1), TEST-JS-SUMMARY (1)

## Wrong culprit

| Log | Expected | Found | Error |
|---|---|---|---|
| `autopilot_20_0_tracking_manager_b0c8d2.install.log` | tracking_manager | None | TypeError: Model 'mail.tracking.value' does not exist in registry. |

## No known cause

- autopilot_20_0_web_timeline_fedfd4.install.log: KeyboardInterrupt: 
