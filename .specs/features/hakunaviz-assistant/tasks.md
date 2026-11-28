# Hakunaviz Tasks

## Execution Protocol

Use tlc-spec-driven for execution, local atomic commits and independent verification.

**Design**: design.md
**Status**: Approved
**Approved**: 2026-11-28 - user: "oui"
**Build**: none - Python application with no separate build or lint command documented.
**Run unit**: `python -B -m unittest discover -s tests -p "test_hakunaviz*.py" -v`

## Test Coverage Matrix

README.md documents unittest discovery. Follow tests/test_hakunaviz.py for mocked provider and Streamlit AppTest, and the existing availability, forecasting, overview and home data tests for numerical fixtures.

| Layer | Type | Coverage | Location | Run |
|---|---|---|---|---|
| Query, charts, forecast | Unit and local Parquet integration | Each criterion plus invalid inputs, missing fields, empty results and partial success | tests/test_hakunaviz*.py | Quick |
| Provider and session | Mock integration | Call limits, payloads, duplicate submissions, service errors and session isolation | tests/test_hakunaviz*.py | Quick |
| Streamlit page | AppTest | Submit, follow up, view multiple figures, inspect coverage, save, reopen and reset | tests/test_hakunaviz*.py | Full |

## Gate Check Commands

| Gate | Command |
|---|---|
| Quick | `python -B -m unittest discover -s tests -p "test_hakunaviz*.py" -v` |
| Full | `python -B -m unittest discover -s tests -v` |

## Execution Plan

### Phase 1: Local analysis

```
T1 → T2 → T3 → T4
```

### Phase 2: Visitor experience

```
T4 → T5 → T6 → T7 → T8
```

## Task Breakdown

### T1: Catalogue des champs

**What**: Inspecter les schémas Parquet réellement présents par année et source. Signaler les champs absents et décoder les valeurs imbriquées valides.
**Where**: `src/analytics/hakunaviz_catalog.py`
**Depends on**: None
**Requirement**: HAK-02, HAK-03, HAK-24
**Done when**:

- [x] Every available field can be selected including nested fields and quality flags
- [x] Missing or malformed fields report unavailable for the selected year
- [x] Missing or unreadable local data identifies the source without external substitution

**Tests**: Unit and integration covering C2, C3, C24.
**Gate**: Quick

### T2: Calculs et recherche locale

**What**: Appliquer les filtres, regroupements et tris avec Pandas. Respecter la dernière déclaration quotidienne admissible et compter les stations distinctes. Retourner les lignes, unités et métadonnées de couverture.
**Where**: `src/analytics/hakunaviz_query.py`
**Depends on**: T1
**Requirement**: HAK-01, HAK-04, HAK-22
**Done when**:

- [x] A validated request computes the expected local mean on a fixture
- [x] Combined date, fuel, geography, station and road filters return only matching groups
- [x] Method details expose source, filters, calculation, coverage and period

**Tests**: Unit and integration covering C1, C4, C22.
**Gate**: Quick

### T3: Prévisions

**What**: Relier les requêtes aux prévisions nationales existantes et isoler les carburants sans historique suffisant.
**Where**: `src/analytics/hakunaviz_forecast.py`
**Depends on**: T2
**Requirement**: HAK-17, HAK-18, HAK-19
**Done when**:

- [x] One-fuel and all-fuel forecasts match existing workflow dates and values within 12 months
- [x] Forecasts identify estimates separately from observations
- [x] Insufficient history reports an unavailable forecast for that fuel only

**Tests**: Unit and integration covering C17, C18, C19.
**Gate**: Quick

### T4: Outils autorisés

**What**: Valider chaque appel avant lecture. Séparer le tableau local complet des champs nécessaires transmis à Groq.
**Where**: `src/analytics/hakunaviz_tools.py`
**Depends on**: T3
**Requirement**: HAK-09, HAK-21
**Done when**:

- [x] An unknown operation, code or path argument is rejected before reading
- [x] Outbound payload contains only necessary result fields and excludes unrelated addresses

**Tests**: Unit and integration covering C9, C21.
**Gate**: Quick

### T5: Construction des graphiques

**What**: Choisir et tracer les représentations Plotly à partir des colonnes calculées. Produire une figure par angle demandé et identifier les vues sans données.
**Where**: `src/analytics/hakunaviz_charts.py`
**Depends on**: T4
**Requirement**: HAK-12, HAK-13, HAK-14, HAK-15
**Done when**:

- [ ] Explicit chart requests use compatible local result columns and values
- [ ] Trend, ranking, comparison, distribution and map requests get suitable figures
- [ ] Two requested angles produce two figures and an unavailable angle is identified
- [ ] Every figure exposes title, measure, unit, filters and date

**Tests**: Unit and integration covering C12, C13, C14, C15.
**Gate**: Quick

### T6: Réponses et appels Groq

**What**: Enchaîner les appels autorisés, borner les répétitions et construire la réponse bilingue à partir de faits référencés. Gérer les demandes ambiguës et erreurs du fournisseur.
**Where**: `src/analytics/hakunaviz_agent.py`
**Depends on**: T5
**Requirement**: HAK-06, HAK-07, HAK-08, HAK-23
**Done when**:

- [ ] French and English answers include the correct unit, period and coverage
- [ ] Unsupported numeric claims are rejected before display
- [ ] An unsupported causal question gives a limitation or clarification
- [ ] Missing key, timeout and quota errors preserve saved charts and other pages

**Tests**: Unit and integration covering C6, C7, C8, C23.
**Gate**: Quick

### T7: Conversation et sauvegardes

**What**: Conserver le contexte et les graphiques par session. Traiter les relances, la nouvelle conversation et la réouverture d’un graphique.
**Where**: `src/analytics/hakunaviz_session.py`
**Depends on**: T6
**Requirement**: HAK-10, HAK-11, HAK-16, HAK-25
**Done when**:

- [ ] A follow-up inherits the previous fuel only in its own conversation
- [ ] New chart clears messages and results while keeping saved charts
- [ ] Each saved figure can be reopened with its original values in the session
- [ ] A second session cannot read the first conversation, results or bookmarks

**Tests**: Unit and integration covering C10, C11, C16, C25.
**Gate**: Quick

### T8: Page Streamlit

**What**: Relier la saisie, les réponses, les figures, la sauvegarde et les résultats de stations défilants. Afficher la notice avant envoi et les détails du calcul avec chaque réponse.
**Where**: `src/analytics/hakunaviz_view.py`
**Depends on**: T7
**Requirement**: HAK-05, HAK-20
**Done when**:

- [ ] Every matching station appears in the scrolling table including row 21
- [ ] The notice explains Groq disclosure before submitting a question

**Tests**: Streamlit AppTest covering C5, C20.
**Gate**: Full

## Checks

**C1** - A validated request computes the expected local mean on a fixture (HAK-01, AC 1)
Proof: run unit | test_hakunaviz_ac_01 ... ok

**C2** - Every available field can be selected including nested fields and quality flags (HAK-02, AC 2)
Proof: run unit | test_hakunaviz_ac_02 ... ok

**C3** - Missing or malformed fields report unavailable for the selected year (HAK-03, AC 3)
Proof: run unit | test_hakunaviz_ac_03 ... ok

**C4** - Combined date, fuel, geography, station and road filters return only matching groups (HAK-04, AC 4)
Proof: run unit | test_hakunaviz_ac_04 ... ok

**C5** - Every matching station appears in the scrolling table including row 21 (HAK-05, AC 5)
Proof: run unit | test_hakunaviz_ac_05 ... ok

**C6** - French and English answers include the correct unit, period and coverage (HAK-06, AC 6)
Proof: run unit | test_hakunaviz_ac_06 ... ok

**C7** - Unsupported numeric claims are rejected before display (HAK-07, AC 7)
Proof: run unit | test_hakunaviz_ac_07 ... ok

**C8** - An unsupported causal question gives a limitation or clarification (HAK-08, AC 8)
Proof: run unit | test_hakunaviz_ac_08 ... ok

**C9** - An unknown operation, code or path argument is rejected before reading (HAK-09, AC 9)
Proof: run unit | test_hakunaviz_ac_09 ... ok

**C10** - A follow-up inherits the previous fuel only in its own conversation (HAK-10, AC 10)
Proof: run unit | test_hakunaviz_ac_10 ... ok

**C11** - New chart clears messages and results while keeping saved charts (HAK-11, AC 11)
Proof: run unit | test_hakunaviz_ac_11 ... ok

**C12** - Explicit chart requests use compatible local result columns and values (HAK-12, AC 1)
Proof: run unit | test_hakunaviz_ac_12 ... ok

**C13** - Trend, ranking, comparison, distribution and map requests get suitable figures (HAK-13, AC 2)
Proof: run unit | test_hakunaviz_ac_13 ... ok

**C14** - Two requested angles produce two figures and an unavailable angle is identified (HAK-14, AC 3)
Proof: run unit | test_hakunaviz_ac_14 ... ok

**C15** - Every figure exposes title, measure, unit, filters and date (HAK-15, AC 4)
Proof: run unit | test_hakunaviz_ac_15 ... ok

**C16** - Each saved figure can be reopened with its original values in the session (HAK-16, AC 5)
Proof: run unit | test_hakunaviz_ac_16 ... ok

**C17** - One-fuel and all-fuel forecasts match existing workflow dates and values within 12 months (HAK-17, AC 1)
Proof: run unit | test_hakunaviz_ac_17 ... ok

**C18** - Forecasts identify estimates separately from observations (HAK-18, AC 2)
Proof: run unit | test_hakunaviz_ac_18 ... ok

**C19** - Insufficient history reports an unavailable forecast for that fuel only (HAK-19, AC 3)
Proof: run unit | test_hakunaviz_ac_19 ... ok

**C20** - The notice explains Groq disclosure before submitting a question (HAK-20, AC 1)
Proof: run unit | test_hakunaviz_ac_20 ... ok

**C21** - Outbound payload contains only necessary result fields and excludes unrelated addresses (HAK-21, AC 2)
Proof: run unit | test_hakunaviz_ac_21 ... ok

**C22** - Method details expose source, filters, calculation, coverage and period (HAK-22, AC 3)
Proof: run unit | test_hakunaviz_ac_22 ... ok

**C23** - Missing key, timeout and quota errors preserve saved charts and other pages (HAK-23, AC 4)
Proof: run unit | test_hakunaviz_ac_23 ... ok

**C24** - Missing or unreadable local data identifies the source without external substitution (HAK-24, AC 5)
Proof: run unit | test_hakunaviz_ac_24 ... ok

**C25** - A second session cannot read the first conversation, results or bookmarks (HAK-25, AC 6)
Proof: run unit | test_hakunaviz_ac_25 ... ok

## Handoff

**Settled mid-build:** none
**Dispatched:** none
**Walked:** pending implementation







