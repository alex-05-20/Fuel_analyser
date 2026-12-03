"""Persistence, station dispersion and fixed-volume budget views."""
from src.storage.published import data_dir, detailed_archive
import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src.analytics.labels import road_label
from src.analytics.overview_charts import COLORS, finish
from src.analytics.overview_data import FUELS_ORDER, attach_regions
from src.analytics.release import signature
from src.analytics.station_detail import read_prices, read_stations


def episode_window(monthly, fuel, peak):
    peak = pd.Timestamp(peak)
    dates = pd.date_range(peak-pd.DateOffset(months=3), peak+pd.DateOffset(months=6), freq='MS')
    data = monthly.loc[monthly.fuel.eq(fuel)].set_index('month').reindex(dates).copy()
    data.loc[~data['partial'].eq(False), 'price'] = float('nan')
    baseline = data.loc[peak-pd.DateOffset(months=1), 'price']
    data['gap'] = 100*(data.price/baseline-1) if pd.notna(baseline) and baseline>0 else float('nan')
    return data


def render_persistence(monthly, ranking, budget_page=None):
    with st.container(border=True,key='panel_story_charts_1'):
        st.subheader('A temporary spike or a lasting increase?')
        if ranking.empty:
            st.info('No episode available for this selection.')
            return
        options = {f'{r.fuel} · {r.month:%m/%Y} (+{r.increase_pct:.2f} %)': (r.fuel,r.month) for r in ranking.itertuples()}
        label = st.selectbox('Episode from the increase ranking', list(options), key='persistence_episode')
        fuel, peak = options[label]
        data = episode_window(monthly, fuel, peak)
        fig = go.Figure(go.Scatter(x=data.index,y=data.gap,mode='lines+markers',connectgaps=False,
            line=dict(color=COLORS[fuel]), customdata=data.price,
            hovertemplate='%{x|%m/%Y}<br>Difference from baseline : %{y:+.2f} %<br>Price: %{customdata:.3f} €/L<extra>'+fuel+'</extra>'))
        fig.add_hline(y=0,line_dash='dash',line_color='#AAAAAA')
        fig.add_vline(x=peak.to_pydatetime(),line_dash='dot',line_color='#AAAAAA')
        fig.update_layout(yaxis_title='Difference from the month before the peak (%)',xaxis_title='Month',showlegend=False)
        st.plotly_chart(finish(fig,420),key='persistence_chart',theme=None,width='stretch',alt='Prices around the selected increase relative to the previous month')
        st.caption(f'Baseline: {peak-pd.DateOffset(months=1):%m/%Y} = 0 %. Three months before, six months after. Partial, missing or future months remain empty; no projections.')
        after = data.loc[data.index>peak,'gap']
        observed = after.dropna()
        returned = observed.loc[observed<=0]
        if not returned.empty:
            first = returned.index[0]
            missing = after.loc[:first].isna().any()
            st.write(f'First observed return to or below the baseline : {first:%m/%Y}.' + (' Some months before this return are missing: its exact date cannot be established.' if missing else ''))
        elif not observed.empty:
            st.write(f'No return observed in the {len(observed)} reported months after the peak. Latest observed difference: {observed.iloc[-1]:+.2f} % in {observed.index[-1]:%m/%Y}.')
        else:
            st.info('No complete reported month after this episode yet.')
        from src.analytics.increase_context import CONTEXT
        context = CONTEXT.get((peak.strftime('%Y-%m'),fuel))
        if context:
            st.caption('Documented context : '+context[0])
        st.subheader('What would this mean for a driver?')
        base_price = data.at[peak - pd.DateOffset(months=1), 'price']
        impact = 50 * (data.at[peak, 'price'] - base_price)
        st.write(f'At the average price in {peak:%B %Y}, one 50 L fill-up of {fuel} cost €{impact:.2f} extra.')
        if observed.empty:
            st.write('Use that extra amount as a one-month budget scenario. Check again when another complete month is available.')
        else:
            latest = observed.index[-1]
            residual = 50 * (data.at[latest, 'price'] - base_price)
            st.write(f'By {latest:%B %Y}, the difference was €{abs(residual):.2f} '
                     f'{"above" if residual >= 0 else "below"} the pre-rise cost per fill-up. '
                     'For a historical budget scenario, multiply that difference by the number of fill-ups in the month.')
        if budget_page is not None:
            st.page_link(budget_page, label='Test a scenario with your mileage and consumption', icon=':material/calculate:')



def station_months(events):
    data = events.copy()
    data['day'] = data.price_reported_at.dt.normalize()
    last = data.sort_values('price_reported_at').drop_duplicates(['station_id','day'],keep='last')
    valid = last.loc[last.analysis_eligible].copy()
    valid['month'] = valid.day.dt.to_period('M').dt.to_timestamp()
    return valid.groupby(['station_id','month'],as_index=False).agg(price=('price_eur_l','mean'),days=('day','nunique'))


@st.cache_data(max_entries=6,show_spinner=False)
def load_station_months(root, year, fuel, stamp):
    path = detailed_archive(root, year)
    geometry = json.loads((root/'assets/maps/regions_france.geojson').read_text(encoding='utf-8'))
    mapping = attach_regions(read_stations(path),geometry['features'])
    return station_months(read_prices(path,fuel)).merge(mapping,on='station_id',how='left',validate='many_to_one')


def dispersion_summary(data, year):
    summary = data.groupby('month').agg(median=('price','median'),p10=('price',lambda x:x.quantile(.1)),p90=('price',lambda x:x.quantile(.9)),stations=('station_id','nunique'),days=('days','median'))
    summary = summary.reindex(pd.date_range(f'{year}-01-01',f'{year}-12-01',freq='MS'))
    # A dispersion band requires more than one station.
    summary.loc[summary.stations.lt(2),['p10','p90']] = float('nan')
    return summary


def render_dispersion(root, files, geometry):
    with st.container(border=True,key='panel_story_charts_2'):
        st.subheader('What does the average price hide?')
        a,b,c = st.columns(3)
        year = a.selectbox('Dispersion year',[p.stem for p in reversed(files)],key='dispersion_year')
        fuel = b.selectbox('Dispersion fuel',FUELS_ORDER,key='dispersion_fuel')
        names = {'France':'France'} | {f['properties']['code']:f['properties']['nom'] for f in geometry['features'] if f['properties']['code'] in {'11','24','27','28','32','44','52','53','75','76','84','93','94'}}
        region = c.selectbox('Dispersion area',list(names),format_func=names.get,key='dispersion_region')
        st.caption('Filters specific to this analysis: one average per station and month, then comparisons across stations.')
        path = root/'data/cleaned/historical'/f'{year}.parquet'
        with st.spinner('Calculating dispersion across stations…'):
            try:
                data = load_station_months(root,year,fuel,signature(root,path))
            except (OSError, RuntimeError, ValueError):
                st.warning("Station details are unavailable. Please retry later.")
                return
        if region!='France':data=data.loc[data.region.eq(region)]
        report=json.loads((data_dir(root) / 'quality'/f'{year}.json').read_text(encoding='utf-8'))
        cutoff=min(pd.Timestamp(report['last_price_date']),pd.Timestamp(f'{year}-12-31'))
        data=data.loc[data.month+pd.offsets.MonthEnd(0)<=cutoff.normalize()]
        summary=dispersion_summary(data,year)
        if summary['median'].notna().sum()==0:
            st.info('No usable complete months for this selection.')
            return
        fig=go.Figure()
        fig.add_trace(go.Scatter(x=summary.index,y=summary.p10,mode='lines',line=dict(width=0),showlegend=False,connectgaps=False,hoverinfo='skip'))
        fig.add_trace(go.Scatter(x=summary.index,y=summary.p90,mode='lines',line=dict(width=0),fill='tonexty',fillcolor='rgba(100,170,210,0.20)',name='P10–P90 range',connectgaps=False,hoverinfo='skip'))
        fig.add_trace(go.Scatter(x=summary.index,y=summary['median'],mode='lines+markers',line=dict(color=COLORS[fuel]),name='Median',connectgaps=False,
            customdata=summary[['p10','p90','stations','days']].to_numpy(),hovertemplate='%{x|%m/%Y}<br>Median : %{y:.3f} €/L<br>P10 : %{customdata[0]:.3f}<br>P90 : %{customdata[1]:.3f}<br>%{customdata[2]:.0f} stations<br>Reported days per station (median) : %{customdata[3]:.0f}<extra></extra>'))
        fig.update_layout(yaxis_title='Monthly price per station (€/L)',xaxis_title='Month',legend=dict(orientation='h',y=1.15))
        st.plotly_chart(finish(fig,430),key='dispersion_chart',theme=None,width='stretch',alt='Median and P10–P90 range of monthly prices per station')
        st.caption('The P10–P90 band describes the middle 80% of station average prices; it is not a confidence interval. Each station counts once per month. No forward filling; coverage varies. Partial months excluded. France includes stations without coordinates; regional analysis requires usable coordinates.')
        spreads=(summary.p90-summary.p10).dropna()
        if not spreads.empty:
            peak=spreads.idxmax()
            st.write(f'Largest P90–P10 difference: {100*spreads.loc[peak]:.1f} c€/L in {peak:%m/%Y}, or {50*spreads.loc[peak]:.2f} € for 50 L. This measures dispersion, not guaranteed nearby savings.')


def tank_months(daily):
    series=daily.set_index('Date')['Prix moyen (€/L)']
    result=series.resample('MS').agg(['mean','count'])
    result['cost']=result['mean']*50
    return result


def render_tank(daily, fuel, territory, road):
    with st.container(border=True,key='panel_story_charts_3'):
        st.subheader('How does the cost of a 50 L tank change?')
        data=tank_months(daily)
        fig=go.Figure(go.Scatter(x=data.index,y=data.cost,mode='lines+markers',connectgaps=False,line=dict(color=COLORS[fuel]),customdata=data[['mean','count']].to_numpy(),hovertemplate='%{x|%m/%Y}<br>50 L tank : %{y:.2f} €<br>Price: %{customdata[0]:.3f} €/L<br>%{customdata[1]:.0f} reported days<extra></extra>'))
        fig.update_layout(yaxis_title='Cost of 50 L (€)',xaxis_title='Month')
        st.plotly_chart(finish(fig,400),key='tank_cost_chart',theme=None,width='stretch',alt='Monthly cost of a 50-litre tank for the budget selection')
        st.caption(f'{fuel} · {territory} · {road_label(road)} · Period selected above. Fixed 50 L volume, independent of the volume entered for other indicators. Average of available daily prices × 50; first and last months may be partial. Comparison at equal volume, not equal driving distance.')
        observed=data.cost.dropna()
        if len(observed)>1:
            st.write(f'From the first to the last reported month: {observed.iloc[0]:.2f} € → {observed.iloc[-1]:.2f} €, a change of {observed.iloc[-1]-observed.iloc[0]:+.2f} € per 50 L tank.')
