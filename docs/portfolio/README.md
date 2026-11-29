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
| [`guided-demo-walkthrough.gif`](assets/guided-demo-walkthrough.gif) | `/` → `/advanced` | Six-frame walkthrough at one page scale: Scanner, `DEMO1` detail drawer, methodology comparison plot and table (two scroll positions), research summary panels (two scroll positions) |
| [`guided-scanner.png`](assets/guided-scanner.png) | `/` | Scanner with 8 synthetic candidates, classification spread, synthetic banner, synthetic provider label |
| [`guided-methodology-comparison.png`](assets/guided-methodology-comparison.png) | `/advanced` → Methodology Comparison | Pressure/ignition landscape: 6 plotted, 2 unplotted because a dimension is missing; comparison table with `UNEVALUABLE` rows preserved |
| [`guided-candidate-detail.png`](assets/guided-candidate-detail.png) | `/` → DEMO1 | Detail drawer with short pressure, ignition, headlines, sentiment, and the synthetic notice |
| [`guided-field-provenance.png`](assets/guided-field-provenance.png) | `/advanced` → DEMO1 | Per-field provenance: provider, event time, receipt time, freshness, evidence ID, readiness, admissibility |
| [`guided-research-summary.png`](assets/guided-research-summary.png) | `/advanced` → Research Summary | Real frozen research (13 cases, 325 rule/case evaluations, 97 PASS / 20 FAIL / 208 UNKNOWN) beside the synthetic current screen, explicitly separated |

## Presentation notes

- The Scanner capture uses 84% browser page zoom and the comparison capture uses
  80% so the full classification table fits the 992 CSS-pixel preview viewport.
  The application itself is unchanged; the zoom is a capture convenience.
- The comparison table is wider than the preview viewport and scrolls horizontally at normal zoom. The capture shows the classification, why-listed, pressure, ignition, and coverage columns; the remaining columns are available by scrolling.
- No text, number, row, or banner was edited, added, or retouched after capture.
  The walkthrough GIF is a straight frame sequence from one Playwright session at
  a constant 80% page scale: 992 × 544 px, six frames at 2.0 s, no overlays,
  transitions, or added captions. Views taller than the frame are shown in two
  scroll positions at that same scale rather than zoomed out.
- The Scanner frame is cropped at the last table row, so no empty strip sits under
  the table.
- For the four scrolled frames, the application's own synthetic banner was pinned
  to the top of the viewport during capture so it stays visible. Its text is
  unmodified and no other layout was changed.
- The synthetic banner is visible in every static image and every walkthrough
  frame. The scrolled frames also keep their own notices: `DESCRIPTIVE RESEARCH
  LANDSCAPE — EXPERIMENTAL RESEARCH CLASSIFICATION` and `Panel 2 is the GUIDED
  SYNTHETIC DEMO … never combined`.
- The frozen research panel is labeled as real historical research and is never
  combined with the synthetic panel.

## Machine-readable provenance

[`capture-evidence.json`](capture-evidence.json) records the application mode,
symbols, routes, browser, viewport/zoom, and the invariants asserted at capture
time.
