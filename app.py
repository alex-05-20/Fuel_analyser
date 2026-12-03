"""Fuel Analyser navigation and data startup."""
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='Fuel Analyser',page_icon=':material/local_gas_station:',layout='wide')
from src.storage.published import published
if not published(ROOT):
    from src.storage.first_launch import first_launch
    first_launch(ROOT)

def home():
    from src.analytics.home_view import render
    render(ROOT, budget_page=next(item for item in pages if item.url_path == 'budget'))

def analysis():
    from src.analytics.overview import render
    render(ROOT, budget_page=next(item for item in pages if item.url_path == 'budget'))

def prediction():
    from src.analytics.prediction_view import render
    render(ROOT)

def budget():
    from src.analytics.budget_view import render
    render(ROOT)

def hakunaviz():
    from src.analytics.hakunaviz_view import render
    render(ROOT)

def news():
    from src.analytics.news_view import render
    render(ROOT)

def method():
    from src.analytics.method_view import render
    render(ROOT)

def decisions():
    from src.analytics.decision_view import render
    render(ROOT, budget_page=next(item for item in pages if item.url_path == 'budget'))

pages=[
    st.Page(home,title='Dashboard',icon=':material/dashboard:',default=True),
    st.Page(analysis,title='Price analysis',icon=':material/analytics:',url_path='analyse',help='Trends for all six fuels, regional map and year-by-month heatmap.'),
    st.Page(prediction,title='Forecast',icon=':material/query_stats:',url_path='prediction',help='Twelve-month forecasts and model evaluation on historical data.'),
    st.Page(budget,title='Budget',icon=':material/calculate:',url_path='budget',help='Estimate a budget using historical prices, travel and consumption.'),
    st.Page(hakunaviz,title='Hakunaviz',icon=':material/auto_awesome:',url_path='hakunaviz',help='Create charts from your local data using a natural-language request.'),
    st.Page(news,title='News',icon=':material/newspaper:',url_path='news'),
    st.Page(method,title='Data & methodology',icon=':material/database:',url_path='donnees',help='Review sources and quality checks, and update local files.'),
    st.Page(decisions,title='Recommendations',icon=':material/checklist:',url_path='recommendations'),
]
page=st.navigation(pages,position='hidden')
if page.url_path == 'hakunaviz' and st.session_state.get('previous_page_path') != page.url_path:
    from src.analytics.hakunaviz_view import clear_result
    clear_result()
st.session_state['previous_page_path'] = page.url_path
stylesheet = ROOT / 'assets/branding/dashboard.css'
st.html(f'<style>{stylesheet.read_text(encoding="utf-8")}</style>')
with st.sidebar:
    with st.container(key='sidebar_shell',gap='small'):
        st.image(str(ROOT/'assets/branding/efrei-white.png'),width='stretch')
        with st.container(key='sidebar_menu',gap='xxsmall'):
            for item in pages:
                if item.title == page.title:
                    with st.container(key='sidebar_current'):
                        st.page_link(item,width='stretch')
                else:
                    st.page_link(item,width='stretch')
        st.space('stretch')
        with st.container(key='sidebar_identity',gap='xxsmall'):
            st.markdown('**TSAPI KOUDJOU Alex Cabrel**')
            st.caption('Major in Big Data and Machine Learning')
            st.caption('2026–2027')
with st.container(key='app_content', gap='xsmall' if page.title == 'Dashboard' else 'medium'):
    page.run()

