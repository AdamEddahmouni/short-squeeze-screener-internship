# Portfolio captures

These images are browser captures of the running application, not recreated
mockups. They were taken from the guided synthetic demo because the sanitized
frozen fixture deliberately has no market fields and therefore renders
`UNEVALUABLE` rows.

## Capture setup

| Item | Value |
|---|---|
| Date | 2026-11-29 |
| Application | Short Squeeze Research Screener 0.16.0 |
| Mode | `FROZEN_DEMO` with `--guided-demo` |
| Data | Synthetic, fictional tickers `DEMO1`–`DEMO8` |
| Server | `127.0.0.1:3000`, bound to `0.0.0.0` for the cloud preview |
| Browser | Chromium via the Freebuff cloud browser |
| Viewport | Static: 1440 CSS px; walkthrough: 992 CSS px |
| Command | see below |

```bash
cd short-squeeze-core
GUIDED_DEMO=1 HOST=0.0.0.0 SQUEEZE_APP_MODE=FROZEN_DEMO \
  python -m apps.research_screener \
  --mode FROZEN_DEMO --guided-demo --no-browser --port 3000
```

## Images

| File | Route | What it shows |
|---|---|---|
| [`guided-demo-walkthrough.gif`](assets/guided-demo-walkthrough.gif) | `/` → `/advanced` | Six-frame 992 × 808 walkthrough at 1:1 scale: Scanner, `DEMO1` detail drawer, methodology comparison plot and table (two scroll positions), research summary panels (two scroll positions) |
| [`guided-scanner.png`](assets/guided-scanner.png) | `/` | Scanner with 8 synthetic candidates, classification spread, pinned right classification column, synthetic banner, synthetic provider label |
| [`guided-methodology-comparison.png`](assets/guided-methodology-comparison.png) | `/advanced` → Methodology Comparison | Pressure/ignition landscape: 6 plotted, 2 unplotted because a dimension is missing; comparison table (scrollable; first five columns visible) with `UNEVALUABLE` rows preserved |
| [`guided-candidate-detail.png`](assets/guided-candidate-detail.png) | `/` → DEMO1 | Detail drawer with short pressure, ignition, headlines, sentiment, and the synthetic notice |
| [`guided-field-provenance.png`](assets/guided-field-provenance.png) | `/advanced` → DEMO1 | Per-field provenance: provider, event time, receipt time, freshness, evidence ID, readiness, admissibility |
| [`guided-research-summary.png`](assets/guided-research-summary.png) | `/advanced` → Research Summary | Real frozen research (13 cases, 325 rule/case evaluations, 97 PASS / 20 FAIL / 208 UNKNOWN) beside the synthetic current screen, explicitly separated |

## Presentation notes

- Static captures use a 1440 CSS-pixel viewport at 1:1 scale, with no page zoom.
  The scanner is a full-page capture; the comparison, provenance and summary are
  element captures. The provenance image is the top of the detail panel from
  snapshot through short-pressure evidence.
- The comparison table is wider than the 1440 px capture and scrolls horizontally.
  The image shows the first five column headers, ending with `Why Listed`; that
  column's values are clipped by the viewport, and the remaining columns are
  available by scrolling. The pressure/ignition landscape is the chart above the
  table.
- No text, number, row, or banner was edited, added, or retouched after capture.
  The walkthrough GIF is a straight frame sequence from one Playwright session at
  1:1 scale: 992 × 808 px, six frames at 2.0 s, no overlays, transitions, or added
  captions. Views taller than the frame are shown in two scroll positions.
- The Scanner frame ends at the last table row, before the news panel, so no empty
  strip sits under the table.
- For the three scrolled comparison and summary-top frames, the application's own
  synthetic banner was pinned to the top of the viewport during capture. The final
  summary frame starts below the banner and carries the panel-level `Panel 2 is the
  GUIDED SYNTHETIC DEMO …` notice instead, so the two banners never overlap. No
  banner text was modified.
- Every static image and walkthrough frame carries the application's synthetic or
  experimental notice. The scanner, drawer, provenance and walkthrough frames 1–5
  show the GUIDED SYNTHETIC DEMO notice (page banner or detail-panel banner); the
  comparison capture shows the panel's EXPERIMENTAL RESEARCH CLASSIFICATION
  disclaimer; the research summary and walkthrough frame 6 show the panel-level
  Panel 2 GUIDED SYNTHETIC DEMO notice.
- The frozen research panel is labeled as real historical research and is never
  combined with the synthetic panel.

## Machine-readable provenance

[`capture-evidence.json`](capture-evidence.json) records the application mode,
symbols, routes, browser, viewport/zoom, and the invariants asserted at capture
time.
