"""Main dashboard: scoped history, national benchmark and recent availability."""
from src.storage.published import data_dir, history_files, published
import json
import os
from uuid import uuid4
import pandas as pd
import streamlit as st
from src.analytics.data import read_prices, read_stations
from src.analytics.labels import road_label
import plotly.graph_objects as go
from src.analytics.update_control import render as render_update
from src.analytics.overview import load_overview
from src.analytics.overview_data import FUELS_ORDER, attach_regions
from src.analytics.release import signature, year_data
from src.analytics.overview_charts import evolution_chart, regional_chart, regional_comparison, finish
from src.analytics.monthly_increases import top_increases, increase_chart
from src.analytics.availability import summarize_availability
from src.analytics.home_data import regional_totals, mean_prices, snapshot, filter_snapshot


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


def current_snapshot_date(root):
    report = data_dir(root) / 'quality/current.json'
    if report.is_file():
        try:
            timestamp = json.loads(report.read_text(encoding='utf-8')).get('cleaned_at_utc')
            date = pd.to_datetime(timestamp, utc=True, errors='coerce')
            if pd.notna(date):
                return date
        except (OSError, ValueError, AttributeError):
            pass
    return None


def snapshot_caption(root):
    date = current_snapshot_date(root)
    return f"Snapshot prepared {date:%d %b %Y at %H:%M} UTC" if date is not None else "Preparation date unavailable"


def availability_source(root, year):
    current = data_dir(root) / "cleaned/current.parquet"
    date = current_snapshot_date(root)
    if current.is_file() and (year == "All years" or (date is not None and str(date.year) == year)):
        return current
    prefix = "" if year == "All years" else year
    archives = sorted((root / "data/raw/snapshots").glob(f"prices_{prefix}*.csv"), reverse=True)
    for archive in archives:
        stamp = archive.stem.split("_")[1]
        if len(stamp) == 15 and stamp[8] == "T" and (stamp[:8] + stamp[9:]).isdigit():
            return archive
    return None


@st.cache_data(max_entries=3, show_spinner=False)
def archived_availability(path, stamp):
    columns = ["id", "pop", "code_region", "Carburants disponibles"]
    frame = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype="string", usecols=columns)
    return frame.apply(lambda column: column.str.strip())


@st.cache_data(max_entries=20, show_spinner=False)
def annual_station_coverage(root, year, fingerprint):
    if published(root):
        return pd.read_parquet(data_dir(root) / "years" / str(year) / "coverage.parquet")
    archive = root / "data/cleaned/historical" / f"{year}.parquet"
    cache = root / "data/analytics/station_coverage" / f"{year}.parquet"
    cache_key = f"1:{fingerprint}"
    if cache.exists():
        try:
            saved = pd.read_parquet(cache)
            if saved.attrs.pop("coverage_signature", None) == cache_key:
                return saved
        except (OSError, ValueError):
            pass
    stations = read_stations(archive)
    geometry = json.loads((root / "assets/maps/regions_france.geojson").read_text(encoding="utf-8"))
    mapped = attach_regions(stations, geometry["features"])
    coverage = stations[["station_id", "road_type"]].merge(mapped, on="station_id", validate="one_to_one")
    for name in FUELS_ORDER:
        events = read_prices(archive, name)
        events["day"] = events.price_reported_at.dt.normalize()
        last = events.sort_values("price_reported_at").drop_duplicates(["station_id", "day"], keep="last")
        coverage[name] = coverage.station_id.isin(last.loc[last.analysis_eligible, "station_id"])
    coverage = coverage.rename(columns={"region": "code_region", "road_type": "pop"})
    if signature(root, archive) != fingerprint:
        raise RuntimeError("The station archive changed during calculation. Refresh the dashboard to retry.")
    cache.parent.mkdir(parents=True, exist_ok=True)
    temporary = cache.with_suffix(f".{uuid4().hex}.tmp")
    try:
        coverage.attrs["coverage_signature"] = cache_key
        coverage.to_parquet(temporary, index=False)
        os.replace(temporary, cache)
    finally:
        temporary.unlink(missing_ok=True)
        coverage.attrs.pop("coverage_signature", None)
    return coverage


def render(root, budget_page=None):
    with st.container(key='home_header'):
        title, action=st.columns([5,1.2],vertical_alignment='center')
        title.title('Fuel Analyser')
        with action:render_update(root,key='home_update_data')
        st.write('For drivers in France planning a fuel budget. Compare prices, locate the largest increases and see what they cost per fill-up.')
    files=history_files(root)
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
    with st.container(key='price_strip', gap='xsmall'):
        reported = period.loc[period.fuel.isin(chosen) & period.price.notna() & period.days.gt(0), "month"]
        if reported.empty:
            label = "No reported prices for this selection"
        else:
            start, end = reported.min(), reported.max()
            label = f"{start:%b %Y}" if start == end else f"{start:%b %Y} – {end:%b %Y}"
        st.markdown(f"**Average pump prices** · {label}")
        with st.grid(len(chosen), min_column_width=122):
            for name in chosen:
                price = means.get(name, float('nan'))
                value = f'{price:.3f}' if pd.notna(price) else '—'
                st.html(f'<div class="fuel-price"><span class="fuel-name"><i style="background:{FUEL_INK[name]}"></i>{name}</span>'
                        f'<strong>{value}</strong> <small>€/L</small></div>')
    ranking = top_increases(monthly, fuel=None if fuel == "All fuels" else fuel,
                            year=None if year == "All years" else int(year))
    left,right=st.columns([1.45,1],gap='small')
    with left,st.container(border=True,gap='xsmall',key='panel_home_1'):
        st.subheader('Price trends')
        displayed=period.loc[period.fuel.isin(chosen)]
        if displayed.empty or not displayed.price.notna().any():st.info('No prices available for this selection.')
        else:
            fig=evolution_chart(displayed)
            fig.data=tuple(t for t in fig.data if t.name in chosen)
            for trace in fig.data:
                trace.line.color = FUEL_INK[trace.name]
            fig.update_layout(height=320,legend=dict(font_size=11,y=1.12),margin=dict(t=40,b=12))
            st.plotly_chart(light_figure(fig),key='home_evolution',theme=None,width='stretch',alt='Price trends for the dashboard selection')
    with right,st.container(border=True,gap='xsmall',key='panel_home_2'):
        st.subheader('Difference from the national average')
        mapped=regional if region=='France' else regional.loc[regional.region.eq(region)]
        if mapped.empty:st.info('No geolocated prices for this selection.')
        else:
            fig=regional_chart(mapped,geometry,fuel,national_period)
            fig.update_layout(height=410, margin=dict(l=8, r=8, t=8, b=50))
            fig.data[-1].marker.colorbar.update(title=None, ticksuffix="%", tickangle=0, nticks=5)
            st.plotly_chart(light_figure(fig),key='home_map',theme=None,width='stretch',config={'scrollZoom':True,'displaylogo':False},alt='Regional differences from national averages by fuel')

    with left, st.container(border=True, gap="xsmall", key="panel_home_summary"):
        st.subheader("Fuel price summary")
        summary = means.reindex(chosen).rename("Mean price (€/L)").rename_axis("Fuel").reset_index()
        summary["50 L equivalent"] = summary["Mean price (€/L)"] * 50
        summary["Area"] = regions[region]
        st.dataframe(summary, hide_index=True, width="stretch", column_config={
            "Mean price (€/L)": st.column_config.NumberColumn(format="%.3f"),
            "50 L equivalent": st.column_config.NumberColumn(format="€%.2f"),
        })
    with right, st.container(border=True, gap="xsmall", key="panel_home_impact"):
        st.subheader("Fuel budget impact")
        if ranking.empty:
            st.write("No increase between consecutive complete months for this selection.")
        else:
            peak = ranking.iloc[0]
            previous_month = peak.month - pd.DateOffset(months=1)
            extra_cost = (peak.price - peak.previous_price) * 50
            st.write(f"{peak.fuel} · {previous_month:%B %Y} to {peak.month:%B %Y}")
            st.html(f'<div class="budget-difference"><strong>+€{extra_cost:.2f}</strong>'
                    '<span>per 50 L fill-up</span></div>')
            st.write(f"€{peak.previous_price:.3f}/L → €{peak.price:.3f}/L  ·  +{peak.increase_pct:.1f}%")
        if budget_page is not None:
            st.page_link(budget_page, label="Explore budget", icon=":material/arrow_forward:")
    with st.expander("Compare regional prices with France"):
        detail = regional_comparison(national_period, regional, fuel)
        detail = detail.loc[detail.region.isin(mainland) & detail.price.notna() & detail.national_price.gt(0)].copy()
        if detail.empty:
            st.info("No regional benchmark is available for this selection.")
        else:
            detail["Rank"] = detail.groupby("fuel").price.rank(method="min").astype(int)
            if region != "France":
                detail = detail.loc[detail.region.eq(region)].copy()
            detail["Region"] = detail.region.map(regions)
            detail["Difference (€/L)"] = detail.price - detail.national_price
            detail["Difference per 50 L (€)"] = 50 * detail["Difference (€/L)"]
            detail = detail.rename(columns={"fuel": "Fuel", "price": "Region (€/L)", "national_price": "France (€/L)", "gap": "Difference (%)"})
            detail = detail.sort_values(["Fuel", "Rank", "Region"])
            if detail.empty:
                st.info("No comparable prices for this region.")
            else:
                st.caption("Rank 1 is the lowest mean price among regions with data for that fuel. A positive difference means a more expensive fill-up than the French average for the same period and road type.")
                st.dataframe(detail[["Rank", "Region", "Fuel", "Region (€/L)", "France (€/L)", "Difference (€/L)", "Difference (%)", "Difference per 50 L (€)"]],
                             hide_index=True, width="stretch", column_config={
                                 "Region (€/L)": st.column_config.NumberColumn(format="%.3f"),
                                 "France (€/L)": st.column_config.NumberColumn(format="%.3f"),
                                 "Difference (€/L)": st.column_config.NumberColumn(format="%+.3f"),
                                 "Difference (%)": st.column_config.NumberColumn(format="%+.2f"),
                                 "Difference per 50 L (€)": st.column_config.NumberColumn(format="%+.2f"),
                             })
    left,right=st.columns([1.25,1],gap='small')
    with left,st.container(border=True,gap='xsmall',key='panel_home_3'):
        st.subheader('Largest monthly price increases')
        if ranking.empty:st.info('No increases between consecutive complete months.')
        else:
            fig=increase_chart(ranking);fig.update_layout(height=352)
            fig.data[0].marker.color = [FUEL_INK[name] for name in ranking.fuel]
            st.plotly_chart(light_figure(fig),key='home_increases',theme=None,width='stretch',alt='Ten largest increases for the dashboard selection')
    with right,st.container(border=True,gap='xsmall',key='panel_home_4'):
        historical = year != "All years"
        st.subheader("Stations reporting fuel prices" if historical else "Availability at stations")
        path = root / "data/cleaned/historical" / f"{year}.parquet" if historical else availability_source(root, year)
        if path is None or (not historical and not path.is_file()):
            st.info("No local report for this selection.")
        else:
            if historical:
                with st.spinner(f"Counting reporting stations in {year}…"):
                    frame = annual_station_coverage(root, year, signature(root, path))
                data = filter_snapshot(frame, network, region)
                quality = {"total": len(data)}
                counts = data[FUELS_ORDER].sum().astype(int).rename_axis("fuel").reset_index(name="stations")
                counts["station_percent"] = 100 * counts.stations / max(len(data), 1)
            else:
                stamp = (path.stat().st_mtime_ns, path.stat().st_size)
                frame = snapshot(str(path), stamp) if path.suffix == ".parquet" else archived_availability(str(path), stamp)
                data = filter_snapshot(frame, network, region)
                counts, quality = summarize_availability(data)
            counts = counts.loc[counts.fuel.isin(chosen) & counts.stations.gt(0)]
            if quality['total'] == 0:
                st.info('No stations for this selection.')
            elif len(chosen) == 1:
                available = int(counts.stations.sum())
                fig = go.Figure(go.Pie(labels=(["Price reported", "No qualifying price"] if historical else ["Reported available", "Not reported available"]),
                    values=[available, quality["total"] - available], sort=False,
                    marker=dict(colors=[FUEL_INK[fuel], "#93a39a"]), textinfo="percent",
                    hovertemplate="%{label}: %{value:,} stations (%{percent})<extra></extra>"))
                st.plotly_chart(light_figure(finish(fig, 352)), key="home_availability",
                                theme=None, width="stretch", alt=f"Station reports for {fuel}")
            elif counts.empty:
                st.info('No qualifying price reports for this selection.' if historical else 'No stations reported the selected fuels as available.')
            else:
                fig = go.Figure(go.Pie(
                    labels=counts.fuel, values=counts.stations, sort=False,
                    marker=dict(colors=[FUEL_INK[name] for name in counts.fuel]),
                    textinfo='percent', textposition='inside', insidetextfont=dict(color='white'),
                    customdata=counts.station_percent,
                    hovertemplate='%{label}<br>%{value:,} stations<br>%{customdata:.1f}% of selected stations<extra></extra>',
                ))
                fig.update_layout(legend=dict(orientation='h', y=-0.05))
                st.plotly_chart(light_figure(finish(fig, 352)), key='home_availability',
                                theme=None, width='stretch', alt='Share of station–fuel reports')
    with st.expander('Scope and methodology'):
        if historical:
            st.write(f"For {year}, each station counts once per fuel with at least one valid end-of-day price report during the year. A single fuel is compared with all archived stations in the selected area and road type. This measures reporting coverage rather than continuous stock availability.")
        elif path is not None:
            source_label = snapshot_caption(root) if path.suffix == ".parquet" else path.name
            st.write(f"Availability uses the latest saved station report in the selected period ({source_label}). With one fuel selected, percentages refer to all stations in the selected area and road type. With all fuels selected, they refer to station–fuel declarations.")
        st.write('Last daily report per station and fuel, with no forward filling. Price cards weight monthly averages by reported days, not by sales volume. Road denotes source category R, not just national roads. Station metadata comes from each annual archive and may not reflect the date of each price.')
        st.write('Map colours show the percentage difference from the national average in mainland France and Corsica. Blue indicates cheaper prices, red indicates higher prices and grey indicates unavailable or unselected regions. The nonlinear colour scale adjusts to the selection. All fuels gives each fuel equal weight.')
        st.write('The map retains the national reference for the same road type, even when a region is selected. Station coverage and reported days may differ across regions. Partial months contribute to averages and trends, but not to the increase ranking.')
