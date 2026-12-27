# SAP HANA integration adapter — optional sandbox exercise

**Status:** SQL schema, read-only analytics and checksum-validating Python loader supplied. The package dry-run and SQL compatibility tests run locally; a live HANA instance, driver, SQL execution in HANA and actual Power BI connection have not been tested. This is not SAP FI/CO, S/4HANA configuration, SAP BW or an actual deployed enterprise integration.

The risk engine remains Python, C++ and OCaml. HANA is an optional analytical storage target for the same six aggregate tables Power BI consumes. This is a relevant, bounded exercise in enterprise reporting and avoids pretending that exchange prices come from SAP. No provider rows or credentials enter the integration.

## Local verification (no SAP account or driver)

From the repository root:

```bash
PYTHONPATH=src python sap/load_hana.py --folder powerbi/data
```

This checks the manifest, SHA-256 files, primary keys, column order, data types and row counts. It makes no network connections. Windows PowerShell: use `$env:PYTHONPATH = "src"` then `python sap/load_hana.py --folder powerbi/data`.

## Live lab (only if an authorized, empty research schema is available)

1. Obtain access to a HANA development/sandbox database and ask the administrator for an isolated schema and least-privilege rights. Never use a production ERP schema.
2. In HANA Database Explorer SQL Console, ensure the active schema is the intended empty research schema, then execute [schema.sql](schema.sql) once. It creates six column-store tables using the reporting keys. No DROP statements or broad grants are supplied.
3. Install the SAP HANA Python client into your local environment (`python -m pip install hdbcli`), subject to organizational rules. If the driver or trust configuration is unavailable, stop and consult the administrator; do not disable TLS certificate validation.
4. Execute the loader only with deliberate opt-in. Replace every placeholder with administrator-provided values; the password is requested securely at runtime, never in the command, repository or logs.

```bash
PYTHONPATH=src python sap/load_hana.py --folder powerbi/data \
  --execute --schema YOUR_RESEARCH_SCHEMA --address YOUR_HOST --port YOUR_PORT --user YOUR_USER
```

The loader disables autocommit, uses parameterized INSERTs, commits only if all six imports succeed and attempts rollback on failure. Re-importing the same run will hit primary keys; do not delete or overwrite records simply to force success. The live hdbcli behaviour remains to be verified.

5. Run [analytics.sql](analytics.sql) in the same schema; compare with the [Power BI acceptance checks](../powerbi/README.md#5-acceptance-checks). Keep risk facts at their natural grain; do not aggregate alternative VaRs or scenarios.
6. Connect Power BI Desktop to the sandbox using the SAP HANA connector (SAP HANA ODBC client driver required). Start with **Import** and the same table names / fields so the relationships and DAX measures match the CSV route. DirectQuery or a HANA calculation view can be explored later; neither is needed for this small aggregate pack. Service publishing and refresh require separately authorized credentials and infrastructure.

## References

- [SAP HANA Database Explorer: running SQL statements](https://help.sap.com/docs/PRODUCT_ID/f69e86dc57384ca7be4b8005a3f2d4ab/ca2393accb2b4c82a5cf9a415a15ec14.html)
- [SAP HANA: import data from external sources](https://help.sap.com/docs/SAP_HANA_PLATFORM/6b94445c94ae495c83a19646e7c3fd56/3530d1d3bb1a40ca831016dbf7c5a90f.html)
- [Microsoft: SAP HANA database connector](https://learn.microsoft.com/en-gb/power-bi/connect-data/desktop-sap-hana)
- [Microsoft: SAP HANA DirectQuery considerations](https://learn.microsoft.com/en-us/power-bi/connect-data/desktop-directquery-sap-hana)
