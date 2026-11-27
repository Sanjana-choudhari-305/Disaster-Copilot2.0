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