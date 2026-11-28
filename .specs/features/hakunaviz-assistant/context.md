# Hakunaviz Context

**Gathered:** 2026-11-28
**Spec:** .specs/features/hakunaviz-assistant/spec.md
**Status:** Ready for design approval

## Feature Boundary

Extend the existing Hakunaviz page into a bilingual conversational assistant that queries all available current and historical fuel-data fields, answers with evidence from local calculations, creates one or more suitable Plotly charts, and calls the existing 12-month forecast workflow when requested.

## Implementation Decisions

### Data scope and geography
- User: “oui” - include every available field, including services, schedules, and outages.
- User: “oui” - support station-level analysis in addition to France, region, and department.
- User: “permettre d'uliser” - allow Hakunaviz to call the existing forecast model.
- Use only the current and historical local fuel-data files; field availability varies across years.
- Parse nested JSON only when valid; missing or malformed values stay unavailable.

### Answer and visualization behavior
- User confirmed the recommended format: written response, with a chart when requested or useful.
- User: “Plusieurs si la question demande plusieurs angles”.
- For this feature, “useful” means questions asking for a trend, comparison, ranking, distribution, or geographic pattern.
- Answer in the language of the user's question (French or English).
- Keep conversational context during the Streamlit session; saved charts remain session-only.

### AI provider and data handling
- Retain the existing Groq integration.
- User selected: “Détails de station envoyés à Groq si nécessaires”.
- Send only fields necessary for the requested answer and never upload full source archives.
- Show this data flow clearly before submission.

### Architecture
- User selected approach 2: specialized read-only tools run locally; Groq may call them sequentially to answer multi-part questions.
- Keep query, filtering, aggregation, and chart construction in application code; never run generated Python or SQL.
- User selected all matching station rows in a scrollable table.

### Agent's Discretion
- Use a constrained, validated query plan for local Pandas operations; do not execute generated Python or SQL.
- Use an appropriate Plotly form for each analytical operation; show every explicitly requested analytical angle.
- User selected all matching station results in a scrollable table.
- Keep the current visual identity and session-only saved-chart behavior.

### Deferred Ideas
- No new data source, external political/economic evidence, or retrained prediction model is included.

## Specific References

Existing Hakunaviz page, six current chart types, saved-chart list, and existing prediction workflow are the implementation baseline.

