"""Read only the station fields used by Budget and price dispersion."""
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from src.analytics.data import STATION_COLUMNS
from src.processing.quality_rules import analytical_events, clean_station_view


def read_stations(path):
    with pq.ParquetFile(path) as source:
        parts = [batch.to_pandas().drop_duplicates() for batch in
                 source.iter_batches(columns=STATION_COLUMNS, batch_size=32768, use_threads=False)]
    return clean_station_view(pd.concat(parts, ignore_index=True).drop_duplicates())


def read_prices(path, fuel):
    # Keep reports with the same timestamp together even across Parquet row groups.
    # A calendar month is small enough to validate without copying a full year in pandas.
    columns = ["station_id", "fuel", "fuel_code", "price_reported_at", "price_eur_l",
               "no_price", "archive_year"]
    output = ["station_id", "price_reported_at", "price_eur_l", "analysis_eligible",
              "suspect_price", "outside_archive_year"]
    with pq.ParquetFile(path) as source:
        batches = [b.filter(pc.equal(b.column("fuel"), fuel)) for b in
                   source.iter_batches(columns=columns, batch_size=32768, use_threads=False)]
    table = pa.Table.from_batches(batches)
    months = pc.month(table["price_reported_at"])
    parts = []
    for month in range(1, 13):
        rows = table.filter(pc.equal(months, month))
        if rows.num_rows:
            parts.append(analytical_events(rows.to_pandas())[output])
    if not parts:
        return analytical_events(table.slice(0, 0).to_pandas())[output]
    return pd.concat(parts, ignore_index=True)
