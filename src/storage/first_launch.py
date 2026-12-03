"""Resumable first launch using the official sources."""
from src.storage.published import published
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from zipfile import BadZipFile
from xml.etree.ElementTree import ParseError
import streamlit as st
from scripts.download_annual import fetch_year
from scripts.refresh_prices import download_snapshot
from src.pipeline import publish_snapshot
from src.processing.annual import prepare_year
from src.storage.locking import PublicationBusy, publication_lock


def prepared(root, name):
    return (root / f"data/cleaned/{name}.parquet").is_file() and (root / f"data/quality/{name.split('/')[-1]}.json").is_file()


def initialise(root, years, progress):
    last = datetime.now(timezone.utc).year
    with publication_lock(root / "data/update.lock"):
        if not prepared(root, "current"):
            progress(0, "Downloading the current feed from data.gouv.fr…")
            with TemporaryDirectory(dir=root) as work:
                source = Path(work) / "current.csv"
                download_snapshot(source)
                publish_snapshot(source, root)
        raw = root / "data/raw/annual"
        raw.mkdir(parents=True, exist_ok=True)
        for index, year in enumerate(years):
            if prepared(root, f"historical/{year}"):
                continue
            progress((index+1)/(len(years)+1), f"Downloading and preparing {year} · donnees.roulez-eco.fr")
            fetch_year(year, last, raw)
            prepare_year(raw / f"{year}.zip", root / f"data/cleaned/historical/{year}.parquet")


def first_launch(root):
    if published(root):
        return
    settings = root / "official-download.json"
    if not settings.is_file():
        return
    config = json.loads(settings.read_text(encoding="utf-8"))
    years = range(config["first_year"], config["last_year"]+1)
    if prepared(root, "current") and all(prepared(root, f"historical/{year}") for year in years):
        return
    st.title("Preparing Fuel Analyser")
    st.write("The first launch needs Internet and several GB of disk space. Completed years are kept if you retry.")
    bar = st.progress(0)
    while True:
        try:
            initialise(root, years, lambda fraction, message: bar.progress(fraction, text=message))
            break
        except PublicationBusy:
            complete = sum(prepared(root, f"historical/{year}") for year in years)
            bar.progress(
                complete / len(years),
                text=f"Preparation already in progress. {complete} of {len(years)} years ready. "
                     "The dashboard will open automatically.",
            )
            sleep(10)
        except (OSError, ValueError, RuntimeError, BadZipFile, ParseError) as exc:
            st.error(f"Could not prepare the official data: {exc}")
            st.button("Retry")
            st.stop()
    st.rerun()
