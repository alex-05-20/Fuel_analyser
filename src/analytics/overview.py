"""New dark overview, three Plotly tabs and reserved chart spaces."""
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


def reserved(count=2):
    with st.container(horizontal=True):
        for _ in range(count):
            with st.container(border=True,height=90):
                st.caption(':material/add_chart: Upcoming analysis')
                st.caption('Reserved space · To be defined')


def render(root):
    st.title('Fuel prices in France')
    st.caption('Price trends · Regional comparisons · Monthly patterns')
    files=sorted((root/'data/cleaned/historical').glob('[0-9][0-9][0-9][0-9].parquet'))
    if not files:
        st.info('No local archives available. Prepare the data to display charts.')
        return
    try:
        stamps=tuple(signature(root,p) for p in files)
        with st.spinner('Preparing local summaries. The first calculation may take several minutes…'):
            monthly,regional=load_overview(root,stamps)
        geometry=json.loads((root/'assets/maps/regions_france.geojson').read_text(encoding='utf-8'))
    except (OSError,ValueError,ImportError,RuntimeError) as exc:
        st.error('Unable to prepare charts. Check local data and use the project Python environment.')
        with st.expander('Error details'):st.code(str(exc))
        return
    reports=[json.loads((root/'data/quality'/f'{p.stem}.json').read_text(encoding='utf-8')) for p in files]
    end=max(pd.Timestamp(r['last_price_date']) for r in reports)
    st.caption(f"{files[0].stem}–{files[-1].stem} · 6 carburants · Latest report : {end:%d/%m/%Y} · Local data")
    evolution,carte,grille=st.tabs(['Trends','Map','Heatmap'],key='overview_tab',on_change='rerun')
    if evolution.open:
        with evolution:
            with st.container(border=True,key='panel_overview_1'):
                st.subheader('All fuels, all years')
                st.caption('Average monthly prices in €/L. Click the legend to hide or isolate a series.')
                st.plotly_chart(evolution_chart(monthly),key='fuel_evolution',theme=None,width='stretch',alt='Monthly price trends for all six fuels across all available years')
            with st.container(border=True,key='panel_overview_2'):
                from src.analytics.monthly_increases import top_increases, increase_chart
                st.subheader('Top 10 monthly price increases')
                year = fuel_selector('Year for monthly increases', 'increase_year', ['All years'] + [p.stem for p in reversed(files)])
                ranking = top_increases(monthly, year=None if year == 'All years' else int(year))
                st.caption(f'{year} · All six fuels, one colour per fuel · Each bar compares a fuel with its own previous-month price.')
                if ranking.empty:
                    st.info('No increases can be calculated between consecutive complete months for this selection.')
                else:
                    st.plotly_chart(increase_chart(ranking), key='monthly_increases', theme=None, width='stretch', alt=f'Top {len(ranking)} largest monthly increases across the six fuels : {year}, as percentages')
                    from src.analytics.increase_context import render as render_context
                    render_context(ranking)
                    if len(ranking) < 10:
                        st.caption(f'{len(ranking)} increases available for this selection.')
                st.caption('Calculation: 100 × (monthly price / previous-month price − 1). Partial months, missing prices and decreases are excluded; missing months are never bridged. Averages use reported days: station coverage may vary. Hover over bars for prices and coverage in both months.')
            from src.analytics.story_charts import render_persistence
            render_persistence(monthly, ranking)
            reserved(count=1)
    if carte.open:
        with carte:
            with st.container(border=True,key='panel_overview_3'):
                st.subheader('Regional price differences')
                year_control,fuel_control=st.columns(2)
                with year_control: year=fuel_selector('Map year','map_year_filter',['All years']+[p.stem for p in files])
                with fuel_control: fuel=fuel_selector('Map fuel','map_fuel_filter',['All fuels']+FUELS_ORDER)
                if year=='All years':map_monthly,map_regional=monthly,regional
                else:
                    path=root/'data/cleaned/historical'/f'{year}.parquet'
                    map_monthly,map_regional=load_map_year(root,str(path),signature(root,path))
                st.caption(f'{year} · {fuel} · Blue: cheaper than the national average; red: more expensive.')
                if map_regional.empty:st.info('No prices matched to a region for this selection.')
                else:st.plotly_chart(regional_chart(map_regional,geometry,fuel,map_monthly),key='fuel_map',theme=None,width='stretch',config={'scrollZoom':True,'displayModeBar':True,'displaylogo':False},alt=f'Regional differences from the national average : {fuel}, {year}')
                st.caption('Hover over a region for actual prices in €/L and coverage. Scroll to zoom, drag to pan, double-click to reset.')
                with st.expander('Map scale, coverage and sources'):
                    st.caption('All fuels: equally weighted differences between each fuel and its own national average. Only fuels with data contribute; hover to see their count.')
                    st.caption('Mainland France and Corsica. Nonlinear contrast is stronger near zero: small differences are more visible without changing percentage values. The scale remains symmetric and depends on the selection. Grey: no data. Regions may cover different days and fuels; compare coverage before drawing conclusions.')
                    st.caption('Local 2026 boundaries: IGN / OpenStreetMap, ODbL. Overseas territories are not shown; the national reference is unchanged. Availability charts below use the latest local snapshot.')
            from src.analytics.story_charts import render_dispersion
            render_dispersion(root, files, geometry)
            from src.analytics.availability import render as render_availability
            render_availability(root)
            reserved(count=1)
    if grille.open:
        with grille:
            with st.container(border=True,key='panel_overview_4'):
                title,control=st.columns([3,1],vertical_alignment='bottom')
                title.subheader('Compare years month by month')
                with control: fuel=fuel_selector('Heatmap fuel','grid_fuel')
                st.caption(f'{fuel} · One cell per month and year · Lighter colour: higher price.')
                st.plotly_chart(grid_chart(monthly,fuel),key='fuel_grid',theme=None,width='stretch',alt=f'Monthly {fuel} prices in a year-by-month heatmap')
                st.caption('Empty cell: no usable data or unavailable month. Partial months are listed below.')
            reserved()
    partial=monthly.loc[monthly['partial'] & monthly.price.notna(),'month'].drop_duplicates()
    if not partial.empty:st.caption('Partial months: '+', '.join(partial.dt.strftime('%m/%Y'))+'.')
    with st.expander('Understanding the calculations'):
        st.write('Last report per station, fuel and day. Invalid reports are not replaced with earlier prices. No forward filling.')
        st.write('Trends and heatmap: monthly averages of daily averages. Map: average of regional daily averages over reported days, using 2026 regional boundaries.')
        st.caption('Nominal prices, not weighted by sales volumes. Station coverage varies; differences do not establish political or economic causation. Prices outside [0.20, 5] €/L and conflicting reports are excluded under the project quality policy.')
