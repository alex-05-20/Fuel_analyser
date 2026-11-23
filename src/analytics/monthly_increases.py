"""Rank consecutive complete calendar months without bridging missing prices."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from src.analytics.overview_charts import COLORS, MONTHS, finish


def top_increases(monthly, fuel=None, limit=10, year=None):
    if fuel is None:
        parts = [top_increases(monthly, name, limit=limit, year=year) for name in sorted(monthly.fuel.dropna().unique())]
        parts = [part for part in parts if not part.empty]
        if not parts:
            return pd.DataFrame()
        return pd.concat(parts, ignore_index=True).sort_values('increase_pct', ascending=False, kind='stable').head(limit)

    frame = monthly.loc[monthly.fuel.eq(fuel)].copy()
    if frame.empty:
        return pd.DataFrame()
    frame = frame.sort_values('month').set_index('month').asfreq('MS')
    for column in ['price', 'days', 'stations']:
        frame['previous_' + column] = frame[column].shift(1)
    complete = frame['partial'].eq(False) & frame['partial'].shift(1).eq(False)
    usable = complete & frame.price.gt(0) & frame.previous_price.gt(0)
    frame['increase_pct'] = 100 * (frame.price / frame.previous_price - 1)
    frame['increase_cents'] = 100 * (frame.price - frame.previous_price)
    usable &= np.isfinite(frame.increase_pct) & frame.increase_pct.gt(0)
    if year is not None:
        usable &= frame.index.year == int(year)
    return frame.loc[usable].sort_values('increase_pct', ascending=False, kind='stable').head(limit).reset_index()


def increase_chart(ranking, fuel=None):
    labels = [f'{row.fuel} — {MONTHS[row.month.month-1]} {row.month.year}' for row in ranking.itertuples()]
    custom = ranking[['previous_price', 'price', 'increase_cents', 'previous_days', 'days', 'previous_stations', 'stations']].to_numpy()
    fig = go.Figure(go.Bar(x=ranking.increase_pct, y=labels, orientation='h',
        marker_color=[COLORS[name] for name in ranking.fuel], text=[f'+{v:.2f} %' for v in ranking.increase_pct],
        textposition='outside', cliponaxis=False, customdata=custom,
        hovertemplate='%{y}<br>Increase: +%{x:.2f} %<br>Previous month : %{customdata[0]:.3f} €/L<br>This month : %{customdata[1]:.3f} €/L<br>Difference: +%{customdata[2]:.2f} c€/L<br>Reported days : %{customdata[3]:.0f} → %{customdata[4]:.0f}<br>Stations/day : %{customdata[5]:.0f} → %{customdata[6]:.0f}<extra>'+(fuel or 'All fuels')+'</extra>'))
    fig.update_layout(xaxis=dict(title='Increase from the previous month (%)', rangemode='tozero', range=[0,ranking.increase_pct.max()*1.2]),
                      yaxis=dict(autorange='reversed', type='category', categoryorder='array', categoryarray=labels), showlegend=False)
    return finish(fig, max(330, len(ranking)*36+100))
