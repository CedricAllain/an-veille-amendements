# Architecture

## MVP local

Le package `an_veille` est organisé en modules:

- `core/publications.py`: téléchargement + parsing CSV de publication.
- `core/amendements.py`: récupération JSON amendement et normalisation.
- `core/matching/`: matching exact/regex/fuzzy + scoring.
- `core/summarize.py`: interface `Summarizer`, implémentation extractive, stub LLM.
- `core/storage/sqlite.py`: schéma local et DAO.
- `core/export.py`: exports CSV/XLSX.
- `cli.py`: commandes Typer.

Le run pipeline stocke et déduplique dans SQLite, puis exporte les résultats.

## Futur déploiement interne

- API FastAPI exposant runs, watchlists et matches.
- Scheduler dédié (APScheduler/Celery).
- Notifications (SMTP, webhook Tchap).
- Providers LLM via interface `Summarizer`/future `WatchlistEnhancer`.
