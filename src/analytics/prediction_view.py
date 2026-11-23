"""Prediction page, local training only and explicit historical error reporting."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src.analytics.overview import load_overview
from src.analytics.overview_data import signature,FUELS_ORDER
from src.analytics.overview_charts import COLORS,finish
from src.analytics.forecasting import analyse_fuel,CUTOFF

@st.cache_data(max_entries=2,show_spinner=False)
def train_all(monthly):
    futures,tests,scores,errors=[],[],[],[]
    for fuel in FUELS_ORDER:
        try:
            future,test,score=analyse_fuel(monthly,fuel)
            futures.append(future);tests.append(test);scores.append(score)
        except ValueError as exc: errors.append(str(exc))
    return (pd.concat(futures,ignore_index=True) if futures else pd.DataFrame(),
            pd.concat(tests,ignore_index=True) if tests else pd.DataFrame(),pd.DataFrame(scores),errors)


def render(root):
    st.title('Fuel price forecast')
    st.caption('12 months · November 2026 to October 2027 · National average prices in €/L')
    st.info('Estimates based only on past prices. The model cannot anticipate future crises, taxes or policy decisions.')
    files=sorted((root/'data/cleaned/historical').glob('[0-9][0-9][0-9][0-9].parquet'))
    if not files:
        st.warning('No local archives available.');return
    try:
        with st.spinner('Time-based validation and training of all six models…'):
            monthly,_=load_overview(root,tuple(signature(root,p) for p in files))
            future,test,scores,errors=train_all(monthly)
    except (OSError,ImportError,RuntimeError,ValueError) as exc:
        st.error(f'Forecasts unavailable : {exc}');return
    for error in errors:st.warning(error)
    if future.empty:return
    with st.container(border=True,key='panel_prediction_view_1'):
        st.caption(':material/tune: Forecast display')
        mode=st.segmented_control('Display',['All fuels','One fuel'],default='All fuels',required=True,key='prediction_display')
        available=[f for f in FUELS_ORDER if f in set(future.fuel)]
        if mode=='One fuel':chosen=[st.selectbox('Fuel',available,key='prediction_fuel')]
        else:chosen=available
        band=st.checkbox('Show historical error bands',value=(mode=='One fuel'),key='prediction_bands')
    with st.container(border=True,key='panel_prediction_view_2'):
        st.subheader('Historical prices and 12-month forecast')
        fig=go.Figure()
        for fuel in chosen:
            color=COLORS[fuel]
            past=monthly.loc[monthly.fuel.eq(fuel)&monthly.month.between(CUTOFF-pd.DateOffset(months=35),CUTOFF)&~monthly['partial']].sort_values('month')
            f=future.loc[future.fuel.eq(fuel)]
            fig.add_trace(go.Scatter(x=past.month,y=past.price,name=fuel+' · observed',line=dict(color=color),connectgaps=False,hovertemplate='%{x|%m/%Y}<br>%{y:.3f} €/L<extra>%{fullData.name}</extra>'))
            if band:
                fig.add_trace(go.Scatter(x=f.month,y=f.upper,mode='lines',line=dict(width=0),showlegend=False,hoverinfo='skip'))
                fig.add_trace(go.Scatter(x=f.month,y=f.lower,mode='lines',line=dict(width=0),fill='tonexty',fillcolor='rgba('+','.join(str(int(color[i:i+2],16)) for i in (1,3,5))+',0.13)',showlegend=False,hoverinfo='skip'))
            fig.add_trace(go.Scatter(x=f.month,y=f.prediction,name=fuel+' · ML',line=dict(color=color,dash='dash'),hovertemplate='%{x|%m/%Y}<br>%{y:.3f} €/L<extra>%{fullData.name}</extra>'))
            if len(chosen)==1:
                fig.add_trace(go.Scatter(x=f.month,y=f.reference,name='Seasonal baseline',line=dict(color='#AAAAAA',dash='dot')))
        fig.add_vline(x='2026-10-16',line_dash='dot',line_color='#999999')
        fig.update_layout(yaxis_title='Average nominal price (€/L)',xaxis_title='Month',legend=dict(orientation='h'),hovermode='x unified')
        st.plotly_chart(finish(fig,580),width='stretch',theme=None,key='prediction_chart',alt='Observed prices and twelve-month forecasts for the selected fuels')
        st.caption('Solid lines: observed prices; dashed lines: gradient boosting. Training ends in October 2026; partial November is excluded. The chart shows the last 36 observed months, but the model uses all usable consecutive historical months.')
        if band:st.caption('Indicative band: ± the 90th percentile of absolute errors over the 24 validation months. This is not a guaranteed 90% confidence interval; it may underestimate a future crisis and does not vary with the forecast horizon.')
    st.subheader('Does the model beat a simple baseline?')
    visible=scores.loc[scores.fuel.isin(chosen)].copy()
    weak=visible.loc[visible.test_coverage < .9]
    if not weak.empty:
        st.warning('Historical error bands have insufficient coverage on the final test: '+', '.join(f"{row.fuel} {row.test_coverage:.0%}" for row in weak.itertuples())+'. They do not provide a reliable range for future prices.')
    names={'fuel':'Fuel','validation_ml':'Validation · MAE ML (€/L)','validation_reference':'Validation · baseline MAE (€/L)','test_ml':'Test · MAE ML (€/L)','test_reference':'Test · baseline MAE (€/L)'}
    st.dataframe(visible[list(names)].rename(columns=names).round(3),hide_index=True,alt='Error comparison between gradient boosting and the seasonal baseline')
    worse=visible.loc[visible.test_ml>=visible.test_reference,'fuel'].tolist()
    if worse:st.warning('On the final test, the ML model does not outperform the baseline for: '+', '.join(worse)+'. Its forecasts should not be considered better than the baseline.')
    st.caption('MAE: mean absolute error; lower is better. Baseline: repeat the price from the same month in the previous year. Validation: November 2023–October 2025, two 12-month windows. Final test: November 2025–October 2026, kept separate from validation.')
    with st.expander('Detailed results and methodology'):
        st.write('One gradient boosting model per fuel, with no tuning on validation or test periods. Features: prices lagged by 1, 2, 3, 6 and 12 months, past averages and seasonal calendar. Models learn log prices; recursive forecasts do not use future observations.')
        st.write('After evaluation, each model is retrained on complete months available through October 2026. Missing prices are not invented: a gap restricts training to the latest consecutive monthly series. Prices are nominal and station coverage may change.')
        st.dataframe(visible[['fuel','training_start','months','band_width','test_coverage']].rename(columns={'fuel':'Fuel','training_start':'Training start','months':'Months used','band_width':'Band half-width (€/L)','test_coverage':'Observed test coverage'}),hide_index=True,alt='Training history and actual error-band coverage on the final test')
        st.dataframe(test.loc[test.fuel.isin(chosen)],hide_index=True,alt='Historical twelve-month forecasts compared with observed prices')
    export=future.loc[future.fuel.isin(chosen)]
    st.download_button('Download forecasts',export.to_csv(index=False).encode('utf-8-sig'),'previsions_nov2026_oct2027.csv','text/csv',key='download_predictions')
