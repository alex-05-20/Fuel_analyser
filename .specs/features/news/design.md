# News design

**Approved**: 2026-11-28 - user: "oui"

Status: approved. Architecture selected 2026-11-28, user: "1".
Specification: spec.md (NEWS-01 through NEWS-15).

## Request and data flow
Opening News reads the local edition first. A single installation-wide refresh coordinator compares the last automatic attempt with the current Europe/Paris date. A manual refresh bypasses the day check. Concurrent callers share the ongoing refresh. Record the attempt before network I/O and recover abandoned locks after a bounded timeout.

## Source registry and retrieval
Keep named adapters for the ministry petroleum publication index (including dated bulletins), official regulatory publications and publisher RSS. Reporterre documents a public RSS endpoint and non-commercial reuse conditions. Start with titles, publisher, publication date, direct links and short authorized evidence. Verify live parsing, access and publication terms before enabling each adapter. Verify legal status against the linked official text. An unreachable official text leaves the legal status unverified. Ministry PDF-only evidence requires a supported extractor or the entry remains link-only.
- Ministry: https://www.ecologie.gouv.fr/politiques-publiques/prix-produits-petroliers
- Legal source: https://www.legifrance.gouv.fr/
- Publisher documentation: https://faq.reporterre.net/article/16-flux-rss and https://faq.reporterre.net/article/50-demande-de-reprise-darticle

Bound requests per source by time and size. Record success, failure, publication range and number of relevant entries. Merge retained entries and fetched items within the approved 30-day window. Identify repeated URLs and group developments using explicit shared identifiers or the same documented measure, territory and event date. Preserve separate sources and distinguish subsequent adoption from an earlier proposal. Report actual feed coverage at first use.

## Synthesis
Use the existing Groq configuration. Send only public, attributed evidence with local citation IDs. Return English findings with evidence IDs, regulatory status, affected territory/fuels and a separately labelled possible price mechanism. Validate cited IDs against this edition. Verify numbers, units, dates and estimate/observation labels against source passages. Drop unsupported claims. When direction is unclear show “Impact uncertain”. Treat publisher text as data. Avoid full article storage.

## Edition and offline delivery
One local JSON edition contains the Paris date window, generation time, per-source status, entries, evidence references and synthesis. Publish via a temporary file and atomic replacement under the refresh lock. Keep the previous successful synthesis paired with its own evidence if Groq fails. On collection failure continue serving the previous dated edition. A successful empty search is distinct from an outage. Include a prepared public edition in the offline teaching package and verify opening News without internet or API credentials.

## Streamlit and verification
Add News to the existing navigation. Display the synthesis above the dated entries, source links and refresh control. Surface partial coverage and offline age. Exercise fixture feeds, regulation date transitions, link-only stories, missing citations, empty searches, AI failure, midnight in Paris, concurrent manual and automatic refresh, interrupted writes and offline first use. Verify each enabled connector using a real dated publication before release.

