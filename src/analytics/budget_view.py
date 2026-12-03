"""Historical budget scenarios, separated from navigation and methodology."""
from src.storage.published import data_dir, detailed_archive, history_files
import json
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st
from src.analytics.labels import road_label
from src.analytics.dashboard import prepare, summarize, department
from src.analytics.station_detail import read_stations, read_prices

@st.cache_data(max_entries=3)
def load_stations(path, modified):
    result = read_stations(path)
    result["Area"] = department(result["postal_code"])
    return result


@st.cache_data(max_entries=2)
def load_year(path, modified, fuel, station_path, station_modified, start, end):
    prices = read_prices(path, fuel)
    stations = load_stations(station_path, station_modified)
    return prepare(prices, stations, start, end)



def default_period(year, last_report, today):
    first = pd.Timestamp(year=year, month=1, day=1).date()
    last_report = min(pd.Timestamp(last_report).date(), pd.Timestamp(year=year, month=12, day=31).date())
    if year == today.year:
        return first, today, (first, today)
    return first, last_report, (last_report.replace(day=1), last_report)


def render(root):
    ROOT = root
    st.title("Fuel budget")
    years = [int(p.stem) for p in history_files(ROOT) if (data_dir(ROOT) / "quality" / f"{p.stem}.json").is_file()]
    if not years:
        st.error("No local archive found. Place the data folder next to app.py.")
        st.stop()
    today = datetime.now(ZoneInfo('Europe/Paris')).date()
    incoming = st.session_state.pop("incoming_fuel_event", None)
    if incoming:
        month, name, _, _ = incoming
        start = pd.Timestamp(month)
        if start.year in years:
            st.session_state.update({"budget_year": start.year, "fuel": name, "territory": "France", "road": "Tous",
                                     "budget_event_reference": incoming})
            st.session_state.pop(f"budget_ytd_period_{start.year}_{today.isoformat()}", None)
    with st.container(border=True,key='panel_budget_view_1'):
        st.subheader('1 · Choose reference prices')
        controls = st.container()
    a,b,c,d = controls.columns(4)
    year = a.selectbox("Year", years, index=0 if "budget_year" in st.session_state else (years.index(today.year) if today.year in years else len(years)-1), key="budget_year")
    try:
        report = json.loads((data_dir(ROOT) / "quality" / f"{year}.json").read_text(encoding="utf-8"))
        with st.spinner(f"Opening the {year} station archive…"):
            station_path = detailed_archive(ROOT, year)
        stations = load_stations(str(station_path), station_path.stat().st_mtime)
    except (OSError, ValueError, RuntimeError, ImportError):
        st.error("Station details unavailable. Check the connection or local archive and retry.")
        st.stop()
    fuels = sorted(report["fuel_counts"])
    fuel = b.selectbox("Fuel", fuels, index=fuels.index("Gazole") if "fuel" not in st.session_state and "Gazole" in fuels else 0, key="fuel")
    territory = c.selectbox("Area · postal code", ["France"] + sorted(stations["Area"].dropna().unique()), key="territory")
    road = d.selectbox("Road type", ["Tous", "Route", "Autoroute"], key="road",format_func=road_label)
    first, last, initial_period = default_period(year, report['last_price_date'], today)
    reference = st.session_state.get("budget_event_reference")
    if reference and reference[0].startswith(f"{year}-"):
        start = pd.Timestamp(reference[0])
        initial_period = (start.date(), min((start + pd.offsets.MonthEnd()).date(), last))
    a,c = controls.columns([3,1])
    period = a.date_input("Period", initial_period, min_value=first, max_value=last, key=f"budget_ytd_period_{year}_{today.isoformat()}")
    litres = c.number_input("Tank volume (L)", 1, 200, 50, key="litres")
    controls.caption(f"Latest available report : {pd.Timestamp(report['last_price_date']):%d/%m/%Y}. Days without reports remain empty; no prices are carried forward.")
    if len(period)!=2 or period[0]>period[1]:
        st.info("Select the start and end of the period.")
        st.stop()
    try:
        path=station_path
        with st.spinner("Calculating prices and coverage…"):
            wide, points = load_year(str(path),path.stat().st_mtime,fuel,str(station_path),station_path.stat().st_mtime,*period)
    except (OSError, ValueError, RuntimeError, ImportError):
        st.error("Unable to load local prices for this selection.")
        st.stop()
    network = stations if road=="Tous" else stations.loc[stations["road_type"].eq("R" if road=="Route" else "A")]
    national = wide.loc[:,wide.columns.intersection(network["station_id"])].mean(axis=1)
    selected_stations = network if territory=="France" else network.loc[network["Area"].eq(territory)]
    selected = wide.loc[:,wide.columns.intersection(selected_stations["station_id"])]
    daily = summarize(selected)
    valid = daily.dropna(subset=["Prix moyen (€/L)"])
    if valid.empty:
        st.info("No usable prices for this selection. Change the fuel, road type or period.")
        st.stop()
    start_price,end_price = valid["Prix moyen (€/L)"].iloc[[0,-1]]
    mean = valid["Prix moyen (€/L)"].mean()
    gap = (selected.mean(axis=1)-national).mean()*100
    st.subheader("2 · Period summary")
    with st.grid(3, min_column_width=200):
        st.metric("Average price over the period",f"{mean:.3f} €/L",border=True)
        st.metric("Change from start to end",f"{(end_price-start_price)*100:+.1f} c€/L",border=True)
        st.metric("National difference",f"{gap:+.1f} c€/L",border=True)
        st.metric("Stations covered",f"{selected.notna().any().sum():,}",border=True)
        st.metric(f"{litres} L tank · end of period",f"{end_price*litres:.2f} €",border=True)
    st.caption(f"Change and tank cost: from {valid['Date'].iloc[0]:%d/%m/%Y} to {valid['Date'].iloc[-1]:%d/%m/%Y}. {len(valid)} days covered out of {len(daily)}.")
    from src.analytics.story_charts import render_tank
    render_tank(daily, fuel, territory, road)
    with st.container(border=True,key='panel_budget_view_2'):
        st.subheader("3 · Simulate your monthly budget")
        left, right = st.columns(2)
        km=left.number_input("Kilometres per month",0,50000,1000,100,key="km")
        consumption=right.number_input("Consumption (L/100 km)",0.1,50.0,6.0,0.1,key="consumption")
        event = st.session_state.get("budget_event_reference")
        if event:
            month, name, previous, current = event
            start = pd.Timestamp(month)
            if (fuel == name and territory == "France" and road == "Tous"
                    and tuple(period) == (start.date(), (start + pd.offsets.MonthEnd()).date())):
                volume = km * consumption / 100
                difference = volume * (current - previous)
                st.metric(f"{name} · {start:%B %Y} vs {(start - pd.DateOffset(months=1)):%B %Y}",
                          f"{difference:+.2f} €/month", help="Observed national monthly price difference × your monthly fuel use.")
        shock=st.slider("Price change scenario (%)",-50,100,10,key="shock")
        base=km*consumption/100*mean
        a,b=st.columns(2)
        a.metric("Baseline budget",f"{base:.2f} €/month",border=True)
        b.metric("Scenario budget",f"{base*(1+shock/100):.2f} €/month",delta=f"{base*shock/100:+.2f} €",delta_color="inverse",border=True)
        st.caption("Your assumptions applied to the selected historical average price. This scenario is not a forecast.")
    with st.expander("Methodology and export"):
        st.caption("Average of prices reported each day. Station coverage varies; a missing report does not prove a shortage. Historical results are not live prices.")
        st.download_button("Export average prices and coverage",daily.rename(columns={"Prix moyen (€/L)":"Average price (€/L)"}).to_csv(index=False).encode("utf-8-sig"),f"analyse_{year}_{fuel}_{territory}.csv","text/csv")
