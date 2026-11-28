# Hakunaviz Design

**Spec**: `.specs/features/hakunaviz-assistant/spec.md`
**Status**: Approved
**Approved**: 2026-11-28 - user: "oui"

---

## Architecture Overview

Use Groq local function calling as a bounded request planner. The model can request named, read-only operations; a registry validates each name and argument schema, and local Pandas code executes against the cleaned current snapshot and year-partitioned historical Parquet files. Groq receives only the query results needed to compose the answer. Chart specifications are validated and rendered locally with Plotly. Forecast requests call the existing forecast workflow.

```mermaid
sequenceDiagram
    actor U as Visitor
    participant V as Streamlit Hakunaviz
    participant A as Groq assistant
    participant R as Validated local tool registry
    participant D as Local Parquet data
    participant F as Existing forecast workflow
    participant P as Local Plotly renderer
    U->>V: Ask a question or follow-up
    V->>A: Session context + tool definitions
    loop Sequential tool calls, within configured request bound
        A-->>V: Tool name and structured arguments
        V->>R: Validate allowlisted operation and arguments
        alt Forecast request
            R->>F: Selected fuel(s)
            F->>D: Read cached historical aggregates
            F-->>R: 12-month forecast + validation context
        else Data question
            R->>D: Read only required columns and date partitions
            D-->>R: Local filtered/aggregated result
        end
        R->>P: Validated chart specification when requested/useful
        P-->>V: Plotly figure + local chart table
        R-->>A: Minimum result fields needed for the answer
    end
    A-->>V: Structured bilingual answer and chart references
    V->>V: Validate fact references; render text, charts, tables, and methods
    V-->>U: Answer and requested visualizations
```

Data reads, filters, grouping, calculations, and figure creation stay in the Streamlit process. Model output is never executable code. The selected Groq model supports local tool use; its current documentation lists no parallel tool calls for `openai/gpt-oss-20b`, so tool calls are sequential. The design therefore bounds tool iterations, preserves the existing per-session cooldown, and returns an explicit incomplete/clarification state if the bound is reached. Source: [Groq Tool Use Overview](https://console.groq.com/docs/tool-use/overview) and [Local Tool Calling](https://console.groq.com/docs/tool-use/local-tool-calling).

## Code Reuse Analysis

### Existing Components to Leverage

| Component | Location | How to Use |
| --- | --- | --- |
| Hakunaviz Streamlit page and session-saved charts | `src/analytics/hakunaviz_view.py` | Extend chat history, multi-chart display, save/open behavior, loading and error states; retain session-only storage. |
| Existing Groq request, JSON validation, provider error mapping | `src/analytics/hakunaviz_agent.py` | Retain the HTTP client, endpoint, timeout and model; replace the single fixed chart-plan response with a local-tool-call loop and strict tool schemas. |
| Current and historical Hakunaviz computations | `src/analytics/hakunaviz_data.py` | Reuse catalogue, period filtering, current availability, historical monthly/region aggregates, and existing chart builders where compatible. |
| Clean data readers and quality policy | `src/analytics/data.py`, `src/processing/quality_rules.py` | Reuse eligible-price rules and station validation; add field-aware readers without changing source files or cleaning policy. |
| Current snapshot cleaning and outage parsing | `src/processing/prices.py`, `src/processing/quality_rules.py` | Use the cleaned 47-column current snapshot, availability classifications, nested JSON handling and existing quality reports. |
| Forecast training and display | `src/analytics/forecasting.py`, `src/analytics/prediction_view.py` | Reuse `analyse_fuel`, `train_all`, cached overview data, the current 12-month horizon and its validation metrics. |
| Plotly palette, finishing, maps, and increase ranking | `src/analytics/overview_charts.py`, `src/analytics/monthly_increases.py`, `src/analytics/availability.py` | Reuse chart theme/colors and established aggregation/coverage rules; add generic safe chart renderers for operations not covered. |

### Integration Points

| System | Integration Method |
| --- | --- |
| Groq Chat Completions API | Existing urllib client; local `tools` definitions; sequential tool-call loop; structured final response after tool execution. |
| Historical cleaned data | Read selected Parquet columns for requested year(s), using existing cache/signature patterns and quality eligibility. |
| Current cleaned snapshot | Read only the current fields requested for availability, services, hours, outages, closures, and station details. |
| Existing forecast page | Call cached existing prediction functions; no duplicated or retrained model. |
| Streamlit session state | Hold current conversation, local query context, generated chart objects, and saved charts per visitor session; never persist between sessions. |

## Components

### Tool Registry and Schemas

- **Purpose**: Expose a small allowlist of typed, read-only analysis operations to the model.
- **Location**: `src/analytics/hakunaviz_tools.py` (new).
- **Interfaces**:
  - `tool_definitions(catalog) -> list[dict]` - publish function names, arguments, and valid options.
  - `dispatch_tool(name, arguments, root, session_context) -> ToolResult` - validate and route exactly one allowlisted operation.
- **Dependencies**: Existing local data readers, field catalogue, analytics functions.
- **Reuses**: Current schema, filter, and provider-validation conventions.
- **Rules**: Validate operation name, field names, fuels, dates, geography, road type, aggregation, sort order, and result shape before any read or calculation. Reject unknown arguments. No SQL, Python, filesystem path, or arbitrary expression parameters.

### Local Data Query Layer

- **Purpose**: Resolve supported filters and calculations over the current snapshot and historical archives, including nested JSON source fields.
- **Location**: `src/analytics/hakunaviz_query.py` (new) and field-aware reader additions in `src/analytics/hakunaviz_data.py`.
- **Interfaces**:
  - `describe_fields(root, source, year=None) -> FieldCatalog` - describe only fields actually present and usable in the requested source/year.
  - `query_fuel_data(root, filters, measures, group_by, sort, limit=None) -> QueryResult` - perform validated Pandas operations.
  - `query_station_records(root, filters) -> StationResult` - return every local row matching station filters for display.
- **Dependencies**: Cleaned current Parquet, cleaned annual Parquet, geography file, data-quality reports.
- **Reuses**: `read_prices`, `read_stations`, `year_data`, `snapshot`, `filter_snapshot`, `regional_totals`, `mean_prices`, and analytical eligibility rules.
- **Rules**: Read only requested columns; parse nested JSON defensively; retain missing values as missing; do not forward-fill prices; report year-specific field absence and coverage.

### Forecast Tool

- **Purpose**: Make the existing 12-month forecast available through a validated assistant operation.
- **Location**: `src/analytics/hakunaviz_tools.py` dispatches to `src/analytics/forecasting.py` and the existing cached forecast loader.
- **Interface**: `forecast_fuels(fuels) -> ForecastResult`.
- **Dependencies**: Existing `load_overview`, `train_all`/`analyse_fuel`, forecast cutoff, and scoring logic.
- **Reuses**: Existing trained-model calculation and error bands; no second model or new training policy.

### Chart Planner and Renderer

- **Purpose**: Turn validated local result tables and chart requests into one or more Plotly figures without executing model code.
- **Location**: `src/analytics/hakunaviz_charts.py` (new).
- **Interfaces**:
  - `validate_chart_spec(spec, result_schema) -> ChartSpec` - accept only known chart kinds, columns, labels, units, and safe options.
  - `render_chart(spec, result) -> ChartArtifact` - construct the figure with Plotly from local result data.
- **Dependencies**: Plotly and the result tables returned by the query layer.
- **Reuses**: `overview_charts.finish`, color palette, regional geometry, availability and increase chart builders.
- **Supported chart families**: time-series lines; vertical/horizontal/grouped/stacked bars; distribution histograms/box plots; scatter relationships; year-by-month heatmaps; regional choropleths; station maps when usable coordinates exist; and scrollable tables.
- **Rules**: Use the chart family compatible with result types; one requested angle maps to one chart artifact. All values and labels come from the validated result, not model-invented values.

### Conversation Orchestrator

- **Purpose**: Orchestrate the Groq tool-call cycle, carry relevant conversation context, and create a structured final answer.
- **Location**: `src/analytics/hakunaviz_agent.py`.
- **Interfaces**:
  - `answer_question(messages, key, catalog, root, session_context) -> AssistantResponse` - process one user turn and return final text plus locally rendered result references.
  - `validate_tool_call(call, catalog) -> ValidatedToolCall` - validate the function call before dispatch.
- **Dependencies**: Existing urllib HTTP client, `hakunaviz_tools.py`, query layer, chart renderer.
- **Reuses**: Existing 40-second timeout, 2,000-character prompt bound, 10-second cooldown, and mapped provider errors.
- **Rules**: Calls are sequential. Keep the tool-call loop bounded; stop safely and ask for a narrower request if the bound is reached. Send only the user prompt, necessary conversational context, tool definitions, and each requested tool result. Do not include unrelated fields or full Parquet rows.
- **Final response contract**: Structured `answer` text, exact fact references, and chart artifact identifiers. Numeric facts are rendered from the local result objects; the model cannot supply standalone numbers as evidence.

### Hakunaviz Streamlit View

- **Purpose**: Show the conversation, answer text, multiple charts, station tables, calculation details, and session-saved charts.
- **Location**: `src/analytics/hakunaviz_view.py`.
- **Interfaces**: `render(root) -> None`; session callbacks for new conversation, saving a chart, and reopening a chart.
- **Dependencies**: Orchestrator, chart artifacts, Streamlit session state.
- **Reuses**: Existing Hakunaviz brand, chat input, saved charts, session-only behavior, and Plotly rendering.
- **Rules**: Display the exact Groq data-flow notice before submission; show loading, unsupported-question, no-data, missing-key, provider-timeout, and missing-file states. Render all matching station records in a scrollable table. Keep saved charts when a new conversation starts, and isolate all session state by visitor.

## Data Models

### ToolCall

- `id: str` - provider call identifier.
- `name: str` - allowlisted operation.
- `arguments: dict` - schema-validated arguments with no dynamic code or path.

### QueryResult

- `result_id: str` - session-local result handle.
- `rows: DataFrame` - local result table, possibly station-level.
- `facts: dict[str, scalar]` - verified numeric and categorical facts.
- `method: str` - source fields, filters, aggregation, and quality rules.
- `coverage: dict` - date/period, number of records or stations, missingness, source/year.

### ChartArtifact

- `chart_id: str` - session-local identifier.
- `title: str` - validated chart title.
- `figure: Plotly Figure` - constructed locally from QueryResult.
- `table: DataFrame` - local values behind the visualization.
- `result_id: str` - associated calculation and coverage details.

### SessionConversation

- `messages: list[ChatMessage]` - current session messages only.
- `result_handles: dict[str, QueryResult]` - local result objects used for follow-ups.
- `saved_charts: dict[str, ChartArtifact]` - retained during the session only.
- `last_call_at: float` - existing per-session cooldown state.

Relationships: Each user turn may use zero or more ToolCalls; each tool yields a local QueryResult; a response may reference multiple QueryResults and ChartArtifacts. The model sees only the prompt context and explicitly necessary result fields, not the full result store.

## Error Handling Strategy

| Error Scenario | Handling | User Impact |
| --- | --- | --- |
| Unknown tool, field, or malformed arguments | Reject before data access; request a rephrased question. | No query is run. |
| Unsupported field in a particular archive year | Identify the absent field/year; offer a supported alternative. | No value is invented. |
| Malformed nested JSON | Mark that value unavailable and report reduced coverage. | Other valid records remain usable. |
| No rows match filters | Return no-match message and suggest adjusting a filter. | No empty or misleading chart. |
| Tool-call loop reaches its safe bound | Stop further calls and explain which parts were completed; ask to narrow the request. | Partial work is labelled, never presented as complete. |
| Groq key missing, provider timeout, quota or rejection | Use existing mapped messages; preserve saved session charts and other pages. | User sees actionable retry/configuration guidance. |
| Forecast history insufficient | Return unavailable reason per fuel while retaining other successful fuel forecasts. | No fabricated forecast. |
| Required local file unavailable | Name the missing local dataset/year; do not fall back to internet data. | Clear limitation; other pages remain usable. |

## Risks & Concerns

| Concern | Location | Impact | Mitigation |
| --- | --- | --- | --- |
| Current agent only accepts one fixed eight-field chart plan. | `src/analytics/hakunaviz_agent.py` | New open questions, station searches, and multi-step requests would be rejected. | Replace the single plan with named, argument-validated local functions and tests for every tool schema. |
| The current privacy caption says price records stay local, but the approved design sends needed result fields to Groq. | `src/analytics/hakunaviz_view.py` | Visitors could misunderstand station-level data flow. | Update the disclosure and show it before question submission. |
| Current historical loaders expose only a narrow selection of price and station columns. | `src/analytics/data.py`, `src/analytics/hakunaviz_data.py` | Fields in the raw cleaned schema would appear unsupported. | Add a schema-aware reader that selects only requested columns and handles per-year absence. |
| Historical nested JSON structure can vary or be malformed. | `src/processing/annual.py`, `src/processing/quality_rules.py` | Services, hours, outages, and closures could be misread. | Parse defensively and test valid, missing, and malformed records; retain missingness. |
| Large station-level result tables can consume memory or be sent unnecessarily to Groq. | New query layer and `hakunaviz_view.py` | Slow page and excess external data transfer. | Keep complete rows local for the scrollable table; send only the fields needed for the answer; select columns and years lazily. |
| Multi-step Groq calls increase latency and quota consumption. | `src/analytics/hakunaviz_agent.py` | Long questions can time out or use more free-tier requests. | Bound tool iterations; keep current timeout and cooldown; explain incomplete work. |
| Existing tests cover plan validation and provider errors but not the new tools, field availability, station tables, or multi-chart output. | `tests/test_hakunaviz.py` | Regressions could pass unnoticed. | Add deterministic local fixture tests for every criterion and test provider calls with mocks. |

## Tech Decisions

| Decision | Choice | Rationale |
| --- | --- | --- |
| Orchestration | Groq local function calls, sequentially | Supports user-selected specialized local tools; current `openai/gpt-oss-20b` docs say local tool use is supported and parallel calls are not. |
| Data calculations | Pandas over existing Parquet; no SQL | Matches the project's existing data stack and the approved requirement. |
| Tool security | Allowlist of named functions with strict JSON argument schemas | Model output can choose operations but cannot execute code or construct paths. |
| Answer truthfulness | Model returns prose plus references to local fact/result IDs; app renders numeric facts from local results | Makes numeric support traceable to deterministic calculations. |
| History | Session-local messages and local result handles | Enables follow-up questions without durable storage or cross-user state. |
| Forecasts | Existing model and 12-month horizon | Avoids a second prediction implementation. |
| Charts | Local Plotly renderer with a supported chart grammar | Adapts chart form to the data while keeping rendering deterministic and testable. |

> **Project-level decisions:** AD-005 in `.specs/STATE.md` records the selected local tool-calling architecture.

## Research Notes

- Groq's official Tool Use Overview lists `openai/gpt-oss-20b` as supporting local/remote tool use and not parallel tool calls: https://console.groq.com/docs/tool-use/overview
- Groq's official Local Tool Calling guide describes returning structured tool requests for the application to execute, then sending tool results back for the final response: https://console.groq.com/docs/tool-use/local-tool-calling
- This design does not enable Groq-hosted web search or code execution.

