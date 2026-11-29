"""Calculate a fixed-volume fill-up using observed national monthly fuel prices."""
import re
import unicodedata
import uuid

import pandas as pd
import plotly.graph_objects as go

from src.analytics.overview import load_overview
from src.analytics.overview_data import signature
from src.analytics.overview_charts import COLORS, finish


def interpret(prompt, pending=None):
    text = unicodedata.normalize("NFKD", prompt.casefold()).encode("ascii", "ignore").decode()
    new = bool(re.search(r"\bplein\b|\bfill[ -]?up\b|\bfull tank\b", text))
    state = {} if new else dict(pending or {})
    fuels = [f for f in COLORS if re.search(r"\b"+f.lower()+r"\b",text)]
    if re.search(r"\b(?:diesel|gasoil)\b",text) and "Gazole" not in fuels:
        fuels.append("Gazole")
    volume = re.search(r"(?<![\d.,])(-?\d+(?:[.,]\d+)?)\s*(?:litres?|liters?|l)\b",text)
    if not new and not (pending and (volume or fuels)):
        return None
    if new:
        state["fr"] = "plein" in text
        state["question"] = prompt
    if fuels:
        state["fuels"] = fuels
    if volume:
        litres = float(volume[1].replace(",","."))
        state["litres"] = litres if 0 < litres <= 200 else None
    return state


def calculate(root, state):
    french = state["fr"]
    fuels, litres = state.get("fuels"), state.get("litres")
    if not fuels or not litres:
        missing = []
        if not fuels:
            missing.append("le carburant utilisé" if french else "your fuel type")
        if not litres:
            missing.append("le volume du plein en litres" if french else "the fill-up volume in litres")
        ask = ("Précise " + " et ".join(missing) if french else "Please specify " + " and ".join(missing))
        return dict(answer=ask + (". Exemple de réponse : « SP95, 45 L ». Le calcul utilisera les prix mensuels moyens en France." if french else ". For example: SP95, 45 L. The calculation uses monthly average prices in France."), outputs=[])
    files = sorted((root/"data/cleaned/historical").glob("[0-9][0-9][0-9][0-9].parquet"))
    monthly,_ = load_overview(root,tuple(signature(root,p) for p in files))
    frame = monthly.loc[monthly.fuel.isin(fuels),["month","fuel","price","days","partial"]].sort_values("month").copy()
    if frame.price.dropna().empty:
        raise ValueError("Aucun prix disponible." if french else "No prices available.")
    frame["litres"] = litres
    frame["cost_eur"] = frame.price * litres
    fig = go.Figure()
    for fuel,data in frame.groupby("fuel"):
        trace = data.set_index("month").reindex(pd.date_range(data.month.min(),data.month.max(),freq="MS"))
        fig.add_scatter(x=trace.index,y=trace.cost_eur,name=fuel,mode="lines",connectgaps=False,line_color=COLORS[fuel])
    title = (f"Coût d’un plein de {litres:g} L en France" if french else f"Cost of a {litres:g} L fill-up in France")
    finish(fig)
    fig.update_layout(title=title,yaxis_title="€",xaxis_title="Mois" if french else "Month")
    method = ("Prix national moyen du mois (€/L) × volume indiqué (L). Les mois partiels sont signalés dans le tableau." if french else "National monthly average price (€/L) × stated volume (L). Partial months are flagged in the table.")
    last = frame.dropna(subset=["price"]).groupby("fuel").tail(1)
    summary = " · ".join(f"{row.fuel} ({row.month:%m/%Y}) : {row.cost_eur:.2f} €" for row in last.itertuples())
    return dict(answer=title+" — "+summary,outputs=[dict(title=title,fig=fig,method=method,table=frame,chart_id=uuid.uuid4().hex)])

