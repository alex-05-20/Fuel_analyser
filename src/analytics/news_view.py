import os
import re
from decimal import Decimal, InvalidOperation
from datetime import datetime
from src.ingestion.news_sources import PARIS
import streamlit as st
from src.analytics.news_refresh import refresh


def edition_time(value):
    timestamp = datetime.fromisoformat(value)
    return timestamp.astimezone(PARIS).strftime('%d %b %Y, %H:%M Paris time')


def bulletin_prices(article):
    if article.get("publisher") != "Ministry of Ecological Transition" or article.get("fuel") != "SP95-E10":
        return None
    values = (article.get("current_cents"), article.get("previous_cents"))
    if None in values:
        values = re.findall(r"(\d+(?:[.,]\d+)?) cents per litre", article.get("evidence", ""))
        if len(values) != 2:
            return None
    try:
        pair = tuple(Decimal(str(value).replace(",", ".")) for value in values)
    except InvalidOperation:
        return None
    if all(value.is_finite() and value > 0 for value in pair):
        return pair
    return None


def render_weekly(article, prices):
    current, previous = prices
    delta = current - previous
    tank = Decimal("0.50")
    with st.container(border=True):
        st.caption(f"Observed at the pump · France · {article['date']}")
        st.markdown("**What changed for an E10 driver?**")
        left, right = st.columns(2)
        left.metric("National E10 price", f"{current / 100:.3f} €/L", f"{delta:+.2f} c/L vs last week", delta_color="inverse")
        right.metric("50 L fill-up", f"€{current * tank:.2f}", f"{delta * tank:+.2f} € vs last week", delta_color="inverse")
        st.write(f"If the price holds here, 50 L would cost €{current*tank:.2f}. "
                 f"If the weekly movement repeated, the same fill-up would cost €{(current+delta)*tank:.2f}."
                 if current+delta > 0 and delta else f"At this price, 50 L costs €{current*tank:.2f}.")
        st.caption("Budget scenarios at a fixed volume. The bulletin measures past prices and gives no direction for next week.")
        st.link_button("Read weekly bulletin", article["url"])


def render(root):
    header, action = st.columns([4, 1], vertical_alignment="center")
    with header:
        st.title("Fuel news in France")
        st.caption("Last 30 days")
    with action:
        manual = st.button("Refresh news", icon=":material/refresh:", type="primary")
    key = os.environ.get("GROQ_API_KEY","")
    if not key:
        try:
            key = st.secrets.get("GROQ_API_KEY","")
        except (FileNotFoundError,st.errors.StreamlitSecretNotFoundError):
            pass
    with st.spinner("Checking the latest edition…"):
        edition, notice = refresh(root,key,manual)
    if notice:
        st.warning(notice)
    if not edition:
        return
    st.caption("Edition · " + edition_time(edition["as_of"]))
    events = edition["events"]
    st.subheader("Source articles")
    # Prefer editorial stories in the feed. Bulletins have their own analysis below.
    groups = sorted(events, key=lambda group: group[0]["date"], reverse=True)
    groups.sort(key=lambda group: group[0]["publisher"] == "Ministry of Ecological Transition")
    show_all = len(groups) > 5 and st.toggle(f"Show all {len(groups)} stories")
    if not groups:
        st.info("No matching articles were found in this edition. Use Refresh news to check the publishers again.")
    for group in (groups if show_all else groups[:5]):
        first = group[0]
        with st.container(border=True, gap="small"):
            st.caption(f"{first['publisher']} · {first['date']}")
            st.link_button(first["title"], first["url"], icon=":material/open_in_new:")
            if first.get("evidence"):
                st.text(first["evidence"])
            for source in group:
                if source is not first:
                    st.link_button(source["publisher"], source["url"])
                if source.get("legal_status"):
                    st.caption(source["legal_status"])
                if source.get("effective_date"):
                    st.caption("Effective date · " + source["effective_date"])
                if source.get("legal_url"):
                    st.link_button("Official legal text", source["legal_url"])
    st.subheader("What could change pump prices?")
    by_url = {article["url"]: article for group in events for article in group}
    bulletins = [(article, prices) for article in by_url.values() if (prices := bulletin_prices(article))]
    if bulletins:
        article, prices = max(bulletins, key=lambda row: row[0]["date"])
        render_weekly(article, prices)

    findings = edition.get("findings", [])
    prior = edition.get("previous_summary") or {}
    reused = False
    if not findings and prior:
        findings = [item for item in prior.get("findings", []) if item.get("url") in by_url
                    and item.get("quote") and item["quote"] in by_url[item["url"]].get("evidence", "")]
        reused = bool(findings)
    bulletin_urls = {article["url"] for article, _ in bulletins}
    signals = [item for item in findings if item.get("url") in by_url and item["url"] not in bulletin_urls]
    if reused and signals:
        st.caption("Briefing prepared " + edition_time(prior["as_of"]))
    if not any(item["impact"].strip().casefold() != "impact uncertain" for item in signals):
        st.info("This edition has no verified signal for the next move in French pump prices.")
    for index, item in enumerate(signals):
        article = by_url[item["url"]]
        with st.container(border=True, key=f"panel_news_finding_{index}", gap="small"):
            st.caption(" · ".join(filter(None, [article.get("date"), article.get("fuel"), item["publisher"]])))
            st.write(item["fact"])
            st.markdown("**What this could mean at the pump**")
            if item["impact"].strip().casefold() == "impact uncertain":
                st.write("The report does not yet establish a price direction.")
            else:
                st.write(item["impact"])
            if article.get("effective_date"):
                st.caption("Effective date · " + article["effective_date"])
            st.link_button("Read source", item["url"], icon=":material/open_in_new:")
    with st.expander("Source coverage"):
        for name,status in edition.get("status",{}).items():
            st.text(f"{name}: {status}")

