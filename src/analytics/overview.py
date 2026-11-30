"""Explore price shocks, geographic benchmarks and year-on-year comparisons."""
import json
import pandas as pd
import streamlit as st
from src.analytics.overview_data import load_year, signature, combine, FUELS_ORDER
from src.analytics.overview_charts import evolution_chart, regional_chart, grid_chart

@st.cache_data(max_entries=2,show_spinner=False)
def load_overview(root, stamps):
    files=sorted((root/'data/cleaned/historical').glob('[0-9][0-9][0-9][0-9].parquet'))
    return combine([load_year(root,p) for p in files])


@st.cache_data(max_entries=20,show_spinner=False)
def load_map_year(root, path, stamp):
    return combine([load_year(root,path)])


def fuel_selector(label, key, options=None):
    options = FUELS_ORDER if options is None else options
    saved = 'saved_' + key
    if key not in st.session_state:
        st.session_state[key] = st.session_state.get(saved, options[0])
    def remember():
        st.session_state[saved] = st.session_state[key]
    return st.selectbox(label, options, key=key, on_change=remember)


def render(root, budget_page=None):
    st.title('Fuel prices in France')
    st.write('How did French pump prices move during economic shocks and policy changes, and what did drivers pay?')
    files=sorted((root/'data/cleaned/historical').glob('[0-9][0-9][0-9][0-9].parquet'))
    if not files:
        st.info('No local archives available. Prepare the data to display charts.')
        return
    try:
        stamps=tuple(signature(root,p) for p in files)
        with st.spinner('Preparing local summaries. The first calculation may take several minutes…'):
            monthly,_=load_overview(root,stamps)
        geometry=json.loads((root/'assets/maps/regions_france.geojson').read_text(encoding='utf-8'))
    except (OSError,ValueError,ImportError,RuntimeError) as exc:
        st.error('Unable to prepare charts. Check local data and use the project Python environment.')
        with st.expander('Error details'):st.code(str(exc))
        return
    from src.analytics.price_story import render_story
    from src.analytics.national_story import render_national
    view = st.radio("Price analysis view", ["National overview", "Investigate a price rise"], horizontal=True)
    if view == "National overview":
        render_national(monthly, budget_page)
    else:
        render_story(root, files, geometry, monthly, budget_page)
