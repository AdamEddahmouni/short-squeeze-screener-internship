# Testing

Tests require Python **3.12** and the `test` optional dependency.

```bash
python -m pip install -e ".[test]"
make test
```

The `make test` suite is the offline product suite used by CI: **1,790 passed,
43 skipped** at version 0.16.0 (Python 3.12, Linux). It covers the application,
adapters, evidence, metrics, evaluation, readiness, research, release, and
calibration packages with synthetic providers. No Finviz, NewsAPI, Finnhub, SEC
EDGAR, IBKR, or Railway endpoint is contacted.

`python -m pytest` without the suite paths also collects the private-research and
environment suites (`tests/acquisition*`, `tests/compatibility`, `tests/validation`,
`tests/tools/ibkr_historical_export`). Those need the private batch05/batch08
artifacts, a full git baseline, or a running IB Gateway, none of which ship in the
public repository. A failure there usually means the prerequisite is absent, not
that the product regressed. Run them only in the environment that owns those
artifacts.

## Browser smoke

The real-browser smoke test verifies the explicit token flow, cloud-mode CSRF
enforcement without a `CSRF_PROTECTION` override, the public demo's hidden
mutation controls and 403 write rejection, and both downloaded CSV files after
applying a price filter and a descending percent-change sort (asserting the
exact filtered rows and their order):

```bash
python -m pip install -e ".[test,browser]"
python -m playwright install --with-deps chromium
make test-browser
```

The `Browser smoke (Playwright)` CI job runs this on pull requests. Each case
starts its own guided server on a free loopback port and does not contact
providers.

## Focused checks

```bash
python -m pytest tests/app/test_batch15_config.py
python -m pytest tests/app/test_batch15_documentation.py
python -m pytest tests/app/test_batch15_release_audit.py
python -m pytest tests/app/test_batch15_release_builder.py
python -m pytest tests/app/test_audit_remediation.py
python tools/integration_acceptance.py --mode frozen
```

Quick Make smoke (import checks + small pytest subset):

```bash
make test-quick
```

## Authoritative run

Use a new writable base directory and JUnit path for an authoritative run. Parse
the XML for tests, passed, skipped, failures, errors, and duration.

```bash
python -m pytest $(make -s print-offline-suite) \
  -o addopts="" -p no:cacheprovider --basetemp .pytest-run \
  --junitxml=test-results.xml
```

Whole-tree run (requires the private artifacts and gateway described above):

```bash
python -m pytest -p no:cacheprovider --basetemp .pytest-run --junitxml=test-results.xml
```

## Documentation contract tests

`tests/app/test_batch15_documentation.py` asserts that the professional handoff
doc set exists, that `.env.example` uses safe placeholders and expected names,
and that public docs omit personal/academic markers. Update that test when
intentionally expanding `.env.example` keys.

## Optional dependencies

IBKR callback tests call `pytest.importorskip("ibapi", reason=...)` when the
optional package is absent. The skip is explicit and counted; it is never a silent
pass. The collector and gateway tests still need a reachable IB Gateway and are not
part of the public offline suite.

## Related

- [Reproducibility](reproducibility.md)
- [CLI.md](CLI.md)
