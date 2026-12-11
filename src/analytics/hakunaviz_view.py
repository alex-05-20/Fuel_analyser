"""Optional online assistant; local analysis remains usable without the provider."""
import os
import base64
import copy
import uuid
from datetime import datetime
import time
import streamlit as st
from src.analytics.hakunaviz_histogram import local_histogram_plan
from src.analytics.hakunaviz_agent import FUELS, request_plan
from src.analytics.hakunaviz_data import catalog, build


EXAMPLES = (
    ('Explore price trends', 'Show monthly prices for all six fuels over all available years.', ':material/show_chart:', 'line', None),
    ('Compare fuels', 'Compare average prices of all six fuels over all available years.', ':material/bar_chart:', 'bar', None),
    ('Map regional gaps', 'Map regional Gazole price gaps over all available years.', ':material/map:', 'map', 'Gazole'),
    ('Find price jumps', 'Show the ten largest monthly price increases for all fuels over all years.', ':material/trending_up:', 'increases', None),
    ('See a heatmap', 'Show an E10 year-by-month heatmap over all available years.', ':material/grid_view:', 'heatmap', 'E10'),
    ('Check availability', 'Compare current availability for all six fuels in France.', ':material/local_gas_station:', 'availability', None),
)


def example_plan(prompt):
    for _, question, _, kind, fuel in EXAMPLES:
        if prompt.strip().casefold() == question.casefold():
            return dict(kind=kind, fuels=[fuel] if fuel else FUELS.copy(), region="France",
                        network="all", start=None, end=None, metric="price", clarification="")
    return None


def save_chart(result=None):
    if result is None:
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
        artifact = copy.deepcopy(item['result'])
        st.session_state['hakunaviz_result'] = dict(answer=artifact['title'], outputs=[artifact])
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
                plan = item['result'].get('plan', {})
                st.markdown('**' + item['result']['title'] + '**')
                st.caption(', '.join(plan.get('fuels', [])) + ' · ' + (plan.get('start') or 'Local analysis') + ' · ' + item['saved_at'])
                st.button('Open', key='hakunaviz_open_' + chart_id, on_click=open_chart, args=(chart_id,), icon=':material/open_in_new:')


def clear_result():
    st.session_state.pop("hakunaviz_fillup", None)
    st.session_state.pop("hakunaviz_history", None)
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
    selected_example = None
    if not st.session_state.get('hakunaviz_result'):
        st.html('<div class="hv-hero"><div class="hv-orb">' + logo + '</div><h1>What would you like to explore?</h1><p>Ask in English or French.</p></div>')
        with st.container(key='hakunaviz_suggestions', horizontal=True, horizontal_alignment='center', gap='small'):
            for index, (label, example, icon, _, _) in enumerate(EXAMPLES):
                if st.button(label, icon=icon, key=f'hakunaviz_example_{index}', help='Create this chart from the published fuel data.'):
                    selected_example = example
    output = st.container()
    try:
        key = st.secrets.get('GROQ_API_KEY', '') or os.environ.get('GROQ_API_KEY', '')
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        key = os.environ.get('GROQ_API_KEY', '')
    if not key:
        st.info('The six examples, fill-up costs and department histograms work locally. Free-form AI analysis requires a Groq API key.')
    with st.container(key='hakunaviz_composer'):
        prompt = st.chat_input('Describe your chart, fuels, period and area…', key='hakunaviz_prompt', max_chars=2000, submit_mode='disable')
    with st.container(key='hakunaviz_privacy'):
        st.caption(f'Available archives {min(years)}–{max(years)}')
        st.caption('Groq can receive your question, recent conversation and relevant results, including station details when needed. Full archives are never sent to Groq.')
    prompt = selected_example or prompt
    if prompt:
        from src.analytics.hakunaviz_fillup import interpret, calculate
        fillup = interpret(prompt, st.session_state.get('hakunaviz_fillup'))
        if fillup is not None:
            st.session_state['hakunaviz_question'] = prompt
            st.session_state['hakunaviz_fillup'] = fillup
            try:
                response = calculate(root, fillup)
                st.session_state['hakunaviz_result'] = response
                st.session_state.setdefault('hakunaviz_history', []).extend([
                    dict(role='user',content=prompt),dict(role='assistant',content=response['answer'])])
                if response['outputs']:
                    st.session_state.pop('hakunaviz_fillup', None)
            except (ValueError, OSError, ImportError, KeyError, RuntimeError):
                st.session_state['hakunaviz_result'] = {'error': 'Local historical prices could not be loaded.'}
            st.rerun()
        st.session_state.pop('hakunaviz_fillup', None)
        plan = example_plan(prompt) or local_histogram_plan(prompt)
        if plan is None and time.monotonic() - st.session_state.get('hakunaviz_last_call', 0) < 10:
            st.warning('Please wait a few seconds before submitting another request.')
        else:
            st.session_state.pop('hakunaviz_result', None)
            st.session_state['hakunaviz_question'] = prompt
            try:
                with st.spinner('Interpreting your request…'):
                    if plan is None:
                        if not key:
                            raise ValueError('This request requires a Groq API key.')
                        from src.analytics.hakunaviz_chat import answer
                        history = st.session_state.setdefault('hakunaviz_history', [])
                        st.session_state['hakunaviz_last_call'] = time.monotonic()
                        response = answer(root, prompt, key, years, regions, history)
                        st.session_state['hakunaviz_result'] = response
                        history.extend([dict(role='user',content=prompt),dict(role='assistant',content=response['answer'])])
                        st.rerun()
                if plan['kind'] == 'clarification':
                    st.session_state['hakunaviz_result'] = {'clarification': plan['clarification'] or 'Please specify a supported chart and its filters.'}
                else:
                    with st.spinner('Calculating from local data…'):
                        fig, table, method, title = build(root, plan)
                    st.session_state.setdefault('hakunaviz_history', []).extend([dict(role='user',content=prompt),dict(role='assistant',content=title+' · '+method)])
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
                elif 'answer' in result:
                    st.write(result['answer'])
                    for index, artifact in enumerate(result['outputs']):
                        if 'fig' in artifact:
                            st.plotly_chart(artifact['fig'],key=f'hv_plot_{index}',width='stretch',theme=None,alt=artifact['title'])
                            saved = artifact['chart_id'] in st.session_state.get('hakunaviz_saved', {})
                            st.button('Saved' if saved else 'Save chart',key=f'hv_save_{index}',disabled=saved,
                                      on_click=save_chart,args=(artifact,))
                        with st.expander(artifact['title']+' · Data and method',expanded='fig' not in artifact):
                            st.write(artifact['method'])
                            st.dataframe(artifact['table'],hide_index=True,width='stretch')
                            st.download_button('Download CSV',artifact['table'].to_csv(index=False),'analysis.csv','text/csv',key=f'hv_csv_{index}')
                elif 'clarification' in result:
                    st.text(result['clarification'])
                else:
                    plan = result['plan']
                    st.subheader(result['title'])
                    road = {'all': 'All road types', 'road': 'Road', 'motorway': 'Motorway'}[plan['network']]
                    dates = 'Latest local snapshot' if plan['kind'] in ('availability', 'department_histogram') else f"{plan['start'] or 'First available month'} → {plan['end'] or 'Last available month'}"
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
