"""Service principal d'exécution de la veille."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .amendements import derive_json_url, fetch_amendement_json, normalize_amendement_payload
from .export import export_amendements_csv, export_matches
from .matching import match_watchlist
from .models import RunStats
from .publications import build_publication_urls, fetch_csv, filter_amendement_urls, parse_publication_csv
from .storage.sqlite import SQLiteStorage
from .summarize import ExtractiveSummarizer


def run_pipeline(
    storage: SQLiteStorage,
    workspace: Path,
    watchlists: list,
    today: bool,
    last_days: int | None,
    date_from: date | None,
    date_to: date | None,
    offline_fixtures: bool = False,
) -> tuple[int, RunStats]:
    """Exécute un run complet de veille locale."""

    period = {
        "today": today,
        "last_days": last_days,
        "from": date_from.isoformat() if date_from else None,
        "to": date_to.isoformat() if date_to else None,
    }
    run_id = storage.create_run(period=period, watchlists=[w.name for w in watchlists])
    stats = RunStats()
    summarizer = ExtractiveSummarizer()

    if offline_fixtures:
        fixture_path = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "publication_j_sample.csv"
        csv_contents = [fixture_path.read_text(encoding="utf-8")]
    else:
        urls = build_publication_urls(today=today, last_days=last_days, date_from=date_from, date_to=date_to)
        csv_contents = [fetch_csv(url) for url in urls]

    all_amendement_urls: set[str] = set()
    for content in csv_contents:
        entries = parse_publication_csv(content)
        stats.publications_count += len(entries)
        all_amendement_urls.update(filter_amendement_urls(entries))

    for source_url in sorted(all_amendement_urls):
        json_url = derive_json_url(source_url)
        if offline_fixtures:
            uid = json_url.rsplit("/", 1)[-1].replace(".json", "")
            fixture_json = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / f"{uid}.json"
            if not fixture_json.exists():
                continue
            payload = json.loads(fixture_json.read_text(encoding="utf-8"))
        else:
            payload = fetch_amendement_json(json_url)

        record = normalize_amendement_payload(payload, json_url)
        changed = storage.save_amendement(record)
        if changed:
            stats.amendements_count += 1
        else:
            stats.cached_count += 1

        resume = summarizer.summarize(record.texte, record.meta)
        for watchlist in watchlists:
            matches = match_watchlist(watchlist, record.uid, record.texte, resume)
            for match in matches:
                storage.save_match(run_id, match)
                stats.matches_count += 1
                stats.by_niveau[match.niveau.value] = stats.by_niveau.get(match.niveau.value, 0) + 1

    storage.update_run_stats(run_id, stats)
    data_dir = workspace / "data"
    export_amendements_csv(storage.get_all_amendements(), data_dir / "amendements.csv")
    export_matches(storage.get_matches_for_run(run_id), data_dir / "matches.csv", data_dir / "matches.xlsx")
    return run_id, stats
