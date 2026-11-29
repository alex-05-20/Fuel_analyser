"""Main dashboard: scoped history, national benchmark and recent availability."""
import json
import pandas as pd
import streamlit as st
from src.analytics.labels import road_label
import plotly.graph_objects as go
from src.analytics.update_control import render as render_update
from src.analytics.overview import load_overview
from src.analytics.overview_data import signature, FUELS_ORDER
from src.analytics.overview_charts import evolution_chart, regional_chart, finish
from src.analytics.monthly_increases import top_increases, increase_chart
from src.analytics.availability import summarize_availability
from src.analytics.home_data import year_data, regional_totals, mean_prices, snapshot, filter_snapshot


FUEL_INK = {
    'Gazole': '#007d94', 'SP95': '#986900', 'SP98': '#c44236',
    'E10': '#197443', 'E85': '#724bb3', 'GPLc': '#ae397c',
}


def light_figure(fig):
    fig.update_layout(template='plotly_white', paper_bgcolor='#ffffff', plot_bgcolor='#ffffff',
                      font=dict(color='#243a2e', family='Arial, sans-serif', size=13),
                      hoverlabel=dict(bgcolor='#ffffff', font_color='#22382a', bordercolor='#bccdc1'))
    fig.update_xaxes(gridcolor='#e4ebe6', zerolinecolor='#cad8ce', automargin=True)
    fig.update_yaxes(gridcolor='#e4ebe6', zerolinecolor='#cad8ce', automargin=True)
    return fig


def snapshot_caption(root):
    report = root / 'data/quality/current.json'
    if report.is_file():
        try:
            timestamp = json.loads(report.read_text(encoding='utf-8')).get('cleaned_at_utc')
            date = pd.to_datetime(timestamp, utc=True, errors='coerce')
            if pd.notna(date):
                return f'Snapshot prepared {date:%d %b %Y at %H:%M} UTC · Independent of the year filter'
        except (OSError, ValueError, AttributeError):
            pass
    return 'Local snapshot · Preparation date unavailable · Independent of the year filter'


def render(root):
    with st.container(key='home_header'):
        title, action=st.columns([3,1.4],vertical_alignment='center')
        title.title('Fuel Analyser')
        with action:render_update(root,key='home_update_data')
    files=sorted((root/'data/cleaned/historical').glob('[0-9][0-9][0-9][0-9].parquet'))
    if not files:
        st.info('No local archives available. Update the data to prepare them.')
        return
    geometry=json.loads((root/'assets/maps/regions_france.geojson').read_text(encoding='utf-8'))
    mainland={'11','24','27','28','32','44','52','53','75','76','84','93','94'}
    regions={'France':'France'} | {f['properties']['code']:f['properties']['nom'] for f in geometry['features'] if f['properties']['code'] in mainland}
    with st.container(border=True,key='home_filters'):
        a,b,c,d=st.columns(4)
        year=a.selectbox('Year',['All years']+[p.stem for p in reversed(files)],key='home_year')
        fuel=b.selectbox('Fuel',['All fuels']+FUELS_ORDER,key='home_fuel')
        region=c.selectbox('Area',list(regions),format_func=regions.get,key='home_region')
        network=d.selectbox('Road type',['Tous les types','Route','Autoroute'],key='home_network',format_func=road_label)
    chosen=FUELS_ORDER if fuel=='All fuels' else [fuel]
    try:
        with st.spinner('Preparing local summaries…'):
            all_monthly,all_regional=load_overview(root,tuple(signature(root,p) for p in files))
            if network=='Tous les types' and region=='France':
                monthly=all_monthly
                national=all_monthly
                if year=='All years':regional=all_regional
                else:
                    from src.analytics.overview import load_map_year
                    path=root/'data/cleaned/historical'/f'{year}.parquet'
                    _,regional=load_map_year(root,str(path),signature(root,path))
            else:
                wanted=files if year=='All years' else [p for p in files if int(p.stem) in [int(year)-1,int(year)]]
                parts=[]
                progress=st.progress(0,text='Preparing geographic and road-type filters…')
                for i,path in enumerate(wanted):
                    parts.append(year_data(root,path.stem,signature(root,path)))
                    progress.progress((i+1)/len(wanted),text=f'Archive {path.stem} ready')
                progress.empty()
                scoped=pd.concat(parts,ignore_index=True)
                scoped=scoped.loc[scoped.network.eq(network)]
                monthly=scoped.loc[scoped.region.eq(region)].copy()
                national=scoped.loc[scoped.region.eq('France')].copy()
                selected_scope=scoped if year=='All years' else scoped.loc[scoped.month.dt.year.eq(int(year))]
                regional=regional_totals(selected_scope)
            period=monthly if year=='All years' else monthly.loc[monthly.month.dt.year.eq(int(year))]
            national_period=national if year=='All years' else national.loc[national.month.dt.year.eq(int(year))]
    except (OSError,ValueError,ImportError,RuntimeError,KeyError) as exc:
        st.error('Summaries unavailable. Check local data or retry after updating.')
        with st.expander('Details'):st.code(str(exc))
        return
    means=mean_prices(period)
    st.caption(f'{year} · {regions[region]} · {road_label(network)} · Averages over reported days, not weighted by sales volumes')
    with st.container(key='price_strip'):
        with st.grid(len(chosen), min_column_width=122):
            for name in chosen:
                price = means.get(name, float('nan'))
                value = f'{price:.3f}' if pd.notna(price) else '—'
                st.html(f'<div class="fuel-price"><span class="fuel-name"><i style="background:{FUEL_INK[name]}"></i>{name}</span>'
                        f'<strong>{value}</strong> <small>€/L</small></div>')
    left,right=st.columns([1.45,1],gap='medium')
    with left,st.container(border=True,key='panel_home_1'):
        st.subheader('Price trends')
        st.caption('Average monthly prices · €/L')
        displayed=period.loc[period.fuel.isin(chosen)]
        if displayed.empty or not displayed.price.notna().any():st.info('No prices available for this selection.')
        else:
            fig=evolution_chart(displayed)
            fig.data=tuple(t for t in fig.data if t.name in chosen)
            for trace in fig.data:
                trace.line.color = FUEL_INK[trace.name]
            fig.update_layout(height=450,legend=dict(font_size=11,y=1.12),margin=dict(t=45,b=30))
            st.plotly_chart(light_figure(fig),key='home_evolution',theme=None,width='stretch',alt='Price trends for the dashboard selection')
    with right,st.container(border=True,key='panel_home_2'):
        st.subheader('Difference from the national average')
        st.caption('Mainland France and Corsica · Same period and road type')
        mapped=regional if region=='France' else regional.loc[regional.region.eq(region)]
        if mapped.empty:st.info('No geolocated prices for this selection.')
        else:
            fig=regional_chart(mapped,geometry,fuel,national_period)
            fig.update_layout(height=450)
            fig.data[-1].marker.colorbar.title.text='National difference (%)'
            st.plotly_chart(light_figure(fig),key='home_map',theme=None,width='stretch',config={'scrollZoom':True,'displaylogo':False},alt='Regional differences from national averages by fuel')
        st.caption('Blue: cheaper · Red: more expensive. Nonlinear contrast; scale depends on the selection. All fuels: equally weighted percentage differences; grey: unselected region or no data.')
    left,right=st.columns([1.25,1],gap='medium')
    with left,st.container(border=True,key='panel_home_3'):
        st.subheader('Largest monthly price increases')
        st.caption('Top 10 · Each fuel compared with its own previous month')
        ranking=top_increases(monthly,fuel=None if fuel=='All fuels' else fuel,year=None if year=='All years' else int(year))
        if ranking.empty:st.info('No increases between consecutive complete months.')
        else:
            fig=increase_chart(ranking);fig.update_layout(height=440)
            fig.data[0].marker.color = [FUEL_INK[name] for name in ranking.fuel]
            st.plotly_chart(light_figure(fig),key='home_increases',theme=None,width='stretch',alt='Ten largest increases for the dashboard selection')
        st.caption('Partial months excluded. Sourced explanations are in Price analysis → Trends.')
    with right,st.container(border=True,key='panel_home_4'):
        st.subheader('Availability at stations')
        st.caption(snapshot_caption(root))
        path=root/'data/cleaned/current.parquet'
        if not path.exists():st.info('Local snapshot unavailable.')
        else:
            data=filter_snapshot(snapshot(str(path),(path.stat().st_mtime_ns,path.stat().st_size)),network,region)
            counts,quality=summarize_availability(data)
            counts = counts.loc[counts.fuel.isin(chosen) & counts.stations.gt(0)]
            if quality['total'] == 0:
                st.info('No stations for this selection.')
            elif counts.empty:
                st.info('No stations reported the selected fuels as available.')
            else:
                fig = go.Figure(go.Pie(
                    labels=counts.fuel, values=counts.stations, sort=False,
                    marker=dict(colors=[FUEL_INK[name] for name in counts.fuel]),
                    textinfo='percent', textposition='inside', insidetextfont=dict(color='white'),
                    customdata=counts.station_percent,
                    hovertemplate='%{label}<br>%{value:,} stations<br>%{customdata:.1f}% of selected stations<extra></extra>',
                ))
                fig.update_layout(legend=dict(orientation='h', y=-0.05))
                st.plotly_chart(light_figure(finish(fig, 440)), key='home_availability',
                                theme=None, width='stretch', alt='Share of availability reports by fuel')
                st.caption('Each station counts once per selected fuel it reports as available.')
                st.caption(f"{quality['total']:,} stations · {quality['missing']:,} missing records · {quality['conflicts']:,} conflicting reports. A station may offer several fuels.")
    with st.expander('Scope and methodology'):
        st.write('Last daily report per station and fuel, with no forward filling. Price cards weight monthly averages by reported days. Road denotes source category R, not just national roads. Station metadata comes from each annual archive and may not reflect the date of each price.')
        st.write('The map retains the national reference for the same road type, even when a region is selected. Station coverage and reported days may differ across regions. Partial months contribute to averages and trends, but not to the increase ranking.')
