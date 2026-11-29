# Dashboard pilot verification

## Checks

| Check | Test | Verdict |
| --- | --- | --- |
| C1 | test_shell and browser computed styles for active navigation, logo and action | Pass |
| C2 | test_prices and six rendered labels checked against day-weighted local archive totals and Plotly colors | Pass |
| C3 | test_filters and browser selecting E10 then 2025, checking twelve months and symmetric map bounds | Pass |
| C4 | test_snapshot and browser comparison of snapshot caption before and after year change, percentage ranking axis | Pass |
| C5 | test_reflow and browser bounds at 390 pixels, 319-pixel plots in non-overlapping rows | Pass |

## Findings

| Finding | Closed |
| --- | --- |
| Independent review identified insufficient evidence from CSS text and fixture-only tests. Live desktop and narrow-screen checks supplemented the suite and revealed control contrast issues. | c18b353 |
