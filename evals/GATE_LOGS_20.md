# odoo-log-doctor on real install-gate logs

Logs: Odoo 20 install logs of 20 OCA 19 modules (version bump only)

- ERROR problems (excluding summary lines): **28**
- With a known cause: **18/28** (64.3%)
- Right culprit module (errors with a traceback): **12/13** (92.3%)

Rules used: UPG-IR-ACCESS (5), SEC-ACCESS (4), UPG-NO-ATTRIBUTE (3), TEST-ASSERT (3), DEP-EXTERNAL (1), UPG-REGISTRY-CACHE (1), UPG-TRACKING-VALUE (1)

## Wrong culprit

| Log | Expected | Found | Error |
|---|---|---|---|
| `autopilot_20_0_tracking_manager_b0c8d2.install.log` | tracking_manager | None | TypeError: Model 'mail.tracking.value' does not exist in registry. |

## No known cause

- autopilot_20_0_auditlog_a7e117.install.log: Model auditlog.log.line.view has no table.
- autopilot_20_0_web_timeline_fedfd4.install.log: KeyboardInterrupt: 
- autopilot_20_0_web_widget_x2many_2d_matrix_7974d8.install.log: Some tests failed: see above for details
- autopilot_20_0_web_widget_x2many_2d_matrix_7974d8.install.log: [HOOT] Test "@web_widget_x2many_2d_matrix/web_widget_x2many_2d_matrix/X2Many2DMatrixRenderer/matrix axis can be clickable" failed:
- autopilot_20_0_web_widget_x2many_2d_matrix_7974d8.install.log: [HOOT] Test "@web_widget_x2many_2d_matrix/web_widget_x2many_2d_matrix/X2Many2DMatrixRenderer/matrix displaying char fields are rendered corr
- autopilot_20_0_web_widget_x2many_2d_matrix_7974d8.install.log: [HOOT] Test "@web_widget_x2many_2d_matrix/web_widget_x2many_2d_matrix/X2Many2DMatrixRenderer/matrix displaying float fields are rendered cor
- autopilot_20_0_web_widget_x2many_2d_matrix_7974d8.install.log: [HOOT] Test "@web_widget_x2many_2d_matrix/web_widget_x2many_2d_matrix/X2Many2DMatrixRenderer/matrix displaying float fields can be configure
- autopilot_20_0_web_widget_x2many_2d_matrix_7974d8.install.log: [HOOT] Test "@web_widget_x2many_2d_matrix/web_widget_x2many_2d_matrix/X2Many2DMatrixRenderer/matrix displaying many2one fields are rendered 
- autopilot_20_0_web_widget_x2many_2d_matrix_7974d8.install.log: [HOOT] Test "@web_widget_x2many_2d_matrix/web_widget_x2many_2d_matrix/X2Many2DMatrixRenderer/matrix displaying many2one fields can be config
- autopilot_20_0_web_widget_x2many_2d_matrix_7974d8.install.log: [HOOT] Test "@web_widget_x2many_2d_matrix/web_widget_x2many_2d_matrix/X2Many2DMatrixRenderer/matrix totals are updated correctly after sever
