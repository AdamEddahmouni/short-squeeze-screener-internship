# Case study: building a screener that can say UNKNOWN

**A read-only research system for short-squeeze candidate analysis.**

This is the product and engineering story behind the
[Short Squeeze Research Screener](../README.md): what problem it solves, the
constraints that shaped it, the decisions that mattered, what broke, and what is
still unfinished.

It is deliberately not a victory lap. The most useful engineering work in this
repository is the part that refuses to produce a number when the evidence does not
support one.

---

## 1. The brief

Short-squeeze screens are usually presented as a ranking. A dashboard collects a
few provider fields, applies a formula, and prints a score. The visitor cannot tell
whether the score used a current short-interest print, a stale one, a borrowed
estimate, a conflicting source, or a missing value silently replaced by zero.

The brief for this project was narrower and harder:

> Build a research screener that shows what the evidence supports, what it
> contradicts, and what remains unknown — without placing orders, touching a
> brokerage account, or pretending the output is validated alpha.

That constraint turns a dashboard exercise into an evidence-system exercise.

## 2. The constraints

| Constraint | Consequence |
|---|---|
| Read-only | No order, position, execution, P&L, or account surface exists in the application |
| Point-in-time | Every observation needs event time, receipt time, freshness, and a replayable identity |
| Provider-neutral | Finviz, NewsAPI, Finnhub, SEC, IBKR, and synthetic providers implement the same read-only collection surface |
| Missing evidence is not zero | `UNKNOWN`, `NOT_CONFIGURED`, `STALE`, `CONFLICTED`, and `UNEVALUABLE` are distinct outcomes |
| Research and current screens are separate | A historical case is never mixed with an ephemeral current candidate |
| Public artifact must be safe | A release audit blocks private paths, raw payloads, and account material |

These constraints are recorded as 70 architecture decision records. The
[themed index](../short-squeeze-core/docs/adr/README.md) is the fastest way to read
them.

## 3. The evidence model

The central type is a field-value record, not a bare number. A known observation
carries:

```
status                 KNOWN
value                  30.0
unit                   PERCENT
provider               Finviz Elite
event_time             2026-11-29T14:00:00Z
received_time          2026-11-29T14:00:02Z
freshness              DELAYED
data_mode              HISTORICAL
evidence_id            finviz:DEMO1:short_float:...
readiness              RESEARCH_ADMISSIBLE_PROVIDER_SNAPSHOT
selection_reason       ONLY_AVAILABLE
research_admissibility RESEARCH_ADMISSIBLE
```

A missing observation carries a status, a reason code, and a human-readable reason.
It does not carry a zero. The evaluator and the browser both preserve that
distinction.

This is the design decision that everything else depends on. It is also the one
that is easiest to accidentally undermine: a convenient `or 0`, a default parameter,
or a display fallback can silently turn absence into evidence. The repository uses
explicit constructors (`known`, `missing`, `_unknown`, `_not_configured`,
`_permission_unavailable`) and tests that assert the missing state survives the
projection, API, and UI layers.

Relevant decisions:
[0002](../short-squeeze-core/docs/adr/0002-versioned-observation-envelope.md),
[0004](../short-squeeze-core/docs/adr/0004-missing-versus-zero.md),
[0007](../short-squeeze-core/docs/adr/0007-provider-units-and-missing-values.md),
[0010](../short-squeeze-core/docs/adr/0010-conflict-preservation.md).

## 4. Ten decisions that shaped the product

| # | Decision | Why it matters | ADR |
|---|---|---|---|
| 1 | Use a versioned observation envelope | Makes replay and provenance possible without re-querying a provider | [0002](../short-squeeze-core/docs/adr/0002-versioned-observation-envelope.md) |
| 2 | Keep missing distinct from zero | Prevents absence from becoming a confident score | [0004](../short-squeeze-core/docs/adr/0004-missing-versus-zero.md) |
| 3 | Make replay deterministic | A research result can be re-derived from recorded evidence | [0003](../short-squeeze-core/docs/adr/0003-deterministic-replay.md) |
| 4 | Preserve compatible conflicts | Two providers can disagree without one being silently selected | [0010](../short-squeeze-core/docs/adr/0010-conflict-preservation.md) |
| 5 | Treat short interest as a dated publication | Settlement date, effective time, and revisions are not interchangeable | [0011](../short-squeeze-core/docs/adr/0011-published-short-interest-availability.md)–[0013](../short-squeeze-core/docs/adr/0013-immutable-short-interest-revisions.md) |
| 6 | Separate SEC acceptance from the reporting period | A filing is knowable when it is accepted, not when the period ends | [0015](../short-squeeze-core/docs/adr/0015-acceptance-versus-reporting-period.md) |
| 7 | Compute metrics from completed bars, not current quotes | A quote is display evidence; a metric needs a closed observation window | [0023](../short-squeeze-core/docs/adr/0023-market-bar-availability.md), [0030](../short-squeeze-core/docs/adr/0030-point-in-time-market-metric-selection.md) |
| 8 | Keep rule outcomes independent | No composite score hides which rule failed or why | [0045](../short-squeeze-core/docs/adr/0045-rule-outcomes-remain-independent.md), [0048](../short-squeeze-core/docs/adr/0048-phase-3a-produces-no-composite-score.md) |
| 9 | Keep frozen research separate from the current screen | A fixed cohort and an ephemeral scanner answer different questions | [0049](../short-squeeze-core/docs/adr/0049-explicit-registered-research-cases.md), [0053](../short-squeeze-core/docs/adr/0053-synthetic-cases-are-excluded-from-historical-performance-analysis.md) |
| 10 | Calibrate descriptively, not optimize | The evidence did not justify tuning thresholds into a prediction | [0056](../short-squeeze-core/docs/adr/0056-phase-3c-statistics-are-descriptive-only.md), [0067](../short-squeeze-core/docs/adr/0067-phase-3b-detection-predicate-calibration-findings.md)–[0070](../short-squeeze-core/docs/adr/0070-adam-classification-threshold-calibration-findings.md) |

## 5. The empty-screen problem

The sanitized frozen fixture is deliberately fieldless. It preserves 13 real
research cases and 325 rule outcomes, but it does not contain the market inputs
needed to calculate current pressure or ignition. That is the correct choice for a
public artifact: it keeps the historical audit intact and leaks nothing.

It also produced a bad first impression. The frozen Scanner rendered a wall of
dashes. The methodology comparison rendered zero candidates. The screenshots were
honest and empty.

The fix was not to fabricate values in the frozen fixture. It was to add a clearly
separated **guided synthetic demo**:

- eight fictional tickers (`DEMO1`–`DEMO8`);
- deterministic synthetic prices, completed bars, short interest, borrow, float,
  headlines, filings, and sentiment;
- the **real** session, projection, 25-rule evaluator, methodology, and browser
  code paths;
- a loud banner on every screen and API payload;
- tests that assert the classification spread, the banner, the health entries, and
  that the frozen cases never contain synthetic rows.

The demo is a presentation fixture, not evidence. It runs with no network calls and
no provider credentials. The frozen research path is untouched. This is the
distinction the README and UI repeat: **synthetic current screen, real historical
research, never mixed.**

See [Guided synthetic demo](../short-squeeze-core/docs/GUIDED_DEMO.md) and
[`guided_demo.py`](../short-squeeze-core/apps/research_screener/guided_demo.py).

## 6. What the audits changed

Several review passes changed the system in ways that are more important than any
single feature:

1. **The release audit became a gate, not a checklist.** A public artifact that
   contains a private path, raw provider payload, or account identifier is a defect.
   The audit is exercised by its own tests and CI workflow.
2. **Current values cannot substitute for historical values.** A live quote cannot
   fill a frozen case's missing field; that would be hindsight leakage.
3. **A missing rule input does not fail the candidate.** The rule outcome is
   `UNKNOWN`, and the candidate's evidence coverage is reduced. The UI shows the
   missing cause instead of a red FAIL.
4. **Stale expectations were removed, not patched.** When a five-case freeze became
   a thirteen-case cohort, tests that encoded the old cohort were updated to assert
   the new totals rather than loosening the assertion.
5. **Environmental failures were made explicit.** The earlier verification run had
   73 failures caused by a missing git baseline, no IB Gateway, absent batch07
   data, and a stale freeze. Those are environment states, not product passes. The
   public suite uses synthetic providers; IBKR callback tests skip with a reason
   when the optional `ibapi` package is absent.

## 7. What failed, and what remains

- **Predictive validation is incomplete.** No forward outcome window has been
  acquired. The project does not claim the rules predict returns.
- **The frozen fixture cannot score current candidates.** Its rows remain
  `UNEVALUABLE`; the guided demo is explicitly synthetic and does not change that.
- **Live mode is not reproducible from this repository alone.** It needs provider
  credentials and entitlements. The code is provider-neutral; the data is not
  shipped.
- **The public demo URL is not part of this repository.** A hosted demo is not
  advertised unless its health endpoint is verified. Local startup is the supported
  path.
- **Calibration is descriptive.** The ADRs record where thresholds were inspected;
  they do not claim an optimized policy or out-of-sample performance.

## 8. What I would do next

1. Acquire a preregistered forward outcome window and publish the acquisition plan
   before looking at outcomes, as [ADR 0059](../short-squeeze-core/docs/adr/0059-acquisition-plans-are-preregistered-before-outcome-review.md)
   requires.
2. Add a second real research cohort with the market fields preserved in a private
   artifact, then publish only the sanitized aggregate.
3. Run a deployment smoke test against a verified health endpoint before linking a
   hosted demo.
4. Keep the guided demo frozen as a fixture; version its profiles when the UI
   changes so screenshots remain reproducible.

## 9. Reading map

| If you want to understand… | Read |
|---|---|
| The evidence model | [`truth.py`](../short-squeeze-core/apps/research_screener/truth.py), ADRs 0002–0010 |
| The 25-rule evaluator | [`evaluation/`](../short-squeeze-core/src/squeeze_core/evaluation/), ADRs 0045–0048 |
| The methodology layer | [`methodologies/`](../short-squeeze-core/apps/research_screener/methodologies/), ADRs 0067–0070 |
| The frozen/current separation | [`snapshot.py`](../short-squeeze-core/apps/research_screener/snapshot.py), ADRs 0049–0053 |
| The guided demo | [`guided_demo.py`](../short-squeeze-core/apps/research_screener/guided_demo.py), [`GUIDED_DEMO.md`](../short-squeeze-core/docs/GUIDED_DEMO.md) |
| The public boundary | [`release_audit.py`](../short-squeeze-core/tools/release_audit.py), ADRs 0044, 0060, 0065 |
