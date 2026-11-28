"""Read-only analytical queries over the project's cleaned Parquet files."""
from dataclasses import dataclass
import json
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from src.analytics.dashboard import department
from src.analytics.hakunaviz_catalog import FieldCatalog, decode_nested
from src.analytics.overview_data import attach_regions
from src.processing.quality_rules import analytical_events, clean_station_view


@dataclass
class QueryResult:
    rows: pd.DataFrame
    method: dict


def query(root, source, years=None, *, measure='records', fields=(), group_by=(),
          filters=None, start=None, end=None, sort=None, descending=False):
    catalog = FieldCatalog(root)
    filters = filters or {}
    groups = list(group_by)
    requested = set(fields) | set(groups) | set(filters)
    parts = []
    physical = set()
    if measure not in {'records','mean_price','station_count','count'}:
        raise ValueError('Unsupported measure')
    if source == 'current' and (start or end or years or measure == 'mean_price'):
        raise ValueError('Current snapshot supports record or count queries without historical dates.')
    for year in ([None] if source == 'current' else sorted(set(years or []))):
        schema = catalog.fields(source, year)
        station = 'id' if source == 'current' else 'station_id'
        columns = requested | {station}
        derived = set()
        if source == 'historical':
            derived = {'month','day','year','department','region'}
            columns = (columns - derived) | {'price_reported_at'}
            if 'department' in requested:
                columns.add('postal_code')
            if 'region' in requested:
                columns.update(['latitude','longitude'])
            if measure == 'mean_price':
                columns.update(['fuel','price_eur_l','archive_year','fuel_code'])
        if measure == 'records' and not fields:
            raise ValueError('Select result fields.')
        catalog.require(source, year, columns)
        physical.update(columns)
        data = pq.ParquetFile(catalog.path(source,year)).read(columns=sorted(columns)).to_pandas()
        if source == 'historical':
            if measure == 'mean_price':
                data = analytical_events(data)
            data['day'] = data.price_reported_at.dt.normalize()
            if start:
                data = data.loc[data.day.ge(pd.Timestamp(start))]
            if end:
                data = data.loc[data.day.le(pd.Timestamp(end))]
            if measure == 'mean_price':
                data = data.sort_values('price_reported_at').drop_duplicates(['station_id','fuel','day'],keep='last')
                data = data.loc[data.analysis_eligible].copy()
            if 'region' in requested:
                stations = clean_station_view(data[['station_id','latitude','longitude']].drop_duplicates())
                geometry = json.loads((Path(root)/'assets/maps/regions_france.geojson').read_text(encoding='utf-8'))
                data = data.merge(attach_regions(stations,geometry['features']),on='station_id',validate='many_to_one')
            if 'department' in requested:
                data['department'] = department(data.postal_code)
            if 'month' in requested:
                data['month'] = data.day.dt.strftime('%Y-%m')
            if 'year' in requested:
                data['year'] = data.day.dt.year
        for field, choices in filters.items():
            data = data.loc[data[field].astype('string').str.casefold().isin([str(v).casefold() for v in choices])]
        parts.append(data)
    if not parts:
        raise ValueError('Select at least one available archive year.')
    data = pd.concat(parts, ignore_index=True)
    if data.empty:
        raise ValueError('No matching records.')
    if measure == 'records':
        rows = data.loc[:,list(fields)].copy()
        for field in rows:
            if field.endswith('_json') or field in {'services','horaires','prix','rupture'}:
                rows[field] = rows[field].map(decode_nested)
    elif measure == 'mean_price':
        daily_keys = list(dict.fromkeys([*groups,'day']))
        daily = data.groupby(daily_keys).price_eur_l.mean().rename('value').reset_index()
        rows = daily.groupby(groups).value.mean().reset_index() if groups else pd.DataFrame({'value':[daily.value.mean()]})
    elif groups:
        grouped = data.groupby(groups)
        result = grouped[station].nunique() if measure == 'station_count' else grouped.size()
        rows = result.rename('value').reset_index()
    else:
        rows = pd.DataFrame({'value':[data[station].nunique() if measure == 'station_count' else len(data)]})
    if sort:
        if sort not in rows:
            raise ValueError('Unknown sort field.')
        rows = rows.sort_values(sort,ascending=not descending,kind='stable')
    dates = data['day'].dropna() if source == 'historical' else pd.Series(dtype='datetime64[ns]')
    return QueryResult(rows.reset_index(drop=True), dict(source=source,fields=sorted(physical),
        filters=filters,measure=measure,group_by=groups,days=dates.nunique(),stations=data[station].nunique(),
        period=[str(dates.min().date()),str(dates.max().date())] if len(dates) else [],
        unit='€/L' if measure == 'mean_price' else measure))

