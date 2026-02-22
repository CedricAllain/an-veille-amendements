from pathlib import Path

from an_veille.core.models import NiveauAlerte, RuleConfig
from an_veille.core.service import run_pipeline
from an_veille.core.storage.sqlite import SQLiteStorage


def test_run_pipeline_offline(tmp_path: Path):
    workspace = tmp_path / "workspace"
    db = workspace / "db" / "veille.sqlite"
    storage = SQLiteStorage(db)
    storage.init_schema()
    storage.upsert_watchlist(
        name="Cour des comptes",
        rules=[
            RuleConfig(
                label="r",
                termes_exact=["Cour des comptes"],
                expressions=[r"\\brue cambon\\b"],
                synonymes=["magistrats financiers", "sages de la rue Cambon"],
                niveau_base=NiveauAlerte.IMPORTANT,
            )
        ],
    )
    watchlists = [w for w in storage.list_watchlists() if w.active]
    run_id, stats = run_pipeline(
        storage=storage,
        workspace=workspace,
        watchlists=watchlists,
        today=True,
        last_days=None,
        date_from=None,
        date_to=None,
        offline_fixtures=True,
    )
    assert run_id > 0
    assert stats.matches_count >= 1
    assert (workspace / "data" / "amendements.csv").exists()
    assert (workspace / "data" / "matches.csv").exists()
    assert (workspace / "data" / "matches.xlsx").exists()
    storage.close()
