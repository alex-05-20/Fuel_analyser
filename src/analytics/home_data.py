"""Daily-weighted dashboard aggregates by road network and region."""
import json
import os
import uuid
from pathlib import Path
import pandas as pd
import streamlit as st
from src.analytics.data import read_prices, read_stations
from src.analytics.overview_data import FUELS_ORDER, attach_regions, signature


def aggregate_events(events, mapping, dates, fuel):
    data=events.copy()
    data['day']=data.price_reported_at.dt.normalize()
    data=data.sort_values('price_reported_at').drop_duplicates(['station_id','day'],keep='last')
    data=data.loc[data.analysis_eligible & data.day.isin(dates)]
    data=data.merge(mapping,on='station_id',how='left',validate='many_to_one')
    parts=[]
    for network in ['Tous les types','Route','Autoroute']:
        chosen=data if network=='Tous les types' else data.loc[data.road_type.eq('R' if network=='Route' else 'A')]
        national=chosen.groupby('day').agg(price=('price_eur_l','mean'),stations=('station_id','nunique')).reset_index()
        national['region']='France'
        located=chosen.dropna(subset=['region']).groupby(['region','day']).agg(price=('price_eur_l','mean'),stations=('station_id','nunique')).reset_index()
        daily=pd.concat([national,located],ignore_index=True)
        for region,group in daily.groupby('region'):
            observed=group.set_index('day').reindex(dates)
            observed['stations']=observed.stations.fillna(0)
            monthly=observed.resample('MS').agg(price=('price','mean'),days=('price','count'),stations=('stations','mean'))
            monthly['station_days']=observed.stations.resample('MS').sum()
            monthly['partial']=observed.resample('MS').size()<monthly.index.days_in_month
            monthly['fuel']=fuel;monthly['region']=region;monthly['network']=network
            parts.append(monthly.rename_axis('month').reset_index())
    return pd.concat(parts,ignore_index=True) if parts else pd.DataFrame()


@st.cache_data(max_entries=24,show_spinner=False)
def year_data(root,year,stamp):
    path=root/'data/cleaned/historical'/f'{year}.parquet'
    fingerprint=signature(root,path)+str(Path(__file__).stat().st_mtime_ns)
    cache=root/'data/analytics/dashboard'/f'{year}.json'
    if cache.exists():
        payload=json.loads(cache.read_text(encoding='utf-8'))
        if payload['signature']==fingerprint:
            frame=pd.DataFrame(payload['rows']);frame['month']=pd.to_datetime(frame.month);return frame
    stations=read_stations(path)
    geometry=json.loads((root/'assets/maps/regions_france.geojson').read_text(encoding='utf-8'))
    mapping=attach_regions(stations,geometry['features']).merge(stations[['station_id','road_type']],on='station_id',validate='one_to_one')
    report=json.loads((root/'data/quality'/f'{year}.json').read_text(encoding='utf-8'))
    cutoff=min(pd.Timestamp(report['last_price_date']).normalize(),pd.Timestamp(f'{year}-12-31'))
    dates=pd.date_range(f'{year}-01-01',cutoff)
    parts=[aggregate_events(read_prices(path,fuel),mapping,dates,fuel) for fuel in FUELS_ORDER]
    frame=pd.concat(parts,ignore_index=True)
    if signature(root,path)+str(Path(__file__).stat().st_mtime_ns)!=fingerprint:
        raise RuntimeError('Sources modifiées pendant le calcul. Relancer après la mise à jour.')
    cache.parent.mkdir(parents=True,exist_ok=True)
    temp=cache.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    try:
        temp.write_text(json.dumps({'signature':fingerprint,'rows':json.loads(frame.to_json(orient='records',date_format='iso'))},allow_nan=False),encoding='utf-8')
        os.replace(temp,cache)
    finally:temp.unlink(missing_ok=True)
    return frame


def regional_totals(frame):
    frame=frame.loc[frame.region.ne('France') & frame.price.notna() & frame.days.gt(0)].copy()
    frame['total']=frame.price*frame.days
    grouped=frame.groupby(['region','fuel']).agg(total=('total','sum'),days=('days','sum'),station_days=('station_days','sum')).reset_index()
    grouped['price']=grouped.total/grouped.days
    # Station counts are contextual, not weights for the price.
    grouped['stations']=grouped.station_days/grouped.days
    return grouped


def mean_prices(monthly):
    valid=monthly.loc[monthly.price.notna() & monthly.days.gt(0)].copy()
    valid['total']=valid.price*valid.days
    grouped=valid.groupby('fuel').agg(total=('total','sum'),days=('days','sum'))
    return grouped.total/grouped.days


@st.cache_data(max_entries=2,show_spinner=False)
def snapshot(path,stamp):
    return pd.read_parquet(path,columns=['id','pop','code_region','Carburants disponibles'])


def filter_snapshot(frame,network,region):
    frame=frame.copy()
    if network!='Tous les types':frame=frame.loc[frame['pop'].astype('string').str.strip().str.upper().eq('R' if network=='Route' else 'A')]
    if region!='France':frame=frame.loc[frame.code_region.astype('string').str.replace(r'\.0$','',regex=True).str.zfill(2).eq(region)]
    return frame
