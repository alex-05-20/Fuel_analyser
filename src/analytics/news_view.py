import os
import streamlit as st
from src.analytics.news_refresh import refresh


def render(root):
    st.title("Fuel news in France")
    st.caption("Prices, supply and regulation · Last 30 days")
    manual = st.button("Refresh news",icon=":material/refresh:")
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
    st.caption("Edition · "+edition["as_of"])
    st.subheader("What could change pump prices?")
    findings = edition.get("findings",[])
    if not findings:
        st.info("No new AI briefing is available for this edition.")
        prior = edition.get("previous_summary",{})
        if prior:
            st.caption("Previous briefing · "+prior["as_of"])
            findings = prior["findings"]
    for item in findings:
        with st.container(border=True):
            st.write(item["fact"])
            st.write(item["impact"])
            st.link_button(item["publisher"],item["url"])
    st.subheader("Source articles")
    if not edition["events"]:
        st.write("No matching publication found in the available coverage.")
    for group in edition["events"]:
        first = group[0]
        with st.container(border=True):
            st.write(first["title"])
            st.caption(" · ".join(filter(None,[first["date"],first.get("territory"),first.get("fuel")])))
            for source in group:
                if source.get("legal_status"):
                    st.caption(source["legal_status"])
                if source.get("effective_date"):
                    st.caption("Effective date · "+source["effective_date"])
                if source.get("legal_url"):
                    st.link_button("Official legal text",source["legal_url"])
                st.link_button(source["publisher"],source["url"])
    with st.expander("Source coverage"):
        for name,status in edition.get("status",{}).items():
            st.text(f"{name}: {status}")

