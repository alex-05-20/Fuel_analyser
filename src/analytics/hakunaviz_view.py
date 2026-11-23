"""Optional online assistant; local analysis remains usable without the provider."""
import os
import time
import streamlit as st
from src.analytics.hakunaviz_agent import request_plan
from src.analytics.hakunaviz_data import catalog, build


def render(root):
    st.title('Hakunaviz')
    st.subheader('Your question. Your data. Your visualization.')
    st.caption('Describe a chart in English or French. Hakunaviz uses the same local data and calculation rules as the dashboard.')
    try:
        years, regions, _ = catalog(root)
    except (OSError, ValueError, KeyError):
        st.error('The local data catalogue is unavailable. Check Data & methodology.')
        return
    if not years:
        st.info('Prepare the local historical archives before using Hakunaviz.')
        return
    with st.container(border=True, key='panel_hakunaviz_examples'):
        st.markdown('**What would you like to explore?**')
        st.markdown('''- Compare all six fuels over all years.
- Show an E10 year-by-month heatmap.
- Map regional Gazole price gaps in 2022.
- Which fuels are available at motorway stations?''')
        st.caption(f'Local archives: {min(years)}–{max(years)} · Monthly prices · Regional comparisons · Current availability')
    st.caption('Online feature: submitting sends your question and the data catalogue to Groq. Price records stay on this computer. Avoid personal information in your question. Shared provider quotas apply; no request is sent when opening this page.')
    try:
        key = st.secrets.get('GROQ_API_KEY', '') or os.environ.get('GROQ_API_KEY', '')
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        key = os.environ.get('GROQ_API_KEY', '')
    if not key:
        st.info('Hakunaviz is not configured on this computer. Add GROQ_API_KEY to the local .streamlit/secrets.toml file. Other pages work offline.')
    with st.container():
        prompt = st.chat_input('Describe your chart, fuels, period and area…', key='hakunaviz_prompt', max_chars=2000, disabled=not bool(key), submit_mode='disable')
    if prompt:
        if time.monotonic() - st.session_state.get('hakunaviz_last_call', 0) < 10:
            st.warning('Please wait a few seconds before submitting another request.')
        else:
            st.session_state['hakunaviz_last_call'] = time.monotonic()
            st.session_state.pop('hakunaviz_result', None)
            st.session_state['hakunaviz_question'] = prompt
            try:
                with st.spinner('Interpreting your request…'):
                    plan = request_plan(prompt, key, years, regions)
                if plan['kind'] == 'clarification':
                    st.session_state['hakunaviz_result'] = {'clarification': plan['clarification'] or 'Please specify a supported chart and its filters.'}
                else:
                    with st.spinner('Calculating from local data…'):
                        fig, table, method, title = build(root, plan)
                    st.session_state['hakunaviz_result'] = dict(fig=fig, table=table, method=method, title=title, plan=plan)
            except (OSError, ValueError, ImportError, RuntimeError, KeyError):
                # Never display provider payloads, secrets, or untrusted tracebacks.
                import sys
                error = sys.exception()
                message = str(error) if isinstance(error, ValueError) else 'Local analysis could not be prepared. Check the data and retry.'
                st.session_state['hakunaviz_result'] = {'error': message}
    result = st.session_state.get('hakunaviz_result')
    if result:
        with st.chat_message('user'):
            st.text(st.session_state.get('hakunaviz_question', ''))
        with st.chat_message('assistant'):
            if 'error' in result:
                st.error(result['error'])
            elif 'clarification' in result:
                st.text(result['clarification'])
                st.caption('Send a new, complete request including the clarification. Requests are independent.')
            else:
                plan = result['plan']
                st.subheader(result['title'])
                road = {'all': 'All road types', 'road': 'Road', 'motorway': 'Motorway'}[plan['network']]
                dates = 'Latest local snapshot' if plan['kind'] == 'availability' else f"{plan['start'] or 'First available month'} → {plan['end'] or 'Last available month'}"
                st.caption(f"{', '.join(plan['fuels'])} · {regions[plan['region']]} · {road} · {dates}")
                st.plotly_chart(result['fig'], theme=None, width='stretch', key='hakunaviz_chart', alt=result['title'])
                with st.expander('Calculation and coverage', expanded=True):
                    st.write(result['method'])
                    st.caption('AI interprets the request; the application calculates these results. This chart does not establish political or economic causality. Each new request replaces the previous chart.')
                with st.expander('Chart data'):
                    st.dataframe(result['table'], hide_index=True, width='stretch', alt='Local data used for the chart')
                    st.download_button('Download chart data (CSV)', result['table'].to_csv(index=False).encode('utf-8-sig'), 'hakunaviz_chart.csv', 'text/csv', key='hakunaviz_download')
        if st.button('Clear result', key='hakunaviz_clear'):
            st.session_state.pop('hakunaviz_result', None)
            st.session_state.pop('hakunaviz_question', None)
            st.rerun()
