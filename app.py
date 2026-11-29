"""Application shell: five pages, with independent page-specific controls."""
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='Fuel Analyser',page_icon=':material/local_gas_station:',layout='wide')
# Presentation only: CSS is scoped to our own container keys.
st.html("""<style>
.st-key-sidebar_shell { min-height: calc(100dvh - 100px); }
.st-key-sidebar_menu a { padding: 12px 10px; border-radius: 12px; }
.st-key-sidebar_menu a p { font-size: 26px; line-height: 1.25; font-weight: 500; }
.st-key-sidebar_menu a[href$="/donnees"] p { font-size: 22px; }
.st-key-sidebar_shell > div:has(> .st-key-sidebar_identity) { margin-top: auto; }
.st-key-sidebar_identity { padding-top: 32px; padding-bottom: 12px; }
.st-key-sidebar_identity p { font-size: 16px; line-height: 1.45; }
@media (max-height: 720px) {
  .st-key-sidebar_menu a { padding: 8px 10px; }
  .st-key-sidebar_menu a p { font-size: 23px; }
}
.st-key-app_content h1 { letter-spacing: -1.2px; line-height: 1.15; padding-bottom: 18px; }
.st-key-app_content h2, .st-key-app_content h3 { letter-spacing: -0.35px; line-height: 1.3; }
.st-key-app_content button { min-height: 42px; transition: border-color 150ms ease, background-color 150ms ease; }
.st-key-app_content button:focus-visible, .st-key-sidebar_menu a:focus-visible {
  outline: 2px solid #43CDE6; outline-offset: 3px;
}
.st-key-app_content [role="tab"] { padding: 12px 20px; font-weight: 600; }
.st-key-app_content [class*="st-key-panel_"] { background: #242629; border-radius: 12px; padding: 8px; }
.st-key-sidebar_menu a[aria-current="page"] { background: #20434B; box-shadow: inset 3px 0 #43CDE6; }
.st-key-sidebar_menu a:hover { background: #292F33; }
.st-key-home_header h1 { font-size: clamp(34px, 3.5vw, 46px); font-weight: 750; }
.st-key-home_filters { padding: 4px; }
.st-key-app_content [class*="st-key-price_"] { min-height: 116px; padding: 8px; border-top: 3px solid var(--fuel-color); }
.st-key-price_Gazole { --fuel-color: #43CDE6; }
.st-key-price_SP95 { --fuel-color: #F4C95D; }
.st-key-price_SP98 { --fuel-color: #FF816C; }
.st-key-price_E10 { --fuel-color: #65D6A4; }
.st-key-price_E85 { --fuel-color: #B89AFF; }
.st-key-price_GPLc { --fuel-color: #EBA5C9; }
@media (max-width: 700px) {
  .st-key-app_content h1 { font-size: 32px; }
  .st-key-app_content h3 { font-size: 21px; }
  .st-key-app_content [role="tab"] { padding: 10px; }
}
@media (prefers-reduced-motion: reduce) {
  .st-key-app_content button { transition: none; }
}
</style>""")

def home():
    from src.analytics.home_view import render
    render(ROOT)

def analysis():
    from src.analytics.overview import render
    render(ROOT)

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

pages=[
    st.Page(home,title='Dashboard',icon=':material/dashboard:',default=True),
    st.Page(analysis,title='Price analysis',icon=':material/analytics:',url_path='analyse',help='Trends for all six fuels, regional map and year-by-month heatmap.'),
    st.Page(prediction,title='Forecast',icon=':material/query_stats:',url_path='prediction',help='Twelve-month forecasts and model evaluation on historical data.'),
    st.Page(budget,title='Budget',icon=':material/calculate:',url_path='budget',help='Estimate a budget using historical prices, travel and consumption.'),
    st.Page(hakunaviz,title='Hakunaviz',icon=':material/auto_awesome:',url_path='hakunaviz',help='Create charts from your local data using a natural-language request.'),
    st.Page(news,title='News',icon=':material/newspaper:',url_path='news'),
    st.Page(method,title='Data & methodology',icon=':material/database:',url_path='donnees',help='Review sources and quality checks, and update local files.'),
]
page=st.navigation(pages,position='hidden')
if page.title == 'Dashboard':
    dashboard_css = (ROOT / 'assets/branding/dashboard.css').read_text(encoding='utf-8')
    st.html(f'<style>{dashboard_css}</style>')
with st.sidebar:
    with st.container(key='sidebar_shell',gap='small'):
        st.image(str(ROOT/'assets/branding/efrei-white.png'),width='stretch')
        with st.container(key='sidebar_menu',gap='xxsmall'):
            for item in pages:
                st.page_link(item,width='stretch')
        st.space('stretch')
        with st.container(key='sidebar_identity',gap='xxsmall'):
            st.markdown('**TSAPI KOUDJOU Alex Cabrel**')
            st.caption('Major in Big Data and Machine Learning')
            st.caption('2026–2027')
with st.container(key='app_content',gap='medium'):
    page.run()

