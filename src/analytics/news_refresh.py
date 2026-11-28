from contextlib import contextmanager
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import os
from xml.etree.ElementTree import ParseError

from src.ingestion.news_sources import SOURCES, PARIS, collect
from src.processing.news_events import select_events
from src.storage.news_edition import read, publish
from src.analytics.news_summary import summarize


@contextmanager
def claim(path):
    """OS releases the lock automatically when the process exits."""
    with path.open("a+b") as file:
        if not file.tell():
            file.write(b"0")
            file.flush()
        file.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(file,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            yield False
            return
        yield True


def refresh(root, key="", manual=False, now=None):
    now = (now or datetime.now(PARIS)).astimezone(PARIS)
    today = now.date()
    folder = root/"data/news"
    folder.mkdir(parents=True,exist_ok=True)
    edition_path, attempt_path = folder/"edition.json", folder/"attempt.json"
    with claim(folder/"refresh.lock") as acquired:
        previous = read(edition_path) or read(root/"assets/news/offline.json")
        if not acquired:
            return previous, "Another visitor is refreshing the edition."
        attempt = read(attempt_path)
        if not manual and attempt.get("day") == today.isoformat():
            return previous, attempt.get("notice","")
        publish(attempt_path,dict(day=today.isoformat(),notice="Refresh did not complete."))
        status, items = {}, []
        with ThreadPoolExecutor(max_workers=len(SOURCES)) as pool:
            jobs = {p:pool.submit(collect,p,url) for p,url in SOURCES.items()}
            for publisher, job in jobs.items():
                try:
                    batch = job.result()
                    status[publisher] = "available"
                    items.extend(batch)
                except (OSError, ValueError, ParseError):
                    status[publisher] = "unavailable"
        successful = sum(s=="available" for s in status.values())
        if not successful:
            notice = "Sources unreachable. Showing the last saved edition." if previous else "Offline. No saved edition is available."
            publish(attempt_path,dict(day=today.isoformat(),notice=notice))
            return previous, notice
        older = [s for group in previous.get("events",[]) for s in group]
        events = select_events(older+items,today)
        try:
            findings = summarize(events,key)
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            findings = []
        edition = dict(as_of=now.isoformat(),events=events,status=status,findings=findings)
        if not findings:
            last = (dict(as_of=previous.get("as_of"),findings=previous["findings"]) if previous.get("findings")
                    else previous.get("previous_summary"))
            if last:
                edition["previous_summary"] = last
        notice = "Partial coverage. Some publishers could not be reached." if successful<len(SOURCES) else ""
        publish(edition_path,edition)
        publish(attempt_path,dict(day=today.isoformat(),notice=notice))
        return edition,notice

