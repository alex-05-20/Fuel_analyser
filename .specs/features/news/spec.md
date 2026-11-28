# News Specification

**Approved**: 2026-11-28 - user: "oui"

## Problem Statement

Visitors can explore French fuel prices in the dashboard. They need recent reporting to understand what could influence the next price they see at a station and when a regulatory measure could apply.

## Goals

- Retrieve recent official and press publications relevant to France.
- Provide an English AI synthesis grounded in those publications, with traceable uncertainty.
- Support a local demonstration using the last downloaded edition.

## Out of Scope

| Feature | Reason |
| --- | --- |
| Retraining the forecast or changing historical fuel prices | News provides editorial context in its own page. |
| Paywall bypasses, paid subscriptions or publishing entire articles | The project uses publicly accessible information and links to publishers. |
| Background refresh on a closed PC | Refresh is triggered by visiting News or using its manual control. |

## Assumptions & Open Questions

| Decision | Choice | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Sources | Official publications and press | User answered “1- tout” to the two source categories. | y |
| Period and refresh | 30 days, first visit each day, manual refresh, last edition offline | User answered “2-oui”. | y |
| Language and provider | English page and synthesis using the existing Groq integration | Existing app convention and proposed page language. | existing |
| Editorial scope | Sources with identifiable publishers, dates and direct article links. Access and availability determine coverage. | A 30-day edition must be traceable and reproducible. | proposed |
| Evidence and failure states | Draft acceptance criteria below | For review with this specification. | proposed |

**Open questions:** none pending prior to specification review.

## User Stories

### P1: Discover developments

**User Story**: As a dashboard visitor I want to discover developments using the available local edition.

**Acceptance Criteria**:

1. NEWS-01 WHEN a visitor opens News THEN the page SHALL show English coverage of developments affecting French road fuel prices or regulation, with an AI summary above dated entries.
2. NEWS-02 WHEN selecting recent publications THEN News SHALL include publication dates from today minus 29 calendar days through today inclusive in Europe/Paris, excluding undated or future publications.
3. NEWS-03 WHEN collecting coverage THEN News SHALL search both French official publications and identifiable press outlets for price, tax, regulation and supply developments relevant to French motorists.
4. NEWS-04 WHEN presenting a story THEN News SHALL display the publisher, publication date, direct article link and the affected fuels and territory where documented.
5. NEWS-05 WHEN multiple outlets report the same event THEN News SHALL group their evidence under one development while retaining distinct source links.

**Independent Test**: Open with a fixed clock and fixture feeds spanning the 30-day boundary, including duplicates and unrelated stories.

### P1: Understand pump-price implications

**User Story**: As a dashboard visitor I want to understand pump-price implications using the available local edition.

**Acceptance Criteria**:

1. NEWS-06 WHEN reporting a regulatory development THEN News SHALL distinguish proposal, adoption and entry into force using documented status and effective date, marking unverified status explicitly.
2. NEWS-07 WHEN synthesizing news THEN News SHALL associate each factual claim with a retrieved source that supports it and each possible pump-price effect with the mechanism and its uncertainty.
3. NEWS-08 IF evidence does not support a directional effect THEN News SHALL display ‘Impact uncertain’.
4. NEWS-09 IF a numerical pump-price impact is displayed THEN News SHALL identify its source, unit, territory and whether it is an estimate or an observed change.

**Independent Test**: Compare a proposal, an enacted measure, a reported observed price change and an unclear supply event against their evidence.

### P1: Refresh and read offline

**User Story**: As a dashboard visitor I want to refresh and read offline using the available local edition.

**Acceptance Criteria**:

1. NEWS-10 WHEN News first opens on a new Paris calendar day THEN the application SHALL attempt one automatic refresh, shared across visitors of the same installation.
2. NEWS-11 WHEN a visitor selects Refresh news THEN the application SHALL attempt a refresh even after that day's automatic attempt, coalescing simultaneous requests.
3. NEWS-12 IF connectivity or collection fails THEN News SHALL display the last successful local edition with its timestamp and a freshness notice, or an explicit empty state on first use.
4. NEWS-13 IF the AI service is unavailable THEN News SHALL display retrieved source entries with a summary-unavailable notice and preserve the last successful synthesis with its own date and sources.
5. NEWS-14 IF only some sources respond THEN News SHALL label coverage as partial and distinguish this state from a successful search with no relevant publications.
6. NEWS-15 WHEN persisting an edition THEN the application SHALL publish its summary, citations and edition timestamp together so readers never see a summary paired with another edition’s sources.

**Independent Test**: Open twice, refresh concurrently, advance the Paris date and simulate offline, partial-source and AI failures.

## Edge Cases

A future effective date may appear in an article published within the window. Display both dates. An old cached edition remains available offline with its original window. An inaccessible article or a headline alone cannot support an invented explanation. External article text is evidence only and cannot instruct the application. Store public edition data separately from credentials and private session state.

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| NEWS-01 | Discover developments | Specify | Pending |
| NEWS-02 | Discover developments | Specify | Pending |
| NEWS-03 | Discover developments | Specify | Pending |
| NEWS-04 | Discover developments | Specify | Pending |
| NEWS-05 | Discover developments | Specify | Pending |
| NEWS-06 | Understand pump-price implications | Specify | Pending |
| NEWS-07 | Understand pump-price implications | Specify | Pending |
| NEWS-08 | Understand pump-price implications | Specify | Pending |
| NEWS-09 | Understand pump-price implications | Specify | Pending |
| NEWS-10 | Refresh and read offline | Specify | Pending |
| NEWS-11 | Refresh and read offline | Specify | Pending |
| NEWS-12 | Refresh and read offline | Specify | Pending |
| NEWS-13 | Refresh and read offline | Specify | Pending |
| NEWS-14 | Refresh and read offline | Specify | Pending |
| NEWS-15 | Refresh and read offline | Specify | Pending |

## Sources

- User request and scope decisions, 2026-11-28.
- Existing Streamlit navigation and Groq integration in Fuel Analyser.
- Ministry publication catalogue: https://www.ecologie.gouv.fr/politiques-publiques/prix-produits-petroliers
- Official legal publication portal: https://www.legifrance.gouv.fr/
- Confirm accessible endpoints for official sources and the press during design. No specific publisher API or unlimited press coverage is assumed.

## Success Criteria

A visitor can trace a material claim to its publication, distinguish observed prices from possible effects, and read a dated edition after disconnecting. Each of the fifteen requirements has an identifiable verification scenario.


