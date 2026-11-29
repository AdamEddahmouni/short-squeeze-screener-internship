# Short Squeeze Research Screener

**See what the evidence supports, what it contradicts, and what remains unknown.**

A read-only research screener for short-squeeze candidate analysis. Every market
observation carries its own event time, receipt time, freshness, units, provider,
and research-admissibility decision. Missing evidence stays missing. A rule can
return `UNKNOWN`; it is never silently converted to `FAIL` or `0`.

[Guided demo](#guided-synthetic-demo) · [Case study](docs/CASE_STUDY.md) · [Architecture](#architecture) · [ADR index](short-squeeze-core/docs/adr/README.md) · [API](short-squeeze-core/docs/API.md) · [Limitations](short-squeeze-core/docs/LIMITATIONS.md)

![MIT](https://img.shields.io/badge/license-MIT-167985)
![Python](https://img.shields.io/badge/Python-3.12-3776ab)
![v0.16.0](https://img.shields.io/badge/version-0.16.0-283c54)
[![Release audit](https://github.com/AdamEddahmouni/short-squeeze-screener-internship/actions/workflows/public-release-audit.yml/badge.svg)](https://github.com/AdamEddahmouni/short-squeeze-screener-internship/actions/workflows/public-release-audit.yml)
[![Tests](https://github.com/AdamEddahmouni/short-squeeze-screener-internship/actions/workflows/test.yml/badge.svg)](https://github.com/AdamEddahmouni/short-squeeze-screener-internship/actions/workflows/test.yml)

> **Research only — not a trading recommendation.** No order placement, brokerage
> account access, price prediction, or claim of validated short-squeeze forecasting.
> The application is read-only by construction.

![Guided demo walkthrough: scanner, candidate detail, methodology comparison, research summary](docs/portfolio/assets/guided-demo-walkthrough.gif)

*Guided synthetic demo walkthrough: Scanner → candidate detail → methodology
comparison → research summary. Eight fictional tickers (`DEMO1`–`DEMO8`) run
through the real session, 25-rule evaluator, methodology layer, and browser
views. The synthetic-data banner is visible on the Scanner and detail frames, and
every later screen carries an explicit synthetic or experimental notice. No live
provider is contacted and nothing here is predictive validation.*

## What this is

The screener has two distinct research surfaces and one deliberately separate
presentation fixture:

| Surface | Contents | What it is for |
|---|---|---|
| **Frozen research** | 13 real historical cases, 25 canonical Phase 3A rules each, frozen outcomes | Point-in-time audit, deterministic replay, evidence review |
| **Guided synthetic demo** | 8 fictional tickers (`DEMO1`–`DEMO8`), synthetic prices, headlines, borrow, filings | Seeing the populated Scanner, methodology comparison, detail, and summary without credentials |
| **Live-capable current screen** | Provider observations from Finviz Elite, NewsAPI, Finnhub, SEC EDGAR, optional IBKR | Operator research when credentials and entitlements exist |

The frozen cohort is **13 cases × 25 rules = 325 rule/case evaluations: 97 PASS,
20 FAIL, 208 UNKNOWN**. Those are rule outcomes, not profitable-trade results. The
sanitized deployment fixture intentionally has no market fields, so its cases are
`UNEVALUABLE` for current scoring; the guided demo exists to show the populated
workflow without touching that research dataset.

![Research summary](docs/portfolio/assets/guided-research-summary.png)

*Panel 1 is real historical research. Panel 2 is the guided synthetic demo. The
two panels are reported separately and never summed.*

## What makes this hard

1. **Evidence is a record, not a float.** A field carries status, value, unit,
   provider, `event_time`, `received_time`, freshness, data mode, evidence ID,
   readiness, selection reason, and `research_admissibility` (`truth.py`).
2. **Point-in-time discipline.** Short interest has settlement and effective dates;
   SEC filings have acceptance and reporting periods; halts have scheduled and actual
   resumptions; news has publication and receipt times. Revisions are preserved, not
   overwritten (ADRs [0011](short-squeeze-core/docs/adr/0011-published-short-interest-availability.md)–[0022](short-squeeze-core/docs/adr/0022-immutable-news-updates-without-semantic-deduplication.md)).
3. **Missingness is a first-class outcome.** The canonical evaluator returns
   `PASS`, `FAIL`, or `UNKNOWN`. A missing input does not fail a candidate rule
   ([ADR 0047](short-squeeze-core/docs/adr/0047-missing-evidence-does-not-fail-a-candidate-rule.md)),
   and the UI renders an em dash plus a reason, never `0`.
4. **Independent projections, no composite score.** Legacy Prime, Peer Reference,
   and Evidence-Gated Prime are shown separately. Evidence-Gated Prime scores only
   admissible inputs and requires a supported-weight floor; insufficient evidence
   yields `UNEVALUABLE`, not a confident number.
5. **Deterministic replay.** The research core is designed so the same evidence
   produces the same record and the same rule outcomes
   ([ADR 0003](short-squeeze-core/docs/adr/0003-deterministic-replay.md)).
6. **The release boundary is part of the product.** A release audit blocks private
   paths, raw provider payloads, and account material from the public artifact.

## Guided synthetic demo

This is the fastest way to see the full interface. It is a presentation overlay on
`FROZEN_DEMO`, not a new deployment mode and not a substitute for the frozen research
cohort. It requires Python 3.12 and **no provider credentials or network access**.

```bash
git clone https://github.com/AdamEddahmouni/short-squeeze-screener-internship.git
cd short-squeeze-screener-internship/short-squeeze-core
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python -m apps.research_screener --mode FROZEN_DEMO --guided-demo --no-browser
```

**Windows PowerShell** (from the same `short-squeeze-core` directory):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m apps.research_screener --mode FROZEN_DEMO --guided-demo --no-browser
```

Open [http://127.0.0.1:8787/](http://127.0.0.1:8787/) for the Scanner and
[http://127.0.0.1:8787/advanced](http://127.0.0.1:8787/advanced) for methodology
comparison, field provenance, and the research summary.

The demo universe is fixed: one PRIME, one SUBPRIME, three WATCH, one
NOT_QUALIFIED, and two UNEVALUABLE candidates. The classifications come from the
same evaluator used by the live screen; only the observations are synthetic. See
[Guided synthetic demo](short-squeeze-core/docs/GUIDED_DEMO.md) for the fixture
contract and invariants.

### Frozen research only

```bash
SQUEEZE_APP_MODE=FROZEN_DEMO python -m apps.research_screener --no-browser
```

This serves the 13 sanitized historical cases. It does not contact IBKR or any other
live market provider.

### Live-capable modes

`LOCAL_FULL` and `CLOUD_PROVIDER_MODE` wire provider adapters from environment
configuration. They require explicit credentials and entitlements; none are shipped
in this repository. See [Configuration](short-squeeze-core/docs/CONFIGURATION.md),
[Providers](short-squeeze-core/docs/PROVIDERS.md), and
[Deployment](short-squeeze-core/docs/DEPLOYMENT.md).

## Architecture

![Research screener architecture](docs/portfolio/architecture.svg)

Live-capable modes collect provider observations, attach the evidence envelope, and
pass only admissible inputs into the independent methodology projections. The
canonical Phase 3A rule evaluator is a separate system: it reports rule outcomes
without producing a composite score. The frozen path serves sanitized historical
records through the same read-only surfaces. The guided demo injects a deterministic
synthetic provider into the current-screen session; it never enters the frozen path.

Key modules:

| Concern | Module |
|---|---|
| Evidence envelope and missingness | [`truth.py`](short-squeeze-core/apps/research_screener/truth.py) |
| Current-screen session and projections | [`session_state.py`](short-squeeze-core/apps/research_screener/session_state.py) |
| Provider-neutral collection | [`provider_session.py`](short-squeeze-core/apps/research_screener/provider_session.py) |
| Canonical 25-rule evaluator | [`evaluation/`](short-squeeze-core/src/squeeze_core/evaluation/) |
| Independent methodologies | [`methodologies/`](short-squeeze-core/apps/research_screener/methodologies/) |
| Guided synthetic fixture | [`guided_demo.py`](short-squeeze-core/apps/research_screener/guided_demo.py) |
| Release/privacy audit | [`tools/release_audit.py`](short-squeeze-core/tools/release_audit.py) |

## Methodologies

![Three research projections](docs/portfolio/methodologies.svg)

| Projection | Interpretation |
|---|---|
| Legacy Prime Setup | Preserved reference baseline; not validated prediction |
| Peer Reference | May report `REFERENCE_DEFINITION_INCOMPLETE` instead of inventing reference inputs |
| Evidence-Gated Prime v1 | Scores pressure and ignition only from admissible evidence; 65% supported-weight floor per dimension by default |
| Canonical Phase 3A | Independent preregistered rule outcomes; `UNKNOWN` is distinct from `FAIL` |

The public label is **Evidence-Gated Prime v1**; the stable machine identifier is
`adam_evidence_gated_prime.v1`. Details and calibration caveats:
[Methodologies](short-squeeze-core/docs/METHODOLOGIES.md).

![Guided demo methodology comparison](docs/portfolio/assets/guided-methodology-comparison.png)

*Six synthetic candidates are plotted; two remain unplotted because one dimension
is missing. The chart does not invent a point or coerce a missing dimension to zero.*

## Evidence detail

![Guided demo field provenance](docs/portfolio/assets/guided-field-provenance.png)

Every displayed observation is expandable to its provider, event and receipt times,
freshness, evidence ID, readiness state, and admissibility. The same record drives
the browser table, the detail drawer, and the API response.

## Verification

From `short-squeeze-core/` after installing dependencies:

```bash
# Focused guided-demo contract
python -m pytest tests/app/test_guided_demo.py -q -o addopts=""

# Offline product suite used by CI (1,766 passed, 43 skipped)
make test

# Frozen integration acceptance
python tools/integration_acceptance.py --mode frozen
```

The offline suite uses synthetic providers and controlled fixtures. Tests that need
the optional `ibapi` package skip explicitly with a reason; they are not silently
passed. CI runs this suite on Python 3.12, and the public-release audit workflow
checks the sanitized release boundary. The private research and IB Gateway suites
need artifacts that are not shipped in the public repository; they are documented in
[Testing](short-squeeze-core/docs/TESTING.md) rather than claimed as public passes.

## Repository map

| Path | Contents |
|---|---|
| [`short-squeeze-core/`](short-squeeze-core/) | Python package, application, tests, docs, deployment files |
| [`short-squeeze-core/apps/research_screener/`](short-squeeze-core/apps/research_screener/) | HTTP server, Scanner UI, Advanced Research UI, API, sessions |
| [`short-squeeze-core/src/squeeze_core/`](short-squeeze-core/src/squeeze_core/) | Evidence, metrics, evaluation, research, calibration packages |
| [`short-squeeze-core/docs/`](short-squeeze-core/docs/) | Product docs, methodology, API, 70 ADRs |
| [`docs/CASE_STUDY.md`](docs/CASE_STUDY.md) | The problem, the decisions, what failed, what remains |
| [`docs/portfolio/`](docs/portfolio/) | Screenshots and capture provenance |

## Limitations

- **Predictive validation is incomplete.** There is no acquired forward outcome
  window, no validated forecasting claim, and no live P&L.
- **The frozen fixture is fieldless by design.** Its 13 rows are `UNEVALUABLE` for
  current scoring. The guided demo is clearly labeled synthetic data; it does not
  “fix” the frozen evidence.
- **No hosted demo is advertised here.** Run locally to avoid a dead link.
- **Live modes require provider credentials and entitlements.** The repository
  contains no API keys, account identifiers, or private data.
- **Not a trading system.** There are no orders, positions, executions, or account
  surfaces.

Read [Limitations](short-squeeze-core/docs/LIMITATIONS.md) and
[Reproducibility](short-squeeze-core/docs/reproducibility.md) before relying on any
output.

## License

[MIT](LICENSE). Third-party notices:
[short-squeeze-core/THIRD_PARTY_NOTICES.md](short-squeeze-core/THIRD_PARTY_NOTICES.md).
