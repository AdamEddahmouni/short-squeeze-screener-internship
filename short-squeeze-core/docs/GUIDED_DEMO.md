# Guided synthetic demo

The guided demo populates the current-screen workflow with deterministic synthetic
observations so the Scanner, methodology comparison, evidence detail, and research
summary can be reviewed without provider credentials.

It is **not** a new deployment mode, **not** a source of market data, and **not** a
substitute for the frozen research cohort.

## Run it

From `short-squeeze-core/`:

```bash
python -m apps.research_screener --mode FROZEN_DEMO --guided-demo --no-browser
```

Open `http://127.0.0.1:8787/` and `http://127.0.0.1:8787/advanced`.

The flag requires `FROZEN_DEMO`. The equivalent environment form is:

```bash
SQUEEZE_APP_MODE=FROZEN_DEMO GUIDED_DEMO=1 \
  python -m apps.research_screener --no-browser
```

`GUIDED_DEMO=1` alone is not a mode. If `--guided-demo` is combined with another
deployment mode, the process exits with a configuration error rather than silently
changing provider behavior.

## What is synthetic

| Surface | Synthetic content |
|---|---|
| Market data | Prices, bid/ask, previous close, 40 completed one-minute bars, volume |
| Finviz-shaped fields | Float, short float, short ratio, relative volume, market cap, earnings date |
| Borrow | Annualized fee, shortable shares, shortable indicator |
| News | Invented headlines and timestamps, provider `Guided Demo News` |
| SEC | Synthetic 8-K metadata for a subset of profiles, provider `Guided Demo SEC` |
| Sentiment | Deterministic labels, model ID `GUIDED_DEMO_SENTIMENT_V1` |

Every guided current-screen payload carries the notice and the flag:

```json
{
  "guided_demo": true,
  "demo_notice": "GUIDED SYNTHETIC DEMO — FICTIONAL SECURITIES, INVENTED HEADLINES, SYNTHETIC PRICES. NOT MARKET DATA. NOT PREDICTIVE VALIDATION."
}
```

`GET /api/meta` additionally reports `"predictive_validation": "NOT_COMPLETED"`.

The browser shows the notice on every current-screen view and in the detail drawer.
The frozen research view shows a different notice: the frozen cases are real
historical research and the synthetic rows exist only on the current screen.

## What is real

- `ScreenerSession` and its single-pass refresh;
- the provider-neutral collection surface;
- the canonical 25-rule Phase 3A evaluator;
- the evidence projection and admissibility checks;
- the three methodology projections;
- the HTTP routes, browser rendering, export paths, and tests.

Only the observations are fake. The classification logic is the production logic.

## Fixture contract

`PROFILES` in
[`apps/research_screener/guided_demo.py`](../apps/research_screener/guided_demo.py)
defines eight fictional companies. The expected classifications are:

| Symbol | Classification | Scenario |
|---|---|---|
| `DEMO1` | `PRIME` | Thin float, high short interest, hard-to-borrow, fresh catalyst, strong ignition |
| `DEMO2` | `SUBPRIME` | Pressure clears, ignition is present but below the prime threshold |
| `DEMO3` | `WATCH` | Balanced evidence below the subprime floor |
| `DEMO4` | `WATCH` | Extreme pressure, no ignition — the two dimensions disagree |
| `DEMO5` | `WATCH` | Ignition only, low short pressure |
| `DEMO6` | `NOT_QUALIFIED` | Complete evidence, no squeeze and no ignition |
| `DEMO7` | `UNEVALUABLE` | Short-interest leg missing; missing is not zero |
| `DEMO8` | `UNEVALUABLE` | No ignition evidence; the dimension stays unscored |

`tests/app/test_guided_demo.py` asserts the spread, the populated rule counts, the
banners, the health entries, determinism, and that the frozen fixture contains no
synthetic symbols.

## Invariants

1. **No network.** The provider classes use no HTTP client and open no socket.
2. **No account surface.** There is no order, position, execution, P&L, or account
   method anywhere in the path.
3. **No frozen contamination.** The synthetic rows never enter
   `demo_data/frozen_research_v1.json` or the private canonical frozen source.
4. **No silent mode change.** `--guided-demo` requires `FROZEN_DEMO`.
5. **No predictive claim.** The API reports `predictive_validation: NOT_COMPLETED`;
   the banner says `NOT PREDICTIVE VALIDATION`.
6. **Deterministic shape.** Rebuilding the session produces the same symbols and
   classifications. Timestamps are relative to the current clock, so exact values
   change between runs; the scenario contract does not.

## Extending the fixture

Add a `DemoProfile` to `PROFILES` with values that exercise a specific evidence
path. Then run:

```bash
python -m pytest tests/app/test_guided_demo.py -q
```

Keep the universe small (8–12 symbols) and keep the synthetic banner intact. If a
profile is intended to be `UNEVALUABLE`, remove a critical input rather than setting
it to a low value; a low value is evidence, absence is not.

## Related

- [Guided demo capture provenance](../../docs/portfolio/README.md)
- [Evidence model](adr/0002-versioned-observation-envelope.md)
- [Missing versus zero](adr/0004-missing-versus-zero.md)
- [Frozen/current separation](adr/0049-explicit-registered-research-cases.md)
