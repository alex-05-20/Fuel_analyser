"""Expose the Prediction page's national estimates to Hakunaviz."""
from src.storage.published import history_files
from src.analytics.hakunaviz_query import QueryResult
from src.analytics.overview import load_overview
from src.analytics.overview_data import FUELS_ORDER
from src.analytics.release import signature
from src.analytics.prediction_view import train_all


def forecast_fuels(root, fuels):
    if not fuels or set(fuels).difference(FUELS_ORDER):
        raise ValueError("Choose one or more supported fuels.")
    files = history_files(root)
    if not files:
        raise ValueError("Local historical archives unavailable for forecasting.")
    monthly, _ = load_overview(root, tuple(signature(root, p) for p in files))
    future, _, scores, errors = train_all(monthly)
    rows = future.loc[future.fuel.isin(fuels)].copy() if not future.empty else future.copy()
    available = set(rows.fuel) if not rows.empty else set()
    unavailable = {f: next((e for e in errors if e.startswith(f+' :')), 'Forecast unavailable.')
                   for f in fuels if f not in available}
    rows['series'] = 'model estimate'
    return QueryResult(rows, dict(source='Prediction',unit='€/L',geography='France',
        period=[] if rows.empty else [str(rows.month.min().date()),str(rows.month.max().date())],
        unavailable=unavailable, scores=scores.loc[scores.fuel.isin(fuels)].to_dict('records') if not scores.empty else [],
        method='National 12-month model estimates based on past prices; bands reflect historical errors.'))

