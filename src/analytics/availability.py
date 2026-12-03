"""Availability declared in the current snapshot, not inferred from prices."""
from src.storage.published import data_dir
import re
import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src.analytics.overview_charts import COLORS, finish


def summarize_availability(frame):
    data=frame[['id','Carburants disponibles']].copy()
    data['id']=data['id'].astype('string').str.strip()
    valid=data['id'].str.fullmatch(r'[0-9]+',na=False)
    invalid_rows=int((~valid).sum())
    data=data.loc[valid]
    names={name.casefold():name for name in COLORS}
    def parse(value):
        if pd.isna(value) or not str(value).strip():return None
        tokens={p.strip().casefold() for p in re.split('[,;]',str(value)) if p.strip()}
        if not tokens or not tokens.issubset(names):return None
        return tuple(sorted(names[t] for t in tokens))
    data['available']=data['Carburants disponibles'].map(parse)
    pairs=[];missing=0;conflicts=0
    for station,group in data.groupby('id'):
        declarations=set(group.available)
        if len(declarations)>1:
            conflicts+=1;continue
        fuels=next(iter(declarations))
        if fuels is None:missing+=1;continue
        pairs.extend((station,fuel) for fuel in fuels)
    total=int(data.id.nunique())
    counts=pd.DataFrame(pairs,columns=['station','fuel']).groupby('fuel').station.nunique().reindex(list(COLORS),fill_value=0)
    result=counts.rename('stations').rename_axis('fuel').reset_index()
    result['station_percent']=result.stations/total*100 if total else 0.
    return result,{'total':total,'missing':missing,'conflicts':conflicts,'invalid_rows':invalid_rows}


@st.cache_data(max_entries=2,show_spinner=False)
def load_snapshot(path,stamp,field='Carburants disponibles'):
    frame=pd.read_parquet(path,columns=['id',field]).rename(columns={field:'Carburants disponibles'})
    return summarize_availability(frame)


def render_available(root):
    with st.container(border=True):
        st.subheader('Available fuels')
        st.caption('France · Latest local snapshot · All fuels, independent of the map selector')
        path=data_dir(root) / 'cleaned/current.parquet'
        if not path.exists():
            st.info('The local snapshot file is missing.');return
        try:
            counts,quality=load_snapshot(str(path),(path.stat().st_mtime_ns,path.stat().st_size))
        except (OSError,ValueError,ImportError,KeyError) as exc:
            st.error(f'Availability cannot be loaded : {exc}');return
        usable=counts.loc[counts.stations.gt(0)].sort_values('stations',ascending=False)
        if usable.empty:
            st.info('No usable availability reports in this snapshot.')
        else:
            fig=go.Figure(go.Pie(labels=usable.fuel,values=usable.stations,sort=False,
                marker=dict(colors=[COLORS[f] for f in usable.fuel]),
                textinfo='label+percent',customdata=usable[['station_percent']].to_numpy(),
                hovertemplate='<b>%{label}</b><br>%{value:,.0f} stations<br>%{customdata[0]:.1f} % of covered stations<br>%{percent} of reported availability<extra></extra>'))
            fig.update_layout(legend=dict(orientation='h'))
            st.plotly_chart(finish(fig,420),key='availability_pie',theme=None,width='stretch',alt='Distribution of station–fuel pairs reported available in the latest local snapshot')
        with st.expander('Interpreting availability and data quality'):
            st.caption('Each station–fuel pair counts once. A station offering four fuels contributes to four categories. Shares total 100% of reported availability, not 100% of stations.')
            st.caption(f"{quality['total']:,} stations covered · {quality['missing']:,} with missing or unparseable information · {quality['conflicts']:,} with conflicting reports · {int(counts.stations.sum()):,} pairs counted.")
            if quality['invalid_rows']:st.caption(f"{quality['invalid_rows']} rows without a usable identifier excluded.")
            st.caption('Missing information does not mean a shortage. Hover percentages use all stations with a valid identifier in the snapshot, including stations without availability information.')
            report=data_dir(root) / 'quality/current.json'
            if report.exists():
                try:
                    metadata=json.loads(report.read_text(encoding='utf-8'))
                    date=pd.to_datetime(metadata.get('cleaned_at_utc'),utc=True)
                    if pd.notna(date):st.caption(f'Local snapshot prepared on {date:%d/%m/%Y at %H:%M} UTC ; reported availability, not verified in real time.')
                except (ValueError,OSError):pass


def render_unavailable(root):
    with st.container(border=True):
        st.subheader('Unavailable fuels')
        st.caption('France · Same local snapshot · Ranked by station count')
        path=data_dir(root) / 'cleaned/current.parquet'
        if not path.exists():
            st.info('The local snapshot file is missing.');return
        try:
            counts,quality=load_snapshot(str(path),(path.stat().st_mtime_ns,path.stat().st_size),'Carburants indisponibles')
        except (OSError,ValueError,ImportError,KeyError) as exc:
            st.error(f'Unavailability cannot be loaded : {exc}');return
        ordered=counts.sort_values('stations',ascending=True)
        if not ordered.stations.sum():
            st.info('No usable unavailability reports in this snapshot.')
        else:
            fig=go.Figure(go.Bar(y=ordered.fuel,x=ordered.stations,orientation='h',
                marker_color=[COLORS[f] for f in ordered.fuel],
                text=ordered.stations,textposition='outside',cliponaxis=False,
                customdata=ordered[['station_percent']].to_numpy(),
                hovertemplate='<b>%{y}</b><br>%{x:,.0f} stations<br>%{customdata[0]:.1f} % of covered stations<extra></extra>'))
            fig.update_layout(xaxis_title='Number of stations',yaxis_title=None,
                              xaxis=dict(range=[0,max(ordered.stations)*1.18]))
            st.plotly_chart(finish(fig,420),key='unavailability_bar',theme=None,width='stretch',alt='Fuels reported unavailable ranked by station count in the latest local snapshot')
        with st.expander('Interpreting unavailability and data quality'):
            st.caption('Each station counts once per fuel reported unavailable. A station may appear in several bars.')
            st.caption(f"{quality['total']:,} stations covered · {quality['missing']:,} with missing or unparseable information · {quality['conflicts']:,} with conflicting reports.")
            st.caption('Source: the “Carburants indisponibles” field. This ranking is not limited to temporary shortages. A missing list means neither available nor unavailable; it is counted separately.')


def render(root):
    left,right=st.columns(2)
    with left:render_available(root)
    with right:render_unavailable(root)
