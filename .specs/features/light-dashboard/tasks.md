# Light Dashboard Tasks

**Build**: none - Python application with unittest discovery and no separate build step.
**Run home**: `python -B -m unittest discover -s tests -p 'test_light_dashboard*.py' -v`

## Test Coverage Matrix

README and tests/test_home.py use unittest and Streamlit AppTest. Cover each approved criterion and inspect the running app with the local archive.

| Layer | Required test | Coverage | Location | Gate |
| --- | --- | --- | --- | --- |
| Dashboard | Integration and rendered UI | Data, theme, responsiveness, filter scope and dated snapshot | tests/test_light_dashboard*.py | Full |

## Gate Check Commands

| Gate | Command |
| --- | --- |
| Quick | `python -B -m unittest discover -s tests -p 'test_light_dashboard*.py' -v` |
| Full | `python -B -m unittest discover -s tests -v` |

## Execution Plan

T1 → T2 → T3

## Task Breakdown

### T1: Light Dashboard shell

**What**: Show the existing Efrei artwork in black on a transparent background, sans-serif navigation and green actions on the Dashboard.
**Where**: app.py and dashboard presentation styles
**Depends on**: None
**Requirement**: HOME-01
**Done when**:

- [x] Show the existing Efrei artwork in black on a transparent background, sans-serif navigation and green actions on the Dashboard.
- [x] Corresponding checks pass.

**Tests**: Integration or browser checks covering HOME-01.
**Gate**: Quick

### T2: Price indicators and historical plots

**What**: Match labels and line colors across six real price indicators. Apply the light chart palette to the trend plot and regional benchmark while preserving the four filter scopes.
**Where**: src/analytics/home_view.py and dashboard figure styling
**Depends on**: T1
**Requirement**: HOME-02, HOME-03
**Done when**:

- [x] Match labels and line colors across six real price indicators. Apply the light chart palette to the trend plot and regional benchmark while preserving the four filter scopes.
- [x] Corresponding checks pass.

**Tests**: Integration or browser checks covering HOME-02, HOME-03.
**Gate**: Quick

### T3: Snapshot and responsive layout

**What**: Distinguish the dated availability snapshot from filtered percentage increases. Reflow the grid and verify the running Dashboard at desktop and narrow widths.
**Where**: Dashboard panel layout and responsive styles
**Depends on**: T2
**Requirement**: HOME-04, HOME-05
**Done when**:

- [x] Distinguish the dated availability snapshot from filtered percentage increases. Reflow the grid and verify the running Dashboard at desktop and narrow widths.
- [x] Corresponding checks pass.

**Tests**: Integration or browser checks covering HOME-04, HOME-05.
**Gate**: Full

## Checks

**C1** - Black Efrei artwork, light surfaces, sans-serif text and green active controls are visible (HOME-01, AC 1)
Proof: run home | test_shell ok

**C2** - Six real-data prices match the six series and their colors (HOME-02, AC 2)
Proof: run home | test_prices ok

**C3** - A filter change updates the scoped trends and regional benchmark with zero-centered scale (HOME-03, AC 3)
Proof: run home | test_filters ok

**C4** - Increases use percentages and availability shows its snapshot date (HOME-04, AC 4)
Proof: run home | test_snapshot ok

**C5** - Small screens reflow charts, prices and controls without clipping (HOME-05, AC 5)
Proof: run home | test_reflow ok

## Handoff

**Dispatched:** Independent Verifier at 5f0e5ca, returned.
**Walked:** Dashboard at localhost:8765 with 2007�2026 local archives. Four plots at 1560 px. At 390 px charts stack at 319 px with no horizontal overflow.


**Approved**: 2026-11-29 - user: "oui"
