"""Department price distributions from the latest cleaned station snapshot."""
from src.storage.published import data_dir
import json
import re
import unicodedata

import pandas as pd
import plotly.graph_objects as go
import pyarrow.parquet as pq

from src.analytics.overview_charts import COLORS, finish


def local_histogram_plan(prompt):
    """Recognize unqualified bilingual requests. Leave extra constraints to the planner."""
    words = set(re.findall(r"\w+", unicodedata.normalize("NFKD", prompt.casefold()).encode("ascii", "ignore").decode()))
    vocabulary = set("compare comparer comparez show plot draw create display make afficher tracer trace montre montrer les le la un une de des du en par pour chaque tous toutes tout et dans avec prix carburant carburants histogram histogramme histograms histogrammes distribution distributions of the a an all six fuels fuel prices price by per for each every french france department departments departement departements with in on using please me station stations".split())
    if not (words <= vocabulary and words & {"histogram","histogramme","histograms","histogrammes"}
            and words & {"department","departments","departement","departements"}
            and words & {"prix","price","prices"} and words & {"fuel","fuels","carburants","carburant"}):
        return None
    return dict(kind="department_histogram", fuels=list(COLORS), region="France", network="all",
                start=None, end=None, metric="price", clarification="")


def department_histogram(root, plan):
    fuels = plan["fuels"]
    columns = ["id","code_departement","code_region","pop"] + ["Prix " + f for f in fuels]
    path = data_dir(root) / "cleaned/current.parquet"
    frame = pq.ParquetFile(path).read(columns=columns).to_pandas()
    if plan["region"] != "France":
        frame = frame.loc[frame.code_region.eq(plan["region"])]
    if plan["network"] != "all":
        frame = frame.loc[frame["pop"].eq({"road":"R","motorway":"A"}[plan["network"]])]
    records = frame.melt(id_vars=["id","code_departement"],value_vars=columns[4:],
                         var_name="fuel",value_name="price").dropna()
    records["fuel"] = records.fuel.str.removeprefix("Prix ")
    records = records.drop_duplicates()
    records = records.loc[~records.duplicated(["id","fuel"],keep=False) & records.price.between(.2,5)].copy()
    if records.empty:
        raise ValueError("No usable station prices for these filters in the latest local snapshot.")
    # Bins are left-closed. Convert to integer thousandths before binning.
    records["bin_start"] = ((records.price * 1000).round().astype(int) // 50) * .05
    table = records.groupby(["code_departement","fuel","bin_start"]).size().rename("stations").reset_index()
    table["bin_end"] = table.bin_start + .05
    departments = sorted(table.code_departement.unique())
    fig = go.Figure()
    buttons = []
    for i, department in enumerate(departments):
        subset = table.loc[table.code_departement.eq(department)]
        for fuel in fuels:
            bars = subset.loc[subset.fuel.eq(fuel)]
            fig.add_bar(x=bars.bin_start+.025, y=bars.stations,name=fuel,marker_color=COLORS[fuel],
                        width=.05,opacity=.55,visible=i==0,customdata=bars[["bin_start","bin_end"]],
                        hovertemplate=f"{fuel} · {department}<br>[%{{customdata[0]:.2f}}, %{{customdata[1]:.2f}}) €/L<br>%{{y}} stations<extra></extra>")
        buttons.append(dict(label=str(department),method="update",args=[{"visible":[j==i for j in range(len(departments)) for _ in fuels]}]))
    finish(fig)
    fig.update_layout(barmode="overlay",xaxis_title="Reported price (€/L)",yaxis_title="Number of stations",
                      updatemenus=[dict(buttons=buttons,x=0,y=1.18)],margin=dict(t=80))
    report = json.loads((data_dir(root) / "quality/current.json").read_text(encoding="utf-8"))
    date = report.get("cleaned_at_utc","date unavailable")
    method = f"Snapshot prepared {date}. Select a department above the plot. Each station counts once per fuel. Bins span €0.05/L. Missing, conflicting and out-of-range prices are excluded."
    return fig, table, method, "Station price distributions by department"

