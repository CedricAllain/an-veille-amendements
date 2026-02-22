# an-veille

Application **locale** de veille sur les amendements de l'Assemblée nationale française.

## Installation

```bash
pip install -e .
```

## Quickstart

```bash
an-veille init --workspace ./workspace
an-veille watchlist add --workspace ./workspace --name "Cour des comptes" --from-yaml examples/cour_des_comptes.yaml
an-veille run --workspace ./workspace --today --watchlist "Cour des comptes"
an-veille run --workspace ./workspace --last-days 7 --all-active
```

Mode démo hors-ligne (fixtures):

```bash
an-veille run --workspace ./workspace --today --all-active --offline-fixtures
```

## Commandes CLI

- `an-veille init --workspace PATH`
- `an-veille watchlist add/list/remove/pause/resume/export`
- `an-veille run --today|--last-days N|--from YYYY-MM-DD --to YYYY-MM-DD`
- `an-veille open --workspace PATH`

## Format YAML watchlist

```yaml
name: Nom Watchlist
rules:
  - label: Nom règle
    termes_exact: ["terme"]
    expressions: ["\\bexpression\\b"]
    synonymes: ["synonyme"]
    niveau_base: info|important|critique
    ponderations:
      terme: 10
      expression: 12
      synonyme: 8
    surclassement:
      - patterns: ["mot A", "mot B"]
        fenetre_mots: 30
        niveau: critique
```

## Emplacement des sorties

- `workspace/data/amendements.csv`
- `workspace/data/matches.csv`
- `workspace/data/matches.xlsx`
- `workspace/db/veille.sqlite`
- `workspace/logs/app.log`

## Limites V1

- Pas d'alertes automatiques (mail/Tchap).
- Pas de LLM activé (stub prévu).

## Roadmap

- Scheduler local (cron/Task Scheduler).
- Notifications mail/Tchap.
- Intégration LLM pour enrichir watchlists/résumés.
- Connecteurs Grist et API FastAPI interne.
