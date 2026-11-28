# Running the test suite

Install `pytest` in the project's Python environment if it is not already available,
then run the full suite from the repository root:

```powershell
python -m pytest -q
```

The suite covers the analysis and risk models, location resolution, live-resource
normalization and simulation, routing, audio/PDF report helpers, UI formatting,
India-map scan and marker behavior, and the dashboard's tab routing. External
service responses are mocked so tests run without network access; PDF output and
generated files are confined to pytest's temporary directory.

The database connection tests mock psycopg and do not require a running database.
To independently verify a configured PostgreSQL connection, set `DATABASE_URL`
or the required `PGDATABASE` and `PGUSER` variables (plus any optional `PGHOST`,
`PGPORT`, and `PGPASSWORD` values), then run:

```powershell
python -c "from db.connection import test_connection; test_connection(); print('PostgreSQL connection OK')"
```

This smoke check executes `SELECT 1` and closes the connection; it does not
create tables, apply migrations, or write application data.