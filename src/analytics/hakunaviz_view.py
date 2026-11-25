"""Optional online assistant; local analysis remains usable without the provider."""
import os
import base64
import copy
import uuid
from datetime import datetime
import time
import streamlit as st
from src.analytics.hakunaviz_agent import request_plan
from src.analytics.hakunaviz_data import catalog, build


def save_chart():
    result = st.session_state.get('hakunaviz_result')
    if not result or 'fig' not in result:
        return
    saved = st.session_state.setdefault('hakunaviz_saved', {})
    chart_id = result['chart_id']
    if chart_id not in saved:
        saved[chart_id] = {'result': copy.deepcopy(result), 'question': st.session_state.get('hakunaviz_question', ''),
                           'saved_at': datetime.now().strftime('%H:%M')}


def open_chart(chart_id):
    item = st.session_state.get('hakunaviz_saved', {}).get(chart_id)
    if item:
        st.session_state['hakunaviz_result'] = copy.deepcopy(item['result'])
        st.session_state['hakunaviz_question'] = item['question']
        st.session_state['hakunaviz_prompt'] = ''


def saved_charts():
    saved = st.session_state.get('hakunaviz_saved', {})
    with st.expander(f'Saved charts ({len(saved)})', icon=':material/bookmarks:'):
        st.caption('Private to this session. Closing or reloading the session can clear these charts; download the CSV to keep the data.')
        if not saved:
            st.caption('Create a chart, then click Save chart to keep it here.')
        for chart_id, item in reversed(list(saved.items())):
            with st.container(horizontal=True, vertical_alignment='center'):
                plan = item['result']['plan']
                st.markdown('**' + item['result']['title'] + '**')
                st.caption(', '.join(plan['fuels']) + ' · ' + (plan['start'] or 'All available') + ' · ' + item['saved_at'])
                st.button('Open', key='hakunaviz_open_' + chart_id, on_click=open_chart, args=(chart_id,), icon=':material/open_in_new:')


def clear_result():
    st.session_state.pop('hakunaviz_result', None)
    st.session_state.pop('hakunaviz_question', None)
    st.session_state['hakunaviz_prompt'] = ''


def render(root):
    from src.analytics.hakunaviz_style import STYLE
    st.html(STYLE)
    with st.container(key='hakunaviz_workspace'):
        render_workspace(root)


def render_workspace(root):
    logo = (root / 'assets/branding/hakunaviz.svg').read_text(encoding='utf-8')
    logo = '<img alt="Hakunaviz logo" src="data:image/svg+xml;base64,' + base64.b64encode(logo.encode('utf-8')).decode('ascii') + '" />'
    with st.container(key='hakunaviz_toolbar', horizontal=True, vertical_alignment='center'):
        st.html('<div class="hv-brand">' + logo + '<div>Hakunaviz<small>Fuel Analyser · AI workspace</small></div></div>')
        st.button('New chart', icon=':material/add:', key='hakunaviz_clear', on_click=clear_result, help='Clear the current chart and start a new request.')
    try:
        years, regions, _ = catalog(root)
    except (OSError, ValueError, KeyError):
        st.error('The local data catalogue is unavailable. Check Data & methodology.')
        return
    if not years:
        st.info('Prepare the local historical archives before using Hakunaviz.')
        return
    saved_charts()
    if not st.session_state.get('hakunaviz_result'):
        st.html('<div class="hv-hero"><div class="hv-orb">' + logo + '</div><div class="hv-kicker">From questions to insights</div><h1>What would you like to explore?</h1><p>Turn your fuel data into a clear picture.<br>Ask in English or French. Your data does the talking.</p></div>')
        examples = [
            ('Explore price trends', 'Show monthly prices for all six fuels over all available years.', ':material/show_chart:'),
            ('Compare fuels', 'Compare average prices of all six fuels over all available years.', ':material/bar_chart:'),
            ('Map regional gaps', 'Map regional Gazole price gaps over all available years.', ':material/map:'),
            ('Find price jumps', 'Show the ten largest monthly price increases for all fuels over all years.', ':material/trending_up:'),
            ('See a heatmap', 'Show an E10 year-by-month heatmap over all available years.', ':material/grid_view:'),
            ('Check availability', 'Compare current availability for all six fuels in France.', ':material/local_gas_station:'),
        ]
        with st.container(key='hakunaviz_suggestions', horizontal=True, horizontal_alignment='center', gap='small'):
            for index, (label, example, icon) in enumerate(examples):
                if st.button(label, icon=icon, key=f'hakunaviz_example_{index}', help='Fill the message box; review it before sending.'):
                    st.session_state['hakunaviz_prompt'] = example
    output = st.container()
    try:
        key = st.secrets.get('GROQ_API_KEY', '') or os.environ.get('GROQ_API_KEY', '')
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        key = os.environ.get('GROQ_API_KEY', '')
    if not key:
        st.info('Hakunaviz is not configured on this computer. Add GROQ_API_KEY to the local .streamlit/secrets.toml file. Other pages work offline.')
    with st.container(key='hakunaviz_composer'):
        prompt = st.chat_input('Describe your chart, fuels, period and area…', key='hakunaviz_prompt', max_chars=2000, disabled=not bool(key), submit_mode='disable')
    with st.container(key='hakunaviz_privacy'):
        st.caption(f'Local archives {min(years)}–{max(years)} · Six fuels · Plotly charts')
        st.caption('Only your question and the data catalogue are sent to Groq. Price records stay local. Internet and shared free-plan quota required.')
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
                    st.session_state['hakunaviz_result'] = dict(fig=fig, table=table, method=method, title=title, plan=plan, chart_id=uuid.uuid4().hex)
            except (OSError, ValueError, ImportError, RuntimeError, KeyError):
                # Never display provider payloads, secrets, or untrusted tracebacks.
                import sys
                error = sys.exception()
                message = str(error) if isinstance(error, ValueError) else 'Local analysis could not be prepared. Check the data and retry.'
                st.session_state['hakunaviz_result'] = {'error': message}
            st.rerun()
    result = st.session_state.get('hakunaviz_result')
    if result:
        with output:
            with st.chat_message('user'):
                st.text(st.session_state.get('hakunaviz_question', ''))
            with st.chat_message('assistant', avatar=str(root / 'assets/branding/hakunaviz.svg')):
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
                    already_saved = result['chart_id'] in st.session_state.get('hakunaviz_saved', {})
                    st.button('Saved' if already_saved else 'Save chart', key='hakunaviz_save', icon=':material/bookmark:', disabled=already_saved, on_click=save_chart, type='primary')
                    with st.expander('Calculation and coverage', expanded=False):
                        st.write(result['method'])
                        st.caption('AI interprets the request; the application calculates these results. This chart does not establish political or economic causality. Each new request replaces the previous chart.')
                    with st.expander('Chart data'):
                        st.dataframe(result['table'], hide_index=True, width='stretch', alt='Local data used for the chart')
                        st.download_button('Download chart data (CSV)', result['table'].to_csv(index=False).encode('utf-8-sig'), 'hakunaviz_chart.csv', 'text/csv', key='hakunaviz_download')
