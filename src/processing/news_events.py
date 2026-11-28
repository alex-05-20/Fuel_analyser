from datetime import date, timedelta
import re
import unicodedata


def normalize(text):
    return unicodedata.normalize("NFKD", text.casefold()).encode("ascii","ignore").decode()


def select_events(items, today):
    unique = {}
    for item in items:
        try:
            day = date.fromisoformat(item["date"])
        except (KeyError, ValueError):
            continue
        if not today-timedelta(days=29) <= day <= today:
            continue
        text = normalize(item['title']+" "+item['evidence'])
        if not re.search(r"carburant|road fuel|gazole|gasoil|diesel|sans.plomb|raffinerie|prix de l.essence|\b(?:sp95|sp98|e85|gplc|ticpe)\b", text):
            continue
        if item.get("publisher") == "Reporterre" and not re.search(r"france|francais|francaise|hexagone|corse|metropole|ile-de-france|gouvernement francais",text):
            continue
        item = dict(item)
        if "france" in text:
            item.setdefault("territory","France")
        fuels = re.findall(r"\b(?:sp95(?:-e10)?|sp98|diesel|gazole|gplc|e85)\b",text,re.I)
        if fuels:
            item.setdefault("fuel",", ".join(dict.fromkeys(f.upper() for f in fuels)))
        unique[item["url"].split("#")[0]] = item
    groups = {}
    for item in sorted(unique.values(),key=lambda x:x['date'],reverse=True):
        key = (item["date"], item.get("legal_url") or normalize(item["title"]),item.get("legal_status",""))
        groups.setdefault(key, []).append(item)
    return list(groups.values())

