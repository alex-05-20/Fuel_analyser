"""Deterministic local computations for the Hakunaviz chart language."""
from src.storage.published import data_dir, history_files
import json
import pandas as pd
import plotly.graph_objects as go
from src.analytics.hakunaviz_agent import NETWORKS
from src.analytics.home_data import mean_prices, regional_totals, snapshot, filter_snapshot
from src.analytics.release import signature, year_data
from src.analytics.overview_charts import COLORS, finish, evolution_chart, grid_chart, regional_chart, regional_comparison
from src.analytics.availability import summarize_availability
from src.analytics.monthly_increases import top_increases, increase_chart

METHOD = ('Last declaration per station, fuel and day, retained only if eligible; no fallback to an earlier price and no forward fill. Monthly prices are means of daily averages. '
          'Period means weight months by days with prices, not sales volumes. Coverage can change over time; partial months are marked in the table.')


def catalog(root):
    years = sorted(int(p.stem) for p in history_files(root))
    geometry = json.loads((root / 'assets/maps/regions_france.geojson').read_text(encoding='utf-8'))
    mainland = {'11', '24', '27', '28', '32', '44', '52', '53', '75', '76', '84', '93', '94'}
    regions = {'France': 'France'} | {f['properties']['code']: f['properties']['nom'] for f in geometry['features'] if f['properties']['code'] in mainland}
    return years, regions, geometry


def period(frame, plan):
    result = frame
    if plan['start']:
        result = result.loc[result.month.ge(pd.Timestamp(plan['start'] + '-01'))]
    if plan['end']:
        result = result.loc[result.month.le(pd.Timestamp(plan['end'] + '-01'))]
    return result.copy()


def build(root, plan):
    years, regions, geometry = catalog(root)
    from src.analytics.hakunaviz_agent import validate
    plan = validate(plan, years, regions)
    network = NETWORKS[plan['network']]
    if plan['kind'] == 'department_histogram':
        from src.analytics.hakunaviz_histogram import department_histogram
        return department_histogram(root, plan)
    if plan['kind'] == 'availability':
        path = data_dir(root) / 'cleaned/current.parquet'
        frame = snapshot(str(path), (path.stat().st_mtime_ns, path.stat().st_size))
        counts, quality = summarize_availability(filter_snapshot(frame, network, plan['region']))
        table = counts.loc[counts.fuel.isin(plan['fuels'])].sort_values('stations', ascending=False)
        fig = finish(go.Figure(go.Bar(x=table.fuel, y=table.stations, marker_color=[COLORS[f] for f in table.fuel])))
        fig.update_layout(yaxis_title='Stations reporting availability', xaxis_title='Fuel')
        report = json.loads((data_dir(root) / 'quality/current.json').read_text(encoding='utf-8'))
        method = (f"Latest snapshot prepared: {report.get('cleaned_at_utc', 'unknown')}. {quality['total']:,} stations covered; "
                  f"{quality['missing']:,} missing/unparseable and {quality['conflicts']:,} conflicting availability reports. "
                  'Each station can offer several fuels. Missing information does not mean unavailable. Percentages use all covered stations.')
        return fig, table, method, 'Fuel availability'
    selected_years = [y for y in years if (not plan['start'] or y >= int(plan['start'][:4]) - (plan['kind'] == 'increases')) and (not plan['end'] or y <= int(plan['end'][:4]))]
    parts = []
    for year in selected_years:
        path = root / 'data/cleaned/historical' / f'{year}.parquet'
        parts.append(year_data(root, str(year), signature(root, path)))
    if not parts:
        raise ValueError('No local data match this period.')
    scoped = pd.concat(parts, ignore_index=True)
    scoped = scoped.loc[scoped.network.eq(network) & scoped.fuel.isin(plan['fuels'])]
    monthly = scoped.loc[scoped.region.eq(plan['region'])].copy()
    table = period(monthly, plan)
    if table.empty or not table.price.notna().any():
        raise ValueError('No usable prices match these filters. Choose another period, fuel or area.')
    kind = plan['kind']
    method = METHOD
    if kind == 'increases':
        # Rank only after filtering dates so early periods cannot hide later increases.
        ranking = top_increases(monthly, limit=len(monthly))
        table = period(ranking, plan).head(10) if not ranking.empty else ranking
        if table.empty:
            raise ValueError('No positive increases between complete consecutive months for these filters.')
        fig = increase_chart(table)
        title = 'Largest monthly price increases'
        method += ' Increases compare complete consecutive calendar months, including the preceding month outside the selected period.'
    elif kind == 'map':
        regional = regional_totals(period(scoped, plan))
        national = period(scoped.loc[scoped.region.eq('France')], plan)
        table = regional_comparison(national, regional)
        table = table.loc[table.region.isin(set(regions) - {'France'})].copy()
        table['region_name'] = table.region.map(regions)
        if table.empty:
            raise ValueError('No regional comparisons are available for these filters.')
        fig = regional_chart(regional, geometry, 'All fuels', national)
        title = 'Regional price gap to the national average'
        method += ' Map colours: percentage gap to each fuel national mean, averaged equally across selected fuels. Mainland and Corsica only; national reference uses covered French stations. Nonlinear colour contrast; hover shows actual gaps.'
    else:
        factor = 50 if plan['metric'] == 'tank50' else 1
        unit = 'Cost of 50 L (EUR)' if factor == 50 else 'Average price (EUR/L)'
        if kind == 'bar':
            table = mean_prices(table).rename('value').reset_index()
            table['value'] *= factor
            fig = finish(go.Figure(go.Bar(x=table.fuel, y=table.value, marker_color=[COLORS[f] for f in table.fuel])))
            fig.update_layout(yaxis_title=unit, xaxis_title='Fuel')
            title = 'Fuel comparison over the selected period'
        else:
            # Shared chart hover templates show EUR/L, so convert labels together with data.
            if kind == 'line':
                fig = evolution_chart(table)
                fig.data = tuple(trace for trace in fig.data if trace.name in plan['fuels'])
                title = 'Monthly fuel price evolution'
            elif kind == 'heatmap':
                fig = grid_chart(table, plan['fuels'][0])
                title = 'Prices by year and month'
            else:
                raise ValueError('Please clarify your chart request.')
            if factor == 50:
                for trace in fig.data:
                    if kind == 'line': trace.y = [float(v) * 50 for v in trace.y]
                    else:
                        trace.z = trace.z * 50
                        trace.colorbar.title.text = 'EUR / 50 L'
                    trace.hovertemplate = trace.hovertemplate.replace('€/L', 'EUR / 50 L')
                if kind == 'line': fig.update_yaxes(title_text=unit)
                table = table.copy()
                table['cost_50_l_eur'] = table.price * 50
                title = 'Cost of a 50 L fill-up'
                method += ' Fixed volume of 50 litres, not a comparison at equal driving distance.'
    return fig, table, method, title
