"""Economic events placed alongside observed French pump prices."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.analytics.overview_charts import evolution_chart, finish
from src.analytics.overview_data import FUELS_ORDER

# Dates are comparison months. Sources describe the market or policy in that period.
EVENTS = {
    "2008-12": ("Demand downturn", "Brent fell sharply from its July peak as global oil demand weakened.", "https://www.insee.fr/fr/statistiques/fichier/1407818/mars2009_f1.pdf"),
    "2014-12": ("Abundant oil supply", "INSEE recorded another fall in Brent as US and OPEC production kept supply abundant.", "https://www.insee.fr/fr/statistiques/1564846"),
    "2020-04": ("Pandemic demand shock", "Travel restrictions curtailed mobility. Global oil demand fell sharply in the first half of 2020.", "https://www.insee.fr/fr/statistiques/fichier/5232035/ndc-mars-2021-cours-mp.pdf"),
    "2022-03": ("War in Ukraine", "Following Russia’s invasion of Ukraine, sanctions and fears of tighter energy supply drove crude prices higher in early March.", "https://www.insee.fr/fr/statistiques/fichier/6215335/ndc-mars-2022-eclairage-9.pdf"),
    "2023-01": ("Fuel rebates end", "France’s pump-price rebates ended. INSEE identifies their withdrawal as a contributor to the rebound in petroleum-product prices.", "https://www.insee.fr/fr/statistiques/6801734"),
}


def comparison(prices, month):
    date = pd.Timestamp(month)
    pair = prices.reindex([date - pd.DateOffset(months=1), date])
    before, during = pair.iloc[0], pair.iloc[1]
    return pd.DataFrame({"Before": before, "During": during,
                         "Change": (during / before.where(before > 0) - 1) * 100,
                         "Budget": (during - before) * 50})


def select_marker():
    points = st.session_state["national_history"]["selection"]["points"]
    if points:
        event = points[-1].get("customdata")
        if isinstance(event, str) and event in EVENTS:
            st.session_state["national_event"] = event


def render_national(monthly, budget_page=None):
    prices = monthly.loc[~monthly.partial].pivot(index="month", columns="fuel", values="price").reindex(columns=FUELS_ORDER)
    events = [key for key in EVENTS if prices.index.min() <= pd.Timestamp(key) <= prices.index.max()]
    fig = evolution_chart(monthly)
    st.subheader("Oil markets, public policy and the price at the pump")
    if not events:
        st.plotly_chart(fig, theme=None, width="stretch")
        st.info("The local archive does not cover the documented events.")
        return
    for key in events:
        fig.add_vline(x=pd.Timestamp(key).to_pydatetime(), line_width=1, line_dash="dot", line_color="#69766e")
    for month, label, level in [("2020-04", "Apr 2020 · Pandemic", .89),
                                ("2022-03", "Mar 2022 · War in Ukraine", .79),
                                ("2023-01", "Jan 2023 · Rebates end", .69)]:
        if month in events:
            fig.add_annotation(x=pd.Timestamp(month), y=level, yref="paper", text=label,
                               showarrow=False, bgcolor="white", font=dict(size=11))
    fig.add_scatter(x=[pd.Timestamp(key) for key in events], y=[1]*len(events), yaxis="y2",
                    name="Documented events", mode="markers", marker=dict(symbol="diamond", size=13, color="#263d33"),
                    customdata=events, text=[EVENTS[key][0] for key in events],
                    hovertemplate="%{x|%B %Y} · %{text}<extra></extra>")
    fig.update_layout(yaxis2=dict(overlaying="y",range=[0,1.08],visible=False), clickmode="event+select")
    st.plotly_chart(fig, key="national_history", width="stretch", theme=None, on_select=select_marker, selection_mode="points")
    key = st.selectbox("Explore a documented event", events, index=events.index('2022-03') if '2022-03' in events else len(events)-1, key="national_event",
                       format_func=lambda value: f"{pd.Timestamp(value):%b %Y} · {EVENTS[value][0]}")
    title, context, source = EVENTS[key]
    detail = comparison(prices,key).dropna(subset=["Change"])
    if detail.empty:
        st.info("No fuel has comparable observations in both months.")
        return
    st.subheader(f"What changed for a 50 L fill-up in {pd.Timestamp(key):%B %Y}?")
    st.markdown(f"{context} [INSEE report]({source})")
    largest = detail.Budget.abs().idxmax()
    row = detail.loc[largest]
    st.write(f"The French average for {largest} moved from €{row.Before:.3f}/L to €{row.During:.3f}/L. "
             f"A 50 L fill-up cost €{abs(row.Budget):.2f} {'more' if row.Budget >= 0 else 'less'} than the previous month.")
    fig = go.Figure()
    for col,date,color in [("Before",pd.Timestamp(key)-pd.DateOffset(months=1),"#9aa8a0"),("During",pd.Timestamp(key),"#196849")]:
        fig.add_bar(x=detail.index,y=detail[col]*50,name=date.strftime("%B %Y"),marker_color=color,
                    text=[f"{v:+.2f} €" for v in detail.Budget] if col=="During" else None,
                    textposition="outside", cliponaxis=False, hovertemplate="%{x}: €%{y:.2f}<extra>%{fullData.name}</extra>")
    fig.update_layout(barmode="group",yaxis_title="Price of 50 L (€)",legend_orientation="h")
    st.plotly_chart(finish(fig,330),key="national_fill",theme=None,width="stretch")
    if key == "2023-01" and {"E85","E10"}.issubset(detail.index):
        e85, e10 = detail.loc["E85"], detail.loc["E10"]
        st.write(f"E85 rose {e85.Change:.1f}% and E10 rose {e10.Change:.1f}%. Because E85 started cheaper, "
                 f"the extra cost per 50 L was nearly equal: €{e85.Budget:.2f} and €{e10.Budget:.2f}, respectively.")
    matrix = pd.DataFrame({item: comparison(prices,item).Change for item in events}).T
    st.subheader("Did the same fuels rise most in every event?")
    labels = [f"{pd.Timestamp(item):%b %Y} · {EVENTS[item][0]}" for item in events]
    fig = go.Figure(go.Heatmap(x=matrix.columns,y=labels,z=matrix.values,zmid=0,colorscale="RdBu_r",
                    text=matrix.map(lambda v: "" if pd.isna(v) else f"{v:+.1f}%").values, texttemplate="%{text}",hoverongaps=False,hovertemplate="%{y}<br>%{x}: %{z:+.1f}%<extra></extra>",
                    colorbar_title="Change (%)"))
    row = events.index(key)
    fig.add_shape(type="rect", xref="paper", x0=0, x1=1, y0=row-.49, y1=row+.49, line=dict(color="#243a2e", width=2))
    fig.update_yaxes(autorange="reversed",automargin=True)
    st.plotly_chart(finish(fig,330),key="national_matrix",theme=None,width="stretch")
    st.caption("Cells compare consecutive complete months. Blank cells indicate missing comparisons. The archive measures the total movement at the pump; other factors may also contribute.")
    if budget_page is not None:
        fuel = st.selectbox("Fuel for my budget", detail.index.tolist(), index=detail.index.get_loc(largest))
        if st.button("Calculate this change for my monthly fuel use", type="primary"):
            st.session_state["incoming_fuel_event"] = (key, fuel, float(detail.at[fuel,"Before"]), float(detail.at[fuel,"During"]))
            st.switch_page(budget_page)
