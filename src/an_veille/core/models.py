"""Modèles de données du domaine de veille.

Ce module centralise les structures échangées entre composants.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class NiveauAlerte(str, Enum):
    """Niveau d'alerte supporté par l'application."""

    INFO = "info"
    IMPORTANT = "important"
    CRITIQUE = "critique"


@dataclass(slots=True)
class RuleConfig:
    """Configuration d'une règle de watchlist.

    Parameters
    ----------
    label : str
        Nom lisible de la règle.
    termes_exact : list[str]
        Termes exacts à rechercher.
    expressions : list[str]
        Expressions régulières sûres.
    synonymes : list[str]
        Synonymes ou formulations alternatives.
    niveau_base : NiveauAlerte
        Niveau d'alerte initial.
    ponderations : dict[str, float]
        Poids unitaires pour le scoring.
    surclassement : list[dict[str, object]]
        Conditions de surclassement par proximité.
    """

    label: str
    termes_exact: list[str] = field(default_factory=list)
    expressions: list[str] = field(default_factory=list)
    synonymes: list[str] = field(default_factory=list)
    niveau_base: NiveauAlerte = NiveauAlerte.INFO
    ponderations: dict[str, float] = field(default_factory=dict)
    surclassement: list[dict[str, object]] = field(default_factory=list)


@dataclass(slots=True)
class Watchlist:
    """Watchlist et ses règles."""

    id: int | None
    name: str
    active: bool
    rules: list[RuleConfig]


@dataclass(slots=True)
class PublicationEntry:
    """Entrée de publication opendata."""

    date_publication: str
    timestamp: str
    url_source: str


@dataclass(slots=True)
class AmendementRecord:
    """Représentation normalisée d'un amendement."""

    uid: str
    json_url: str
    official_url: str
    texte: str
    meta: dict[str, object]
    content_hash: str
    fetched_at: datetime


@dataclass(slots=True)
class MatchResult:
    """Résultat d'un matching entre watchlist et amendement."""

    watchlist_id: int
    watchlist_name: str
    uid: str
    score: float
    niveau: NiveauAlerte
    snippets: list[str]
    explanation: str
    resume: str
    matched_at: datetime


@dataclass(slots=True)
class RunStats:
    """Indicateurs consolidés d'un run de veille."""

    publications_count: int = 0
    amendements_count: int = 0
    cached_count: int = 0
    matches_count: int = 0
    by_niveau: dict[str, int] = field(default_factory=dict)
