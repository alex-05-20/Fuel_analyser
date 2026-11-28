# News Tasks

## Execution Protocol

Use tlc-spec-driven for implementation, atomic local commits and independent verification.

**Design**: design.md
**Status**: Approved
**Approved**: 2026-11-28 - user: "oui"
**Build**: none - the repository documents a Python test suite and no separate build or lint command.
**Run news**: `python -B -m unittest discover -s tests -p "test_news*.py" -v`

## Test Coverage Matrix

README.md documents unittest discovery. Follow the existing tests under tests/ for analytical fixtures and Streamlit AppTest. Simulate network responses, time and Groq during automated tests.

| Layer | Required test | Expected coverage | Location | Gate |
| --- | --- | --- | --- | --- |
| Acquisition and rules | Unit and integration | Source parsing, limited evidence, dates, deduplication, partial and empty feeds | tests/test_news*.py | Quick |
| Synthesis and storage | Unit and integration | Unsupported claims, unavailable AI, pairing citations, interrupted writes | tests/test_news*.py | Quick |
| Coordination and UI | Integration and AppTest | Concurrent refresh, midnight, offline loading, navigation and button gestures | tests/test_news*.py | Full |
| Offline package | Integration | Public edition included and readable without credentials | tests/test_news*.py | Full |

## Gate Check Commands

| Gate | Command |
| --- | --- |
| Quick | `python -B -m unittest discover -s tests -p "test_news*.py" -v` |
| Full | `python -B -m unittest discover -s tests -v` |

## Execution Plan

### Phase 1: Edition preparation

```
T1 → T2 → T3 → T4
```

### Phase 2: Delivery

```
T4 → T5 → T6 → T7 → T8
```

## Task Breakdown

### T1: Source adapters

**What**: Fetch bounded dated ministry, official legal and press publications. Record publisher status and actual date coverage. Validate enabled endpoints with a real dated item and publisher terms.
**Where**: `src/ingestion/news_sources.py`
**Depends on**: None
**Requirement**: NEWS-03, NEWS-14
**Done when**:

- [ ] Fetch bounded dated ministry, official legal and press publications. Record publisher status and actual date coverage. Validate enabled endpoints with a real dated item and publisher terms.
- [ ] Applicable checks C3, C14 pass for this layer.

**Tests**: Unit and integration with deterministic fixtures.
**Gate**: Quick

### T2: Window and event grouping

**What**: Apply Paris calendar dates and French fuel relevance. Normalize source links and group matching events while preserving distinct regulatory milestones.
**Where**: `src/processing/news_events.py`
**Depends on**: T1
**Requirement**: NEWS-02, NEWS-04, NEWS-05
**Done when**:

- [ ] Apply Paris calendar dates and French fuel relevance. Normalize source links and group matching events while preserving distinct regulatory milestones.
- [ ] Applicable checks C2, C4, C5 pass for this layer.

**Tests**: Unit and integration with deterministic fixtures.
**Gate**: Quick

### T3: Cited synthesis

**What**: Use public attributed evidence and Groq to generate English findings. Validate evidence references, quantities, legislative status and possible effects. Handle missing credentials and malformed output.
**Where**: `src/analytics/news_summary.py`
**Depends on**: T2
**Requirement**: NEWS-06, NEWS-07, NEWS-08, NEWS-09, NEWS-13
**Done when**:

- [ ] Use public attributed evidence and Groq to generate English findings. Validate evidence references, quantities, legislative status and possible effects. Handle missing credentials and malformed output.
- [ ] Applicable checks C6, C7, C8, C9, C13 pass for this layer.

**Tests**: Unit and integration with deterministic fixtures.
**Gate**: Quick

### T4: Local editions

**What**: Store a versioned public edition and its evidence atomically. Restore last success on failure and retain the previous synthesis with its own evidence.
**Where**: `src/storage/news_edition.py`
**Depends on**: T3
**Requirement**: NEWS-12, NEWS-15
**Done when**:

- [ ] Store a versioned public edition and its evidence atomically. Restore last success on failure and retain the previous synthesis with its own evidence.
- [ ] Applicable checks C12, C15 pass for this layer.

**Tests**: Unit and integration with deterministic fixtures.
**Gate**: Quick

### T5: Refresh coordinator

**What**: Claim the daily attempt before network access. Coalesce overlapping refreshes across sessions, handle expired locks and assemble complete, partial and offline results.
**Where**: `src/analytics/news_refresh.py`
**Depends on**: T4
**Requirement**: NEWS-10, NEWS-11, NEWS-13, NEWS-14
**Done when**:

- [ ] Claim the daily attempt before network access. Coalesce overlapping refreshes across sessions, handle expired locks and assemble complete, partial and offline results.
- [ ] Applicable checks C10, C11, C13, C14 pass for this layer.

**Tests**: Integration with deterministic fixtures.
**Gate**: Full

### T6: News page

**What**: Show the dated English summary, regulatory status, effects, coverage and linked articles. Wire the refresh gesture and stale or empty states.
**Where**: `src/analytics/news_view.py`
**Depends on**: T5
**Requirement**: NEWS-01, NEWS-04, NEWS-11, NEWS-12, NEWS-13
**Done when**:

- [ ] Show the dated English summary, regulatory status, effects, coverage and linked articles. Wire the refresh gesture and stale or empty states.
- [ ] Applicable checks C1, C4, C11, C12, C13 pass for this layer.

**Tests**: Integration with deterministic fixtures.
**Gate**: Full

### T7: Navigation

**What**: Register News in the existing Streamlit menu and verify opening it through normal navigation.
**Where**: `app.py`
**Depends on**: T6
**Requirement**: NEWS-01
**Done when**:

- [ ] Register News in the existing Streamlit menu and verify opening it through normal navigation.
- [ ] Applicable checks C1 pass for this layer.

**Tests**: Integration with deterministic fixtures.
**Gate**: Full

### T8: Offline distribution

**What**: Allowlist the prepared public News edition for delivery. Verify the package selection with a temporary fixture and open the page offline. Keep credentials out of the package.
**Where**: `scripts/package_local.py`
**Depends on**: T7
**Requirement**: NEWS-12, NEWS-15
**Done when**:

- [ ] Allowlist the prepared public News edition for delivery. Verify the package selection with a temporary fixture and open the page offline. Keep credentials out of the package.
- [ ] Applicable checks C12, C15 pass for this layer.

**Tests**: Integration with deterministic fixtures.
**Gate**: Full

## Checks

**C1** - News opens in English with the summary above dated entries (NEWS-01, AC 1)
Proof: run news | test_news_ac_01 ... ok

**C2** - Today and day minus 29 are included in Paris; day minus 30, future and undated items are excluded (NEWS-02, AC 2)
Proof: run news | test_news_ac_02 ... ok

**C3** - Collection consults official and press adapters and retains French road-fuel developments (NEWS-03, AC 3)
Proof: run news | test_news_ac_03 ... ok

**C4** - Each story includes publisher, date, article URL and documented fuels and territory (NEWS-04, AC 4)
Proof: run news | test_news_ac_04 ... ok

**C5** - Duplicate coverage shares one event with both URLs; adoption remains distinct from a proposal (NEWS-05, AC 5)
Proof: run news | test_news_ac_05 ... ok

**C6** - Regulatory status and effective date match official evidence or are marked unverified (NEWS-06, AC 1)
Proof: run news | test_news_ac_06 ... ok

**C7** - Every factual claim cites supporting retrieved evidence; possible effects state mechanism and uncertainty (NEWS-07, AC 2)
Proof: run news | test_news_ac_07 ... ok

**C8** - Evidence without a defensible direction displays Impact uncertain (NEWS-08, AC 3)
Proof: run news | test_news_ac_08 ... ok

**C9** - A quantified effect has source, unit, territory and observed or estimated status (NEWS-09, AC 4)
Proof: run news | test_news_ac_09 ... ok

**C10** - Two visitors opening on the same Paris day trigger one automatic attempt, including after failure (NEWS-10, AC 1)
Proof: run news | test_news_ac_10 ... ok

**C11** - Refresh news triggers a manual attempt and overlapping requests share one collection (NEWS-11, AC 2)
Proof: run news | test_news_ac_11 ... ok

**C12** - Offline startup restores the dated prior edition or shows the empty state on first use (NEWS-12, AC 3)
Proof: run news | test_news_ac_12 ... ok

**C13** - AI failure keeps fresh source entries and labels the previous dated synthesis with its own citations (NEWS-13, AC 4)
Proof: run news | test_news_ac_13 ... ok

**C14** - A single publisher failure yields partial coverage; a successful empty search has a different state (NEWS-14, AC 5)
Proof: run news | test_news_ac_14 ... ok

**C15** - Interrupted publication preserves the previous matching edition and citations (NEWS-15, AC 6)
Proof: run news | test_news_ac_15 ... ok

## Handoff

**Settled mid-build:** none
**Dispatched:** none
**Walked:** pending implementation


