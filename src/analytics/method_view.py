"""Sources, quality, coverage and explicit optional updates."""
import json
import pandas as pd
import streamlit as st

def render(root):
    st.title('Data & methodology')
    st.caption('Sources, coverage, calculation rules and local data updates.')
    with st.container(border=True,key='panel_method_view_1'):
        st.subheader('Sources and coverage')
        st.link_button('Official price source and licence','https://www.data.gouv.fr/datasets/prix-des-carburants-en-france-flux-instantane-v2-amelioree')
        st.write('Annual archives and the current feed are stored locally. The cleaned feed retains all 47 columns; complete historical data remains available for notebooks.')
        paths=sorted((root/'data/quality').glob('[0-9][0-9][0-9][0-9].json'))
        reports=[json.loads(p.read_text(encoding='utf-8')) for p in paths]
        if reports:
            table=pd.DataFrame(reports)
            cols=[c for c in ['year','station_count','source_price_elements','retained_rows','first_price_date','last_price_date'] if c in table]
            st.dataframe(table[cols].rename(columns={'year':'Year','station_count':'Source stations','source_price_elements':'Source reports','retained_rows':'Retained rows','first_price_date':'First report','last_price_date':'Latest report'}),hide_index=True,alt='Coverage of local archives by year')
            year=st.selectbox('Quality report year',[r['year'] for r in reports],key='quality_report_year')
            with st.expander('Full quality report'):st.json(next(r for r in reports if r['year']==year))
        else:st.info('No annual reports available locally.')
    with st.container(border=True,key='panel_method_view_2'):
        st.subheader('How prices are calculated')
        st.write('Each station counts once per day and fuel: only the last daily report is used. An invalid report is not replaced by an earlier price. No prices are carried forward.')
        st.write('Exact duplicates count only once. Invalid, conflicting or out-of-year reports are excluded from analyses. The 0.20–5 €/L threshold is a precautionary outlier rule, not an official standard. Source observations are retained.')
        st.write('Trends and heatmap: monthly averages of daily averages. Map: average regional daily prices over the period, using 2026 regional boundaries. Stations are matched using coordinates; unlocated stations do not contribute to the map.')
        st.write('Budget: average of daily averages over the selected period, applied to the entered mileage and consumption. Area is derived from the postal code; 20 groups Corsica. The price-change scenario is an assumption, not a forecast.')
        st.write('Forecast: gradient boosting compared with a seasonal baseline. Time-based validation followed by a separate final test. Training ends in October 2026; forecasts cover November 2026 to October 2027. Error bands are indicative.')
        st.caption('Nominal prices, not weighted by sales. Station coverage varies. Charts do not prove political or economic causes of price changes. A missing report does not prove closure or shortage.')
        with st.expander('Map attribution'):
            source=root/'assets/maps/SOURCE.md'
            if source.exists():
                st.write('Local 2026 regional boundaries: IGN / OpenStreetMap, ODbL licence. The original attribution is included with the project.')
                st.download_button('Download original map attribution',source.read_bytes(),'map_attribution.txt','text/plain')
    with st.container(border=True,key='panel_method_view_3'):
        st.subheader('Data update')
        st.write('Browsing works offline. Updating requires Internet and may take several minutes. Close notebooks using the files before starting.')
        from src.analytics.update_control import render as render_update
        render_update(root)
