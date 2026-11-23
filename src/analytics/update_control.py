"""Shared manual refresh control; never downloads on page load."""
import streamlit as st


def render(root, key='update_local_data'):
    if st.button('Update data', icon=':material/refresh:', key=key, type='primary', width='stretch', wrap=True,
                 help='Requires Internet. Preparation may take several minutes. Close notebooks using the files before updating.'):
        from scripts.update_local import update
        try:
            with st.spinner('Downloading and preparing official sources…'):
                update(root)
            st.cache_data.clear()
        except Exception:
            st.error('Update incomplete. Check your connection and local files. Downloads are prepared separately before publication.')
        else:
            st.success('Data updated. Summaries will be recalculated on the next visit.')
