"""Récupération et parsing des publications opendata AN."""

from __future__ import annotations

import csv
import io
from datetime import date, timedelta

from .models import PublicationEntry

BASE_URL = "https://www.assemblee-nationale.fr/dyn/opendata/list-publication"


class PublicationError(RuntimeError):
    """Erreur lors de la récupération des publications."""


def build_publication_urls(
    today: bool = False,
    last_days: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[str]:
    """Construit les URL de publication à traiter."""

    if today:
        return [f"{BASE_URL}/publication_j.csv"]
    if last_days:
        return [f"{BASE_URL}/publication_j-{i}.csv" for i in range(last_days)]
    if date_from and date_to:
        urls: list[str] = []
        current = date_from
        while current <= date_to:
            urls.append(f"{BASE_URL}/publication_{current.isoformat()}.csv")
            current += timedelta(days=1)
        return urls
    raise ValueError("Période invalide: fournir --today, --last-days, ou --from/--to")


def fetch_csv(url: str, timeout: int = 20, retries: int = 2) -> str:
    """Télécharge un CSV publication avec retry simple."""

    last_exc: Exception | None = None
    for _ in range(retries + 1):
        try:
            import requests
            response = requests.get(url, timeout=timeout)
            if response.status_code == 404 and not url.endswith(".csv"):
                response = requests.get(f"{url}.csv", timeout=timeout)
            response.raise_for_status()
            return response.text
        except Exception as exc:
            last_exc = exc
    raise PublicationError(f"Échec téléchargement publication: {url}") from last_exc


def parse_publication_csv(content: str) -> list[PublicationEntry]:
    """Parse un CSV publication en entrées structurées."""

    sample = content.splitlines()[0] if content.strip() else ""
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(content), delimiter=delimiter)
    entries: list[PublicationEntry] = []
    for row in reader:
        source = row.get("URL Source") or row.get("url_source") or row.get("source") or ""
        if not source:
            continue
        entries.append(
            PublicationEntry(
                date_publication=(row.get("Date publication") or row.get("date") or ""),
                timestamp=(row.get("Horodatage") or row.get("timestamp") or ""),
                url_source=source,
            )
        )
    return entries


def filter_amendement_urls(entries: list[PublicationEntry]) -> list[str]:
    """Filtre les URLs de publications pour conserver les amendements."""

    urls = []
    for entry in entries:
        source = entry.url_source
        if "amendements" in source or "/dyn/opendata/" in source:
            urls.append(source)
    return urls
