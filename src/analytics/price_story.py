"""A linked investigation of one national fuel-price shock."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.analytics import availability
from src.analytics.increase_context import CONTEXT, context_table
from src.analytics.monthly_increases import increase_chart, top_increases
from src.analytics.overview_charts import COLORS, MONTHS, evolution_chart, finish, regional_chart
from src.analytics.overview_data import FUELS_ORDER
from src.analytics.release import signature, year_data
from src.analytics.story_charts import episode_window, load_station_months


def complete_prices(frame, fuel):
    values = frame.loc[frame.fuel.eq(fuel)].set_index("month").sort_index()
    return values.price.where(~values.partial).asfreq("MS") if not values.empty else pd.Series(dtype=float)


def plot(fig, key):
    st.plotly_chart(fig, key=key, width="stretch", theme=None)


def identify(monthly, ranking, pick):
    before = pick.month - pd.DateOffset(months=1)
    st.subheader(f"{pick.fuel} rose {pick.increase_pct:.1f}% in {pick.month:%B %Y}")
    st.write(f"The national average moved from €{pick.previous_price:.3f}/L to €{pick.price:.3f}/L. "
             f"At the pump, that added €{50*(pick.price-pick.previous_price):.2f} to a 50 L fill-up.")
    fig = evolution_chart(monthly)
    for trace in fig.data:
        trace.opacity = 1 if trace.name == pick.fuel else .45
    fig.add_vline(x=pick.month.to_pydatetime(), line_dash="dot", line_color="#737e77")
    fig.add_scatter(x=[before, pick.month], y=[pick.previous_price, pick.price], mode="markers",
                    marker=dict(size=10, color=COLORS[pick.fuel]), name="Selected episode",
                    showlegend=False, hovertemplate="%{x|%B %Y} · €%{y:.3f}/L<extra></extra>")
    context = CONTEXT.get((pick.month.strftime("%Y-%m"), pick.fuel))
    fig.add_annotation(x=pick.month, y=pick.price, text=f"{pick.fuel} +{pick.increase_pct:.1f}%",
                       showarrow=True, ay=-32, bgcolor="white")
    plot(fig, "story_history")
    left, right = st.columns([1.5, 1])
    with left:
        st.subheader("How exceptional was this rise?")
        plot(increase_chart(ranking), "story_rank")
    with right:
        st.subheader("Economic and policy context")
        st.markdown(f"**{pick.month:%B %Y} · {pick.fuel}**")
        if context:
            explanation, primary, secondary = context
            st.write(explanation)
            st.link_button("Read the source", primary)
            if secondary:
                st.link_button("Industry account", secondary)
            st.caption("The sources describe conditions during this episode. The price series measures the combined change at the pump.")
        st.caption("Ranked by percentage increase between consecutive complete months. Hover over a bar for the change in cents per litre.")

    with st.expander("Compare the economic and policy context across ranked episodes"):
        timeline = context_table(ranking).sort_values(["Month", "Fuel"]).drop(columns=["Additional source"])
        st.dataframe(timeline, hide_index=True, width="stretch", column_config={
            "Source": st.column_config.LinkColumn(display_text="Read source"),
            "Increase (%)": st.column_config.NumberColumn(format="%.2f"),
            "Difference (c€/L)": st.column_config.NumberColumn(format="%.2f"),
        })
        st.caption("An empty context cell means this archive has no verified explanation for that fuel and month.")


def compare(monthly, pick):
    base = pick.month - pd.DateOffset(months=1)
    st.subheader(f"Which fuels followed {pick.fuel} through the shock?")
    fig = go.Figure()
    for name in FUELS_ORDER:
        window = episode_window(monthly, name, pick.month)
        fig.add_scatter(x=window.index, y=100+window.gap, name=name, connectgaps=False,
                        line=dict(color=COLORS[name], width=4 if name == pick.fuel else 2))
    fig.add_hline(y=100, line_dash="dot")
    fig.update_layout(yaxis_title=f"{base:%b %Y} = 100", hovermode="x unified")
    plot(finish(fig, 380), "story_index")
    later = episode_window(monthly, pick.fuel, pick.month).gap
    later = later[later.index > pick.month].dropna()
    recovered = later[later <= 0]
    if not recovered.empty:
        st.write(f"{pick.fuel} first returned to or below the baseline in the observed series in {recovered.index[0]:%B %Y}.")
    elif not later.empty:
        st.write(f"In {later.index[-1]:%B %Y}, {pick.fuel} was still {later.iloc[-1]:.1f}% above its pre-shock price.")
    else:
        st.info("The archive has no complete follow-up month for this episode.")
    st.subheader(f"Was {pick.month:%B} unusual in other years?")
    mode = st.radio("Heatmap measure", ["Monthly change (%)", "Mean price (€/L)"], horizontal=True)
    prices = complete_prices(monthly, pick.fuel)
    changes = prices.pct_change(fill_method=None)*100
    series = changes if mode.startswith("Monthly") else prices
    grid = series.to_frame("value").assign(year=series.index.year, month=series.index.month)
    matrix = grid.pivot(index="year", columns="month", values="value").reindex(columns=range(1,13))
    fig = go.Figure(go.Heatmap(z=matrix.values, x=MONTHS, y=matrix.index,
                               colorscale="RdBu_r" if mode.startswith("Monthly") else "Viridis",
                               zmid=0 if mode.startswith("Monthly") else None, colorbar_title=mode,
                               hoverongaps=False, hovertemplate="%{x} %{y}: %{z:.2f}<extra></extra>"))
    fig.add_scatter(x=[MONTHS[pick.month.month-1]], y=[pick.month.year], mode="markers", showlegend=False,
                    marker=dict(symbol="square-open",size=19,color="black",line_width=2), hoverinfo="skip")
    fig.update_yaxes(dtick=1, autorange="reversed")
    plot(finish(fig, max(360, 24*len(matrix))), "story_heat")
    same = changes[(changes.index.month==pick.month.month) & (changes.index.year!=pick.month.year)].dropna()
    if not same.empty:
        st.write(f"For {pick.fuel}, the median change in the other {len(same)} observed occurrences of "
                 f"{pick.month:%B} was {same.median():+.1f}%, compared with {pick.increase_pct:+.1f}% in {pick.month.year}.")


def regional_window(root, files, pick):
    dates = pd.date_range(pick.month-pd.DateOffset(months=3),pick.month+pd.DateOffset(months=6),freq="MS")
    parts = [year_data(root, p.stem, signature(root,p)) for p in files if int(p.stem) in dates.year]
    rows = pd.concat(parts,ignore_index=True)
    return rows.loc[rows.network.eq("Tous les types") & rows.month.isin(dates) & ~rows.partial].copy()


def station_window(root, files, fuel, dates):
    parts = []
    for path in files:
        if int(path.stem) in dates.year:
            frame = load_station_months(root,path.stem,fuel,signature(root,path))
            parts.append(frame.loc[frame.month.isin(dates)])
    return pd.concat(parts,ignore_index=True)


def territories(root, files, geometry, monthly, pick, region, area):
    before = pick.month-pd.DateOffset(months=1)
    rows = regional_window(root, files, pick)
    scoped = rows[rows.fuel.eq(pick.fuel)]
    pivot = scoped.pivot(index="region",columns="month",values="price").reindex(columns=[before,pick.month])
    change = (pivot[pick.month]/pivot[before]-1)*100 - pick.increase_pct
    current = scoped[scoped.month.eq(pick.month) & scoped.region.ne("France")]
    current_nat = monthly[monthly.month.eq(pick.month)]
    left, right = st.columns(2)
    with left:
        st.subheader("Where was the shock strongest?")
        measure = st.radio("Regional benchmark",["Change vs France (pp)", "Price vs France (%)"], horizontal=True)
        gap = change.drop("France",errors="ignore") if measure.startswith("Change") else None
        plot(regional_chart(current,geometry,pick.fuel,current_nat,change_gap=gap),"story_regions")
        delta = change.get(region)
        if region!="France" and pd.notna(delta):
            st.write(f"{area}: the monthly rise differed from France by {delta:+.1f} percentage points.")
        else:
            st.caption("A gap of +2 pp means the regional monthly change exceeded the French change by two percentage points.")
    with right:
        st.subheader(f"How far apart were stations in {area}?")
        dates = episode_window(monthly,pick.fuel,pick.month).dropna(subset=["price"]).index
        try:
            stations = station_window(root,files,pick.fuel,dates)
        except (OSError, RuntimeError, ValueError):
            st.warning("Station details are unavailable. Please retry later.")
            return
        if region!="France":
            stations = stations[stations.region.eq(region)]
        grouped = stations.groupby("month").price
        band = pd.DataFrame({"low":grouped.quantile(.1),"high":grouped.quantile(.9),"median":grouped.median(),"n":grouped.count()})
        band = band.reindex(pd.date_range(pick.month-pd.DateOffset(months=3), pick.month+pd.DateOffset(months=6), freq="MS"))
        band.loc[band.n.lt(2),["low","high"]] = float("nan")
        fig = go.Figure()
        for col, label in [("low","P10"),("high","P90"),("median","Median")]:
            fig.add_scatter(x=band.index,y=band[col],name=label,mode="lines+markers",connectgaps=False,
                            fill="tonexty" if col=="high" else None,line_color=COLORS[pick.fuel])
        fig.update_layout(yaxis_title="Station price (€/L)")
        plot(finish(fig,380),"story_spread")
        shock = band.loc[pick.month]
        if pd.notna(shock.low):
            st.write(f"In {pick.month:%B}, the middle 80% of {int(shock.n):,} reporting stations spanned "
                     f"€{50*(shock.high-shock.low):.2f} per 50 L. Compare nearby station prices before choosing where to fill up.")
        else:
            st.info("Too few stations reported prices here to estimate a spread.")
    st.subheader("Did the number of reporting stations change?")
    pair = pd.DatetimeIndex([before,pick.month])
    selected = rows.loc[rows.region.eq(region) & rows.month.isin(pair)]
    coverage = selected.pivot(index="month", columns="fuel", values="stations").reindex(index=pair, columns=FUELS_ORDER)
    fig = go.Figure()
    for date, color in zip(pair, ["#899c90", "#196849"]):
        fig.add_bar(x=FUELS_ORDER, y=coverage.loc[date], name=date.strftime("%b %Y"), marker_color=color)
    fig.update_layout(barmode="group", yaxis_title="Average reporting stations per calendar day")
    plot(finish(fig,320), "story_coverage")
    daily = coverage[pick.fuel]
    if daily.notna().all():
        st.write(f"For {pick.fuel} in {area}, an average of {daily.at[before]:,.0f} stations reported per day before "
                 f"the shock and {daily.at[pick.month]:,.0f} during it. A change in the reporting population can affect the average.")
    if st.toggle("Show latest availability and shortage reports"):
        availability.render(root)


def budget(root, files, monthly, pick, region, area, page):
    litres = st.number_input("Monthly fuel volume (litres)", min_value=1, max_value=10000, value=50)
    dates = pd.date_range(pick.month,pick.month+pd.DateOffset(months=6),freq="MS")
    rows = monthly if region=="France" else regional_window(root,files,pick)
    if region!="France":
        rows = rows[rows.region.eq(region)]
    prices = complete_prices(rows,pick.fuel)
    baseline = prices.get(pick.month-pd.DateOffset(months=1))
    costs = (prices.reindex(dates)-baseline)*litres if pd.notna(baseline) else pd.Series(float("nan"), index=dates)
    observed = costs.dropna()
    if observed.empty:
        st.info("No complete baseline and comparison month for this region.")
        return
    st.subheader(f"What did the shock cost a driver in {area}?")
    fig = go.Figure(go.Bar(x=dates,y=costs,name="Monthly difference",marker_color=COLORS[pick.fuel]))
    fig.add_scatter(x=dates,y=costs.cumsum(),mode="lines+markers",name="Observed cumulative difference",line_color="#24382e",connectgaps=False)
    fig.add_hline(y=0,line_color="#9ca9a2")
    fig.update_layout(yaxis_title="Difference from pre-shock spending (€)",hovermode="x unified")
    plot(finish(fig,390),"story_cost")
    st.write(f"At {litres:,} L per month, the total difference was €{observed.sum():+.2f} across "
             f"{len(observed)} of 7 months, relative to buying the same volume at the {pick.month-pd.DateOffset(months=1):%B %Y} price. "
             f"By {observed.index[-1]:%B %Y}, the monthly difference was €{observed.iloc[-1]:+.2f}.")
    st.caption("Only complete observed months enter the total. Negative values reduce the cumulative cost.")
    if page is not None:
        st.page_link(page,label="Test a budget using mileage and consumption",icon=":material/calculate:")


def render_story(root, files, geometry, monthly, budget_page):
    a,b,c = st.columns([1,1,2])
    year = a.selectbox("Year of shock",["All years"]+[p.stem for p in reversed(files)])
    fuel = b.selectbox("Fuel in ranking",["All fuels"]+FUELS_ORDER)
    ranking = top_increases(monthly,fuel=None if fuel=="All fuels" else fuel,year=None if year=="All years" else int(year))
    if ranking.empty:
        st.info("No price rise between consecutive complete months for this selection.")
        return
    options = {f"{r.fuel} · {r.month:%B %Y} (+{r.increase_pct:.1f}%)":r for r in ranking.itertuples()}
    pick = options[c.selectbox("Episode to investigate",list(options))]
    names = {"France":"France"} | {f["properties"]["code"]:f["properties"]["nom"] for f in geometry["features"] if f["properties"]["code"] in {"11","24","27","28","32","44","52","53","75","76","84","93","94"}}
    area = st.selectbox("Area for stations and budget",list(names),format_func=names.get)
    identify_tab,compare_tab,area_tab,budget_tab = st.tabs(["Identify the shock","Compare fuels","Explore territories","Calculate the budget"],key="story_chapter",on_change="rerun")
    if identify_tab.open:
        with identify_tab:
            identify(monthly,ranking,pick)
    if compare_tab.open:
        with compare_tab:
            compare(monthly,pick)
    if area_tab.open:
        with area_tab:
            territories(root,files,geometry,monthly,pick,area,names[area])
    if budget_tab.open:
        with budget_tab:
            budget(root,files,monthly,pick,area,names[area],budget_page)
    with st.expander("Data and calculation method"):
        st.write(f"French government pump-price archives, {files[0].stem}–{files[-1].stem}. Monthly means weight each reported day equally. "
                 "Each station contributes its final declaration of the day when that declaration passes quality checks; missing days are never filled forward. Rankings, comparisons and spending scenarios require complete calendar months. "
                 "Averages are nominal and unweighted by sales. Event sources provide context; causal contributions have not been estimated.")
