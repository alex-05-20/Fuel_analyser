# Hakunaviz Data Assistant Specification

**Approved**: 2026-11-28 - user: "oui"

## Problem Statement

Hakunaviz currently translates a request into one of six predefined charts and does not answer analytical questions conversationally. It must let visitors question the actual local fuel-price dataset, receive evidence-based answers, create appropriate visualizations, inspect station-level facts, and request forecasts from the existing model.

## Goals

- [ ] Answer supported French- and English-language questions using the local current snapshot and historical archives, with calculations performed locally.
- [ ] Create one or more appropriate Plotly visualizations from a natural-language request and explain the resulting data.
- [ ] Support all fields present in the current snapshot and historical archives, including station, price, availability, service, schedule, outage, closure, source, quality, geographic, and road-type information, without inventing missing fields or values.

## Out of Scope

| Feature | Reason |
| --- | --- |
| Adding non-fuel datasets or external political/economic sources | The project is constrained to the approved fuel-price source; its records cannot establish outside causes. |
| Generating or executing arbitrary Python or SQL from the language model | Queries must be constrained and run against the project's existing local files. |
| Replacing or retraining the forecasting model | Hakunaviz will call the existing prediction workflow only. |
| Redesigning other Streamlit pages or changing data-cleaning rules | This feature is the Hakunaviz assistant experience and its data-query path. |

## Assumptions & Open Questions

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Data boundary | Query all fields available in the cleaned current and historical files; fields absent in a specific archive remain unavailable. | User confirmed all available fields, including services, schedules, and outages; historical schemas differ by year. | y |
| Geographic depth | Support France, region, department, and individual stations where the relevant fields exist. | User confirmed station-level analysis. | y |
| Forecasting | Use the existing model and its 12-month horizon; do not create a new model. | User confirmed Hakunaviz may use the existing prediction model. | y |
| Answer format | Provide a written answer; add charts when requested or when the question asks for trends, comparisons, rankings, distributions, or geographic patterns. | User confirmed written answers with charts when requested or useful; this makes “useful” testable. | y |
| Multiple visualizations | Return one appropriate chart when useful, or one chart for each analytical angle explicitly requested. | User confirmed multiple views for multi-angle questions. | y |
| Language | Answer in the language of the user's question, French or English. | User confirmed. | y |
| Session context | Keep conversation context and saved charts for the current Streamlit session only; a fresh conversation clears context, while saved charts remain available for that session. | User confirmed session-only context and session-only saved charts; fresh-conversation behavior is the default for the existing New chart control. | y |
| External AI service | Keep the existing Groq integration. Send the question and only the query result fields required to formulate the answer; station details may be sent when needed for a station-level answer. Never upload the complete local archives. | User confirmed that precise station details may be sent to Groq if needed. | y |
| User disclosure | Explain before question submission that the prompt and relevant query results may be sent to Groq; clarify that the full local files are not sent. | Required for transparency given the confirmed external data flow. | y |
| Nested source fields | Parse structured JSON fields only where valid; preserve/report malformed or absent values as unavailable. Do not infer missing service, schedule, or outage values. | The source files include nested JSON and year-specific gaps. | y |
| Existing request bounds | Retain the 2,000-character prompt limit, 10-second per-session cooldown, and 40-second provider timeout unless implementation evidence requires a safe adjustment. | These are the current limits and make the external call bounded. | y |
| Station result display | Show all matching station records in a scrollable table. | User selected this display. | y |
| Raw question logging | Do not add durable logs of prompts, station results, or assistant answers. | Conversation and saved-chart data are session-only; no logging use case was requested. | y |

**Open questions:** none - all resolved or logged above.

## User Stories

### P1: Ask questions about the fuel dataset ⭐ MVP

**User Story**: As a visitor, I want to ask questions in natural French or English about the fuel dataset so that I can obtain accurate answers without manually building every analysis.

**Why P1**: Conversational data analysis is the core purpose of Hakunaviz.

**Acceptance Criteria**:

1. HAK-01 WHEN a visitor submits a question THEN the system SHALL interpret it into a validated query plan and run the calculation against local cleaned files with Pandas.
2. HAK-02 The system SHALL answer questions using all fields present in the current snapshot or selected historical archive, including prices, timestamps, station metadata, location, road type, availability, services, schedules, outages, closures, source metadata, and quality flags when present.
3. HAK-03 WHEN a requested field is absent from the selected file or period THEN the system SHALL identify it as unavailable and SHALL NOT substitute an invented value.
4. HAK-04 WHEN a question requests filters or grouping THEN the system SHALL support available fuel, date/month/year, road type, region, department, city, postal code, and station fields.
5. HAK-05 WHEN a question requests a station-level result THEN the system SHALL show all matching station records in a scrollable table.
6. HAK-06 WHEN a query has valid local results THEN the system SHALL provide a written answer in the language of the question and include applicable units, period, and data coverage.
7. HAK-07 The system SHALL ensure that every numeric claim in its written answer is present in or directly calculable from the local query result.
8. HAK-08 IF the question cannot be answered from the available fuel dataset THEN the system SHALL state the limitation or ask a focused clarification and SHALL NOT invent a result or causal explanation.
9. HAK-09 The system SHALL not generate or execute model-supplied Python or SQL; all data access SHALL use a validated query plan and the project's local Pandas processing.
10. HAK-10 WHEN a visitor submits a follow-up question in the same conversation THEN the system SHALL use the preceding turns in that Streamlit session as context without accessing another visitor's session.
11. HAK-11 WHEN the visitor selects New chart THEN the system SHALL clear the current conversation context and result while retaining charts saved during the current session.

**Independent Test**: Ask a French and an English question about a known price period, a station field, and a field absent in one archive; confirm the returned values match local calculations, missing fields are reported, and a follow-up uses only the current session's context.

### P1: Create evidence-based visualizations ⭐ MVP

**User Story**: As a visitor, I want Hakunaviz to choose suitable charts from my question so that trends, comparisons, rankings, distributions, and geographic patterns are visible without being limited to six hard-coded chart requests.

**Why P1**: Visual analysis is a core project requirement and is the main current limitation.

**Acceptance Criteria**:

1. HAK-12 WHEN a visitor explicitly requests a visualization THEN the system SHALL return a Plotly chart whose visual form is compatible with the requested analytical operation and returned data types.
2. HAK-13 WHEN a question asks for a time trend, comparison, ranking, distribution, or geographic pattern without naming a chart THEN the system SHALL return an appropriate chart in addition to its written answer.
3. HAK-14 WHEN a question explicitly requests multiple analytical angles THEN the system SHALL return one chart for each requested angle.
4. HAK-15 WHEN a chart is displayed THEN the system SHALL show its title, relevant measure and unit, applied filters, and period or snapshot date.
5. HAK-16 WHEN a visitor saves a generated chart THEN the system SHALL make that chart available in the saved-chart area for the current session only.

**Independent Test**: Request a time trend, a regional comparison, and two analytical angles; confirm the rendered chart types and values match the corresponding local query results, then save and reopen each chart during the session.

### P1: Use the existing prediction model

**User Story**: As a visitor, I want to ask Hakunaviz for an existing fuel-price forecast so that I can explore the same predictions conversationally as well as on the Prediction page.

**Why P1**: The project already exposes a validated 12-month model and the user confirmed Hakunaviz should use it.

**Acceptance Criteria**:

1. HAK-17 WHEN a visitor requests a forecast THEN the system SHALL call the existing prediction workflow for the requested fuel or fuels and SHALL return no more than its supported 12-month horizon.
2. HAK-18 WHEN forecast output is shown THEN the system SHALL label it as a model estimate based on past prices and SHALL distinguish it from observed data.
3. HAK-19 IF the selected fuel lacks the history required by the existing model THEN the system SHALL report that forecast as unavailable and SHALL NOT fabricate predictions.

**Independent Test**: Request a forecast for one fuel and for all fuels; compare the values and dates with the existing Prediction page and confirm unsupported fuels receive an explicit unavailable message.

### P1: Protect data boundaries and explain results

**User Story**: As a visitor, I want to know how my question is processed and what supports the answer so that I can judge its reliability and privacy.

**Why P1**: The service uses an external AI provider, while calculations and source archives are local.

**Acceptance Criteria**:

1. HAK-20 WHILE a visitor is composing a question THEN the system SHALL disclose that the prompt and only the relevant query results, which may include station details when needed, are sent to Groq and that complete local archives are not uploaded.
2. HAK-21 WHEN a query requires local results THEN the system SHALL compute them before the answer is composed and SHALL send no source rows or fields beyond those required by the validated query.
3. HAK-22 WHEN a visitor expands the result methodology THEN the system SHALL show the source fields, filters, period, calculation method, and coverage used for that result.
4. HAK-23 IF the Groq key is missing, the request times out, or the provider rejects the request THEN the system SHALL show a clear actionable message, preserve previously saved session charts, and leave other pages usable.
5. HAK-24 IF local archives are missing or unreadable THEN the system SHALL explain which local data is unavailable and SHALL not send a substitute query to an external data source.
6. HAK-25 The system SHALL keep conversation history, query results, and saved charts isolated to the current Streamlit session and SHALL NOT persist them after the session ends.

**Independent Test**: Inspect the request payload for aggregate and station-level questions; verify it contains only the prompt, validated plan context, and fields needed for the answer, and verify missing-key, timeout, and missing-file states.

## Edge Cases

- IF a requested archive year does not contain a field, the answer identifies that field as unavailable for that year.
- IF nested JSON in a source field is malformed, the answer does not treat it as a valid service, schedule, or outage.
- IF no rows match the filters, the assistant asks the visitor to adjust a filter or reports no match.
- IF a model output contains unsupported field names, filters, dates, or query operations, the query is rejected before local execution.
- IF one of several requested views has no usable data, available views are shown and the missing one is identified.
- IF a forecast cannot be trained for a requested fuel, other available fuel forecasts may still be returned.

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| HAK-01 | P1: Ask questions about the fuel dataset | Specify | Pending |
| HAK-02 | P1: Ask questions about the fuel dataset | Specify | Pending |
| HAK-03 | P1: Ask questions about the fuel dataset | Specify | Pending |
| HAK-04 | P1: Ask questions about the fuel dataset | Specify | Pending |
| HAK-05 | P1: Ask questions about the fuel dataset | Specify | Pending |
| HAK-06 | P1: Ask questions about the fuel dataset | Specify | Pending |
| HAK-07 | P1: Ask questions about the fuel dataset | Specify | Pending |
| HAK-08 | P1: Ask questions about the fuel dataset | Specify | Pending |
| HAK-09 | P1: Ask questions about the fuel dataset | Specify | Pending |
| HAK-10 | P1: Ask questions about the fuel dataset | Specify | Pending |
| HAK-11 | P1: Ask questions about the fuel dataset | Specify | Pending |
| HAK-12 | P1: Create evidence-based visualizations | Specify | Pending |
| HAK-13 | P1: Create evidence-based visualizations | Specify | Pending |
| HAK-14 | P1: Create evidence-based visualizations | Specify | Pending |
| HAK-15 | P1: Create evidence-based visualizations | Specify | Pending |
| HAK-16 | P1: Create evidence-based visualizations | Specify | Pending |
| HAK-17 | P1: Use the existing prediction model | Specify | Pending |
| HAK-18 | P1: Use the existing prediction model | Specify | Pending |
| HAK-19 | P1: Use the existing prediction model | Specify | Pending |
| HAK-20 | P1: Protect data boundaries and explain results | Specify | Pending |
| HAK-21 | P1: Protect data boundaries and explain results | Specify | Pending |
| HAK-22 | P1: Protect data boundaries and explain results | Specify | Pending |
| HAK-23 | P1: Protect data boundaries and explain results | Specify | Pending |
| HAK-24 | P1: Protect data boundaries and explain results | Specify | Pending |
| HAK-25 | P1: Protect data boundaries and explain results | Specify | Pending |

**ID format:** HAK-[NUMBER]

**Coverage:** 25 requirements, 25 mapped to stories, 0 unmapped.

## Differences from the source

None. This specification extends Hakunaviz behavior and keeps its existing Streamlit page and visual identity.

## Sources

- User decisions in this conversation (2026-11-28): all available data fields; station-level analysis; existing forecast model; session-only conversation and saved charts; French/English response matching the question; multiple charts when multiple angles are requested; question and relevant result fields may be sent to Groq.
- Project code: src/analytics/hakunaviz_agent.py, hakunaviz_data.py, hakunaviz_view.py; src/analytics/forecasting.py, prediction_view.py; src/processing/annual.py, prices.py, quality_rules.py; data/cleaned/current.parquet and data/cleaned/historical/*.parquet schemas.
- Approved data portal: https://www.data.gouv.fr/datasets/prix-des-carburants-en-france-flux-instantane-v2-amelioree/
- No capture is included in this request; no screen layout is bound by this specification.

## Success Criteria

- [ ] A visitor can ask a French or English question about every field available in the selected local files and receive a grounded answer or a clear limitation.
- [ ] A visitor can request one or more evidence-based Plotly visualizations and save each for the current session.
- [ ] A visitor can request a forecast using the existing prediction model and receive its 12-month estimates with uncertainty context.
- [ ] All source file reads and calculations remain local; only the minimum query result needed to phrase the answer is sent to Groq.
- [ ] Missing data, unsupported requests, provider failures, and malformed nested fields produce explicit non-fabricated outcomes.

