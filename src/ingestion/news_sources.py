"""Direct French publisher feeds and ministry bulletin index."""
from io import BytesIO
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from datetime import datetime
from email.utils import parsedate_to_datetime
from html import unescape
import re
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
SOURCES = {
    "Ministry of Ecological Transition": "https://www.ecologie.gouv.fr/politiques-publiques/prix-produits-petroliers",
    "Service Public": "https://www.service-public.gouv.fr/abonnements/rss/actu-actualites-particuliers.rss",
    "Franceinfo": "https://www.franceinfo.fr/economie/transports/prix-des-carburants.rss",
    "Reporterre": "https://reporterre.net/spip.php?page=backend-simple",
}


def fetch(url):
    request = Request(url, headers={"User-Agent": "FuelAnalyser/1.0 (educational news reader)"})
    with urlopen(request, timeout=6) as response:
        data = response.read(3_000_001)
    if len(data) > 3_000_000:
        raise ValueError("Source too large")
    return data


def plain(value):
    return " ".join(unescape(re.sub("<[^>]+>", " ", value or "")).split())


def collect(publisher, url):
    data = fetch(url)
    result = []
    if publisher == "Ministry of Ecological Transition":
        for href, year, month, day in re.findall(r'href=["\']([^"\']*NPG[-_](\d{4})[.-](\d\d)[.-](\d\d)\.pdf)["\']', data.decode("utf8", "replace"), re.I):
            link = urljoin(url, href)
            if urlsplit(link).hostname == urlsplit(url).hostname:
                result.append(dict(title="French weekly road fuel price bulletin", date=f"{year}-{month}-{day}",
                                   url=link, publisher=publisher, evidence="",territory="France"))
        if not result:
            raise ValueError("Bulletin index unavailable")
        latest = max(result,key=lambda r:r["date"])
        try:
            pdf = PdfReader(BytesIO(fetch(latest["url"])))
            for page in pdf.pages[:12]:
                body = page.extract_text(extraction_mode="layout")
                if "toutes taxes comprises" not in body.lower():
                    continue
                match = re.search(r"^\s*sp95-e10\s+(\d+,\d+)\s+(\d+,\d+)",body,re.I|re.M)
                if match:
                    current,previous = [v.replace(",",".") for v in match.groups()]
                    latest.update(fuel="SP95-E10", current_cents=float(current), previous_cents=float(previous), evidence=f"French national SP95-E10 pump price including taxes, week dated {latest['date']}: {current} cents per litre versus {previous} cents per litre the previous week.")
                    break
        except (OSError,ValueError,PdfReadError):
            pass
        return result
    root = ElementTree.fromstring(data)
    if root.find("channel") is None:
        raise ValueError("Unrecognized news feed")
    for item in root.findall(".//item"):
        link = (item.findtext("link") or "").strip()
        if urlsplit(link).scheme != "https" or urlsplit(link).hostname != urlsplit(url).hostname:
            continue
        stamp = item.findtext("pubDate") or item.findtext("{http://purl.org/dc/elements/1.1/}date")
        try:
            try:
                dt = parsedate_to_datetime(stamp or "")
            except (TypeError, ValueError):
                dt = datetime.fromisoformat(stamp or "")
            date = dt.astimezone(PARIS).date() if dt.tzinfo else dt.date()
        except ValueError:
            continue
        result.append(dict(title=plain(item.findtext("title")), date=date.isoformat(), url=link,
                           publisher=publisher, evidence=plain(item.findtext("description"))[:700]))
    if publisher == "Service Public":
        for entry in result:
            if re.search(r"carburant|gazole|essence|TICPE", entry["title"]+" "+entry["evidence"], re.I):
                article = fetch(entry["url"]).decode("utf8","replace")
                official = re.search(r'https://www\.legifrance\.gouv\.fr/jorf/id/JORFTEXT[0-9]+',article)
                entry["legal_status"] = "Status unverified"
                if official:
                    entry["legal_url"] = official.group()
                    try:
                        legal_text = plain(fetch(official.group()).decode("utf8","replace"))
                        if re.search(r"JORF n[°o]\s*\d+ du \d",legal_text,re.I):
                            entry["legal_status"] = "Published in the Official Journal"
                            date = re.search(r"entre en vigueur le (\d{1,2}(?:er)? [a-zéû]+ \d{4})",legal_text,re.I)
                            if date:
                                entry["effective_date"] = date[1]
                    except (OSError,ValueError):
                        pass
    return result

