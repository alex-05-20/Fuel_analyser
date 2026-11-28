# Project State

## Decisions

- **AD-001 - Authorized data flow for Hakunaviz:** The assistant may send the user prompt and only the fields/results necessary to Groq; station-level details may be included when required to answer a station-level question. The complete local archives are never uploaded. User confirmed this choice on 2026-11-28.
- **AD-002 - Hakunaviz data scope:** Support all fields available in the current snapshot and historical archives, including station-level fields, services, schedules, and outages where present. User confirmed on 2026-11-28.
- **AD-003 - Hakunaviz forecast integration:** Use the existing 12-month prediction model when requested; do not build a new model. User confirmed on 2026-11-28.
- **AD-004 - Station result display:** Show all matching station records in a scrollable table. User confirmed on 2026-11-28.
- **AD-005 - Hakunaviz execution model:** Use specialized, read-only tools executed locally and orchestrated sequentially by the existing Groq model. User selected approach 2 on 2026-11-28.

## Handoff

- Feature: .specs/features/hakunaviz-assistant/
- Current phase: Tasks; specification approved with "oui" and local tool-calling architecture selected on 2026-11-28. Design approved with "oui". Tasks await approval.
- Existing repository changes before this feature include a modification to requirements.txt; preserve it.


