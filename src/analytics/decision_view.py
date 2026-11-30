"""Decision support for drivers, calculated from national monthly declarations."""
import pandas as pd
import streamlit as st

from src.analytics.national_story import comparison
from src.analytics.overview import load_overview
from src.analytics.overview_data import signature


def render(root, budget_page=None):
    st.title("Decision Support / Recommendations")
    st.write("How much extra should a driver in France set aside when fuel prices change?")
    files = sorted((root / "data/cleaned/historical").glob("[0-9][0-9][0-9][0-9].parquet"))
    if not files:
        st.info("The national price archive is unavailable.")
        return
    monthly, _ = load_overview(root, tuple(signature(root, path) for path in files))
    prices = monthly.loc[monthly.partial.eq(False)].pivot(index="month", columns="fuel", values="price")
    st.subheader("Three key insights")
    cases = [
        ("2020-04", "SP95", "E85", "April 2020 · The savings depended on the fuel"),
        ("2022-03", "Gazole", "GPLc", "March 2022 · Diesel drivers faced a larger increase"),
        ("2023-01", "E85", "E10", "January 2023 · Different percentages, similar bills"),
    ]
    for month, first, second, title in cases:
        pair = comparison(prices, month).reindex([first, second])
        with st.container(border=True):
            st.markdown(f"**{title}**")
            if pair.Change.isna().any():
                st.caption("Comparable complete months are missing from this archive.")
                continue
            for fuel, row in pair.iterrows():
                st.write(f"{fuel}: {row.Change:+.1f}% on the previous month, or €{row.Budget:+.2f} per 50 L.")
    st.subheader("Two recommendations")
    shock = comparison(prices, "2022-03").reindex(["Gazole"]).iloc[0]
    st.markdown("**1. Set the monthly allowance using the litres you actually buy.**")
    if pd.notna(shock.Budget):
        st.write(f"For someone buying 100 L of diesel per month, the March 2022 rise added €{2*shock.Budget:.2f} relative to February.")
        if budget_page and st.button("Calculate this diesel scenario for my mileage"):
            st.session_state["incoming_fuel_event"] = ("2022-03", "Gazole", float(shock.Before), float(shock.During))
            st.switch_page(budget_page)
    st.markdown("**2. Review the allowance as new prices arrive.**")
    e85 = prices.reindex(index=pd.to_datetime(["2022-12-01", "2023-01-01", "2023-07-01"]), columns=["E85"]).iloc[:, 0]
    if e85.notna().all():
        base, jan, july = e85
        st.write(f"Relative to December 2022, a 50 L E85 fill-up cost €{50*(jan-base):.2f} extra in January and €{50*(july-base):.2f} extra in July. Recalculate before applying the January allowance to later months.")
    else:
        st.caption("The December, January and July observations are needed for this comparison.")
    st.subheader("One limitation")
    st.write("Station declarations measure the combined movement at the pump. They cannot isolate how much a war, a rebate or another factor contributed to a particular change.")
