"""Shared manual refresh control; never downloads on page load."""
from src.storage.published import published
import streamlit as st


def render(root, key='update_local_data'):
    if published(root):
        st.link_button("Update data", "https://github.com/alex-05-20/Fuel_analyser/actions/workflows/fuel-data.yml",
                       icon=":material/refresh:", type="primary", width="stretch",
                       help="Updated daily. Repository maintainers can also select Run workflow on GitHub.")
        return
    if st.button('Update data', icon=':material/refresh:', key=key, type='primary', width='stretch', wrap=True,
                 help='Requires Internet. Preparation may take several minutes.'):
        from scripts.update_local import update
        try:
            with st.spinner('Downloading and preparing official sources…'):
                update(root)
            st.cache_data.clear()
        except Exception:
            st.error('Update incomplete. Check your connection and local files. Downloads are prepared separately before publication.')
        else:
            st.success('Data updated. Summaries will be recalculated on the next visit.')
