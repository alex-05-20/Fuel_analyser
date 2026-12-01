"""Sources, quality, coverage and explicit optional updates."""
import json
import pandas as pd
import streamlit as st

def render(root):
    st.title('Data & methodology')
    with st.container(border=True):
        st.subheader("KPI guide")
        indicators = [
            ("Mean pump price", "€/L · selected period", "Average station prices on each reporting day, then average the daily means. Each reported day has equal weight."),
            ("Monthly price rise", "% · consecutive months", "100 × (current mean ÷ previous mean − 1). The ranking uses positive changes between two complete calendar months."),
            ("Regional price gap", "% · selected period", "Compare each regional fuel price with its French average for the same period and road type. The all-fuels map averages available fuel-level percentage gaps equally."),
            ("Cost of a 50 L fill-up", "€ · selected period", "Multiply the mean price per litre by 50. A fill-up cost difference uses 50 × the difference in unrounded prices."),
            ("Station availability", "% · latest snapshot", "For one fuel, compare stations reporting it available with all stations in scope. For all fuels, each slice counts available station–fuel pairs as a share of the total pairs."),
            ("Historical reporting coverage", "Stations or % · selected year", "A station counts once per fuel with at least one valid end-of-day price. A multi-fuel slice is its share of reporting station–fuel pairs. A declaration gives no guarantee of year-round availability."),
            ("Monthly fuel budget", "€/month · selected price period", "Monthly kilometres × litres per 100 km ÷ 100 × mean price per litre. Changing mileage or consumption changes the simulated spend."),
        ]
        st.dataframe(pd.DataFrame(indicators, columns=["Indicator", "Unit and period", "Calculation and interpretation"]),
                     hide_index=True, width="stretch", row_height=72,
                     column_config={"Calculation and interpretation": st.column_config.TextColumn(width="large")})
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
        st.write('Forecast: gradient boosting compared with a seasonal baseline. Time-based validation followed by a separate final test. Training uses the latest complete month in the local archive to estimate the following twelve months. Error bands are indicative.')
        st.caption('Nominal prices, not weighted by sales. Station coverage varies. Charts do not prove political or economic causes of price changes. A missing report does not prove closure or shortage.')
        with st.expander('Map attribution'):
            source=root/'assets/maps/SOURCE.md'
            if source.exists():
                st.write('Local 2026 regional boundaries: IGN / OpenStreetMap, ODbL licence. The original attribution is included with the project.')
                st.download_button('Download original map attribution',source.read_bytes(),'map_attribution.txt','text/plain')
    with st.container(border=True,key='panel_method_view_3'):
        st.subheader('Data update')
        st.write('The dashboard uses local archives. News refreshes, online AI requests and data updates require Internet. Updates may take several minutes. Close notebooks using the files before starting.')
        from src.analytics.update_control import render as render_update
        render_update(root)
