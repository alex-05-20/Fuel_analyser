import os
from datetime import datetime
from src.ingestion.news_sources import PARIS
import streamlit as st
from src.analytics.news_refresh import refresh


def edition_time(value):
    timestamp = datetime.fromisoformat(value)
    return timestamp.astimezone(PARIS).strftime('%d %b %Y, %H:%M Paris time')


def render(root):
    header, action = st.columns([4, 1], vertical_alignment="center")
    with header:
        st.title("Fuel news in France")
        st.caption("Prices, supply and regulation · Last 30 days")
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
    st.subheader("What could change pump prices?")
    findings = edition.get("findings",[])
    if not findings:
        st.info("No new AI briefing is available for this edition.")
        prior = edition.get("previous_summary",{})
        if prior:
            st.caption("Previous briefing · " + edition_time(prior["as_of"]))
            findings = prior["findings"]
    events = edition["events"]
    by_url = {article["url"]: article for group in events for article in group}
    for index, item in enumerate(findings):
        article = by_url.get(item["url"], {})
        with st.container(border=True, key=f"panel_news_finding_{index}", gap="small"):
            metadata = [article.get("date"), article.get("fuel"), item["publisher"]]
            st.caption(" · ".join(filter(None, metadata)))
            st.write(item["fact"])
            if item["impact"].strip().casefold() == "impact uncertain":
                st.caption("Price outlook · The source does not establish a future impact.")
            else:
                st.markdown("**Possible price impact**")
                st.write(item["impact"])
            st.link_button("Read source", item["url"], icon=":material/open_in_new:")
    st.subheader("Source articles")
    if not events:
        st.write("No matching publication found in the available coverage.")
    for group in events:
        first = group[0]
        with st.expander(f"{first['date']} · {first['title']}"):
            metadata = [first.get("territory"), first.get("fuel")]
            if any(metadata):
                st.caption(" · ".join(filter(None, metadata)))
            for source in group:
                if source.get("legal_status"):
                    st.caption(source["legal_status"])
                if source.get("effective_date"):
                    st.caption("Effective date · " + source["effective_date"])
                if source.get("legal_url"):
                    st.link_button("Official legal text", source["legal_url"])
                st.link_button(source["publisher"], source["url"], icon=":material/open_in_new:")
    with st.expander("Source coverage"):
        for name,status in edition.get("status",{}).items():
            st.text(f"{name}: {status}")

