# Light Dashboard

## Problem Statement

Visitors need to compare French fuel prices and regional differences on a readable light dashboard using the local archive.

## Out of Scope

The first delivery covers the Dashboard. The user will review its running appearance before the theme is applied to the other pages.

## Assumptions & Open Questions

| Decision | Choice | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Identity | Black Efrei logo with transparent background | Recognizable on a light sidebar | Yes |
| Typography | Sans serif throughout | User selected the second option | Yes |
| Palette | Green controls and active navigation, consistent fuel colors, blue/red geographic differences | Separate actions, fuel identities and benchmark direction | Yes |
| Delivery | Dashboard with actual local data first | User wants to review it before rollout | Yes |

User decisions on 2026-11-29: "1. noire 2 - seconde 3 - ok 4- oui"

**Open questions:** none.

## User Stories

### P1: Compare actual prices on the light Dashboard

**Acceptance Criteria**

1. WHEN the Dashboard opens THEN it SHALL show a light canvas, black Efrei logo on transparent background, sans-serif typography and green active navigation and update action.
2. WHEN all fuels are selected THEN the Dashboard SHALL display six locally calculated prices in €/L with matching fuel colors in the price trend legend.
3. WHEN a visitor changes a filter THEN the Dashboard SHALL preserve the existing analytical scope and show historical monthly trends beside metropolitan regional differences with a blue-to-red scale centered on zero.
4. WHEN the lower panels display results THEN the Dashboard SHALL show monthly increases in percent and identify the availability snapshot date independently of the historical period.
5. WHEN the viewport narrows THEN the Dashboard SHALL reflow its filters, indicators and charts with readable labels and accessible controls.

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| HOME-01 | P1 appearance | Specify | Pending |
| HOME-02 | P1 fuel comparison | Specify | Pending |
| HOME-03 | P1 historical comparison | Specify | Pending |
| HOME-04 | P1 increases and availability | Specify | Pending |
| HOME-05 | P1 responsive layout | Specify | Pending |

**Approved**: 2026-11-29 - user: "oui"
