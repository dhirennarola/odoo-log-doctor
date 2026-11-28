# Changelog

## Unreleased

- When Odoo fails to load the registry, "Failed to load registry" and "Failed to initialize database" are now shown under the real error instead of as separate problems (`follow_ups` in JSON).
- Odoo 20 rules found by porting real OCA modules and comparing the 19 and 20 sources: `ir.attachment.datas`, binary fields as `BinaryValue`, unreadable image bytes, `env.isSmall`, `create_column` type, models without a table (`_table_sql`), `SELF_*_FIELDS`, renamed mail tracking hooks, renamed fields and removed models (`res.bank`, `hr.leave.type`, UoM, `company_type`), failed JS unit tests.
- The culprit is also found from data file paths in the message (`.csv` files and a `view/` folder), for errors with no module frame in the traceback.

## 0.1.0 (29 Nov 2026)

- First release: log parsing and grouping, culprit module, known causes incl. Odoo 17-19 upgrade breakages, text/JSON/HTML reports, optional AI explanation on a local model with personal data masked.

## 0.2.0 (29 Nov 2026)

- Fixes from an independent code review: final error of chained tracebacks, any exception type, ids and duplicate-key values no longer split groups, module in the group key, Odoo root detection with custom addons inside it, loading/werkzeug errors kept, INFO with exc_info no longer a fake CRITICAL, bounded memory for huge entries.
- Privacy: also masks bearer/basic tokens, URL credentials, quoted secrets, session ids, IPv6, IBANs, phone numbers, AWS keys, duplicate-key values and home folder names.
- New rules: Odoo 20 ir.access, registry cache, mail.tracking.value, removed models, Owl and JS errors, Hoot tests, read-only transactions, missing data files, empty values and more.
