"""CLI Typer pour an-veille."""

from __future__ import annotations

import logging
from dataclasses import asdict
import os
import platform
import subprocess
from datetime import date
from pathlib import Path

import typer
import yaml
from rich.console import Console
from rich.progress import track

from .core.models import NiveauAlerte, RuleConfig
from .core.service import run_pipeline
from .core.storage.sqlite import SQLiteStorage

app = typer.Typer(help="Veille locale des amendements de l'Assemblée nationale")
watchlist_app = typer.Typer(help="Gestion des watchlists")
app.add_typer(watchlist_app, name="watchlist")
console = Console()


def _setup_workspace(workspace: Path) -> tuple[SQLiteStorage, Path]:
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "data").mkdir(exist_ok=True)
    (workspace / "db").mkdir(exist_ok=True)
    (workspace / "logs").mkdir(exist_ok=True)

    log_path = workspace / "logs" / "app.log"
    logging.basicConfig(filename=log_path, level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    storage = SQLiteStorage(workspace / "db" / "veille.sqlite")
    storage.init_schema()
    return storage, log_path


def _load_rules_from_yaml(path: Path) -> tuple[str, list[RuleConfig]]:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    rules: list[RuleConfig] = []
    for item in doc.get("rules", []):
        rules.append(
            RuleConfig(
                label=item["label"],
                termes_exact=item.get("termes_exact", []),
                expressions=item.get("expressions", []),
                synonymes=item.get("synonymes", []),
                niveau_base=NiveauAlerte(item.get("niveau_base", "info")),
                ponderations=item.get("ponderations", {}),
                surclassement=item.get("surclassement", []),
            )
        )
    return doc["name"], rules


@app.command()
def init(workspace: Path = typer.Option(..., help="Chemin du workspace local")) -> None:
    """Initialise le workspace local."""

    storage, log_path = _setup_workspace(workspace)
    storage.close()
    console.print(f"[green]Workspace initialisé:[/green] {workspace}")
    console.print(f"Base: {workspace / 'db' / 'veille.sqlite'}")
    console.print(f"Logs: {log_path}")


@watchlist_app.command("add")
def watchlist_add(
    workspace: Path = typer.Option(...),
    name: str = typer.Option(..., help="Nom explicite de la watchlist"),
    from_yaml: Path = typer.Option(..., "--from-yaml", help="Fichier YAML de watchlist"),
) -> None:
    """Ajoute une watchlist depuis un YAML."""

    storage, _ = _setup_workspace(workspace)
    yaml_name, rules = _load_rules_from_yaml(from_yaml)
    if yaml_name != name:
        console.print(f"[yellow]Nom YAML différent ({yaml_name}), nom CLI retenu ({name}).[/yellow]")
    watchlist_id = storage.upsert_watchlist(name=name, rules=rules, active=True)
    storage.close()
    console.print(f"[green]Watchlist enregistrée[/green] (id={watchlist_id}, règles={len(rules)})")


@watchlist_app.command("list")
def watchlist_list(workspace: Path = typer.Option(...)) -> None:
    """Liste les watchlists."""

    storage, _ = _setup_workspace(workspace)
    for wl in storage.list_watchlists():
        status = "active" if wl.active else "pause"
        console.print(f"- {wl.name} [{status}] ({len(wl.rules)} règles)")
    storage.close()


@watchlist_app.command("pause")
def watchlist_pause(workspace: Path = typer.Option(...), name: str = typer.Option(...)) -> None:
    storage, _ = _setup_workspace(workspace)
    storage.set_watchlist_active(name, False)
    storage.close()
    console.print(f"Watchlist '{name}' mise en pause")


@watchlist_app.command("resume")
def watchlist_resume(workspace: Path = typer.Option(...), name: str = typer.Option(...)) -> None:
    storage, _ = _setup_workspace(workspace)
    storage.set_watchlist_active(name, True)
    storage.close()
    console.print(f"Watchlist '{name}' réactivée")


@watchlist_app.command("remove")
def watchlist_remove(workspace: Path = typer.Option(...), name: str = typer.Option(...)) -> None:
    storage, _ = _setup_workspace(workspace)
    storage.remove_watchlist(name)
    storage.close()
    console.print(f"Watchlist '{name}' supprimée")


@watchlist_app.command("export")
def watchlist_export(workspace: Path = typer.Option(...), name: str = typer.Option(...), output: Path = typer.Option(...)) -> None:
    storage, _ = _setup_workspace(workspace)
    target = next((wl for wl in storage.list_watchlists() if wl.name == name), None)
    if not target:
        raise typer.BadParameter(f"Watchlist introuvable: {name}")
    doc = {
        "name": target.name,
        "rules": [asdict(rule) | {"niveau_base": rule.niveau_base.value} for rule in target.rules],
    }
    output.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    storage.close()
    console.print(f"Watchlist exportée vers {output}")


@app.command()
def run(
    workspace: Path = typer.Option(...),
    today: bool = typer.Option(False, "--today"),
    last_days: int | None = typer.Option(None, "--last-days"),
    from_date: date | None = typer.Option(None, "--from"),
    to_date: date | None = typer.Option(None, "--to"),
    watchlist: list[str] = typer.Option(None, "--watchlist"),
    all_active: bool = typer.Option(False, "--all-active"),
    offline_fixtures: bool = typer.Option(False, "--offline-fixtures"),
) -> None:
    """Lance un run de veille."""

    storage, _ = _setup_workspace(workspace)
    available = storage.list_watchlists()
    selected = [w for w in available if (w.name in watchlist if watchlist else False)]
    if all_active:
        selected = [w for w in available if w.active]
    if not selected:
        raise typer.BadParameter("Aucune watchlist sélectionnée (utiliser --watchlist ou --all-active).")
    if not any([today, last_days, from_date and to_date]):
        raise typer.BadParameter("Spécifier --today, --last-days N, ou --from/--to.")

    for _ in track(range(1), description="Exécution du pipeline..."):
        run_id, stats = run_pipeline(
            storage=storage,
            workspace=workspace,
            watchlists=selected,
            today=today,
            last_days=last_days,
            date_from=from_date,
            date_to=to_date,
            offline_fixtures=offline_fixtures,
        )
    storage.close()
    console.print(f"[green]Run terminé[/green] id={run_id}")
    console.print(
        f"Publications={stats.publications_count} | amendements nouveaux={stats.amendements_count} | cache={stats.cached_count} | matches={stats.matches_count}"
    )
    console.print(f"Répartition niveaux: {stats.by_niveau}")
    console.print(f"Exports: {workspace / 'data'}")


@app.command()
def open(workspace: Path = typer.Option(...)) -> None:
    """Ouvre le dossier data du workspace."""

    data_dir = workspace / "data"
    if not data_dir.exists():
        console.print(f"Dossier inexistant: {data_dir}")
        return
    system = platform.system().lower()
    try:
        if "windows" in system:
            os.startfile(data_dir)  # type: ignore[attr-defined]
        elif "darwin" in system:
            subprocess.run(["open", str(data_dir)], check=False)
        else:
            subprocess.run(["xdg-open", str(data_dir)], check=False)
        console.print(f"Ouverture de {data_dir}")
    except Exception:
        console.print(f"Impossible d'ouvrir automatiquement. Chemin: {data_dir}")


if __name__ == "__main__":
    app()
