# Architecture decision index

Seventy decisions, grouped by the problem they resolve. Each record states the
context, the decision, the consequences, and the alternatives that were rejected.
Numbers are stable identifiers; the groups are only a reading aid.

The recurring constraint is simple: **a missing observation is not a zero, a failed
rule is not a missing rule, and a frozen research case is not a current candidate.**

## 0001–0010 · Core evidence model and adapter boundary

The field envelope, deterministic replay, missing-versus-zero, and the provider-neutral boundary.

| ADR | Decision |
|---|---|
| [0001](0001-clean-parallel-core.md) | Clean Parallel Core |
| [0002](0002-versioned-observation-envelope.md) | Versioned Observation Envelope |
| [0003](0003-deterministic-replay.md) | Deterministic Replay |
| [0004](0004-missing-versus-zero.md) | Missing Versus Zero |
| [0005](0005-offline-adapter-boundary.md) | Offline Adapter Boundary |
| [0006](0006-point-in-time-normalization-context.md) | Explicit Point-in-Time Normalization Context |
| [0007](0007-provider-units-and-missing-values.md) | Explicit Provider Units and Missing Values |
| [0008](0008-provider-neutral-market-snapshot.md) | Provider-Neutral Market Snapshot |
| [0009](0009-cross-source-evidence-without-scoring.md) | Cross-Source Evidence Without Scoring |
| [0010](0010-conflict-preservation.md) | Preserve Compatible Evidence Conflicts |

## 0011–0022 · Point-in-time source semantics

Short interest, SEC filings, halts, and news each carry their own availability and revision rules.

| ADR | Decision |
|---|---|
| [0011](0011-published-short-interest-availability.md) | Published Short-Interest Availability |
| [0012](0012-settlement-date-versus-effective-time.md) | Settlement Date Versus Effective Time |
| [0013](0013-immutable-short-interest-revisions.md) | Immutable Short-Interest Revisions |
| [0014](0014-sec-filing-public-availability.md) | SEC Filing Public Availability |
| [0015](0015-acceptance-versus-reporting-period.md) | SEC Acceptance Versus Reporting Period |
| [0016](0016-immutable-sec-amendments.md) | Immutable SEC Amendments |
| [0017](0017-trading-halt-public-availability.md) | Trading-Halt Public Availability |
| [0018](0018-scheduled-versus-actual-resumption.md) | Scheduled Versus Actual Resumption |
| [0019](0019-immutable-halt-lifecycle-updates.md) | Immutable Halt Lifecycle Updates |
| [0020](0020-news-publication-and-receipt-availability.md) | News Publication and Receipt Availability |
| [0021](0021-explicit-symbol-association-only.md) | Explicit News Symbol Association Only |
| [0022](0022-immutable-news-updates-without-semantic-deduplication.md) | Immutable News Updates Without Semantic Deduplication |

## 0023–0040 · Market data, metrics, and readiness

Bars, quotes, derived metrics, units, and the difference between readiness diagnostics and scoring.

| ADR | Decision |
|---|---|
| [0023](0023-market-bar-availability.md) | Market-Bar Publication, Receipt, and Effective Availability |
| [0024](0024-partial-completed-and-corrected-bars.md) | Immutable Partial, Completed, and Corrected Bars |
| [0025](0025-session-aware-bar-evidence-without-indicators.md) | Session-Aware Bar Evidence Without Indicators |
| [0026](0026-trade-quote-availability.md) | Trade and Quote Availability |
| [0027](0027-sequence-scope-and-out-of-order-evidence.md) | Sequence Scope and Out-of-Order Evidence |
| [0028](0028-crossed-and-locked-quotes-without-signals.md) | Crossed and Locked Quotes Without Signals |
| [0029](0029-derived-metrics-are-not-provider-observations.md) | Derived Metrics Are Not Provider Observations |
| [0030](0030-point-in-time-market-metric-selection.md) | Point-in-Time Market-Metric Selection Reuses `evidence.bars` |
| [0031](0031-volume-baseline-without-relative-volume.md) | Volume Baseline Without Relative Volume |
| [0032](0032-normalized-metrics-remain-descriptive.md) | Normalized Metrics Remain Descriptive |
| [0033](0033-decimal-population-standard-deviation.md) | Decimal Population Standard Deviation |
| [0034](0034-target-exclusion-from-normalization-baselines.md) | Target Exclusion From Normalization Baselines |
| [0035](0035-published-short-interest-age-remains-explicit.md) | Published Short-Interest Age Remains Explicit |
| [0036](0036-days-to-cover-uses-explicit-daily-volume-baseline.md) | Days to Cover Uses an Explicit Daily Volume Baseline |
| [0037](0037-borrow-fee-points-versus-relative-percent-change.md) | Borrow-Fee Percentage Points Versus Relative Percentage Change |
| [0038](0038-readiness-means-input-contract-sufficiency.md) | Readiness Means Input-Contract Sufficiency, Not Trading Readiness |
| [0039](0039-evidence-age-dimensions-remain-separate.md) | Evidence-Age Dimensions Remain Separate and Unmixed |
| [0040](0040-readiness-diagnostics-do-not-score-candidates.md) | Readiness Diagnostics Do Not Score Candidates |

## 0041–0055 · Research validity, frozen cases, and Phase 3A/3B

Preregistration, independent rule outcomes, provisional detection, and separation of frozen research from live screens.

| ADR | Decision |
|---|---|
| [0041](0041-original-platform-remains-a-frozen-baseline.md) | The original platform remains a frozen baseline |
| [0042](0042-methodology-validation-is-distinct-from-outcome-confirmation.md) | Methodology validation is distinct from outcome confirmation |
| [0043](0043-bounded-detection-time-requires-multiple-as-of-replays.md) | Bounded detection time requires multiple as-of replays |
| [0044](0044-public-validation-exports-redact-private-provenance.md) | Public validation exports redact private provenance |
| [0045](0045-rule-outcomes-remain-independent.md) | Rule outcomes remain independent |
| [0046](0046-momentum-discovery-is-not-short-pressure-confirmation.md) | Momentum discovery is not short-pressure confirmation |
| [0047](0047-missing-evidence-does-not-fail-a-candidate-rule.md) | Missing evidence does not fail a candidate rule |
| [0048](0048-phase-3a-produces-no-composite-score.md) | Phase 3A produces no composite score |
| [0049](0049-explicit-registered-research-cases.md) | Phase 3B uses explicit registered cases |
| [0050](0050-research-detection-remains-provisional.md) | Research detection remains provisional |
| [0051](0051-partial-outcomes-prove-crossings-not-absence.md) | Partial outcomes prove crossings, not absence |
| [0052](0052-original-platform-status-is-independent.md) | Original-platform status is independent |
| [0053](0053-synthetic-cases-are-excluded-from-historical-performance-analysis.md) | Synthetic cases are excluded from historical analysis |
| [0054](0054-repeated-symbol-boundaries-are-not-independent-observations.md) | Repeated symbol boundaries are not independent observations |
| [0055](0055-earliest-boundary-selection-is-outcome-blind.md) | Earliest boundary selection is outcome-blind |

## 0056–0065 · Statistics, acquisition, and Phase 3C/3D

Descriptive statistics, undefined denominators, outcome-blind acquisition plans, and the release boundary.

| ADR | Decision |
|---|---|
| [0056](0056-phase-3c-statistics-are-descriptive-only.md) | Phase 3C statistics are descriptive only |
| [0057](0057-zero-denominator-rates-remain-undefined.md) | Zero-denominator rates remain undefined |
| [0058](0058-phase-3c-does-not-optimize-policies-or-thresholds.md) | Phase 3C does not optimize policies or thresholds |
| [0059](0059-acquisition-plans-are-preregistered-before-outcome-review.md) | Acquisition plans are preregistered before outcome review |
| [0060](0060-outcome-artifacts-remain-separate.md) | Outcome artifacts remain separate |
| [0061](0061-missing-historical-evidence-is-never-fabricated.md) | Missing historical evidence is never fabricated |
| [0062](0062-current-values-cannot-substitute-for-historical-values.md) | Current values cannot substitute for historical values |
| [0063](0063-excluded-attempts-remain-in-the-ledger.md) | Excluded attempts remain in the ledger |
| [0064](0064-unique-security-identity-is-the-empirical-unit.md) | Unique security identity is the empirical unit |
| [0065](0065-phase-3d-does-not-optimize-prior-policies.md) | Phase 3D does not optimize prior policies |

## 0066–0070 · Calibration findings

What the calibration work found — including where the evidence did not support a stronger claim.

| ADR | Decision |
|---|---|
| [0066](0066-ibkr-unknown-bar-semantics-are-accepted-with-provenance.md) | IBKR UNKNOWN bar semantics are accepted with provenance |
| [0067](0067-phase-3b-detection-predicate-calibration-findings.md) | Phase 3B detection-predicate calibration findings |
| [0068](0068-phase-3b-outcome-label-calibration-findings.md) | Phase 3B outcome-label calibration findings |
| [0069](0069-adam-evidence-gated-prime-calibration-findings.md) | Adam Evidence-Gated Prime v1 calibration findings |
| [0070](0070-adam-classification-threshold-calibration-findings.md) | Adam classification threshold calibration findings |

## Reading paths

- **Start with the evidence model:** [0002](0002-versioned-observation-envelope.md), [0004](0004-missing-versus-zero.md), [0003](0003-deterministic-replay.md), [0010](0010-conflict-preservation.md).
- **Then the source semantics:** [0011](0011-published-short-interest-availability.md) through [0022](0022-immutable-news-updates-without-semantic-deduplication.md).
- **Then the evaluation boundary:** [0045](0045-rule-outcomes-remain-independent.md), [0047](0047-missing-evidence-does-not-fail-a-candidate-rule.md), [0048](0048-phase-3a-produces-no-composite-score.md).
- **Then the calibration honesty:** [0067](0067-phase-3b-detection-predicate-calibration-findings.md) through [0070](0070-adam-classification-threshold-calibration-findings.md).

The product-level narrative is in [../../../docs/CASE_STUDY.md](../../../docs/CASE_STUDY.md).
