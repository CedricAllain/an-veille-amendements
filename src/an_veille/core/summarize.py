"""Résumé des amendements (extractif V1 et stub LLM)."""

from __future__ import annotations

from abc import ABC, abstractmethod
import re


class Summarizer(ABC):
    """Interface de résumé.

    Notes
    -----
    Cette abstraction permet d'ajouter un provider LLM ultérieurement
    sans modifier le pipeline principal.
    """

    @abstractmethod
    def summarize(self, text: str, meta: dict[str, object] | None = None) -> str:
        """Construit un résumé court."""


class ExtractiveSummarizer(Summarizer):
    """Résumé extractif sans modèle externe."""

    def summarize(self, text: str, meta: dict[str, object] | None = None) -> str:
        """Retourne un résumé 2-3 phrases.

        Parameters
        ----------
        text : str
            Texte nettoyé de l'amendement.
        meta : dict[str, object] | None
            Métadonnées brutes JSON.

        Returns
        -------
        str
            Résumé court extractif.
        """

        meta = meta or {}
        objet = meta.get("objet")
        if isinstance(objet, str) and objet.strip():
            return objet.strip()[:500]
        if isinstance(objet, dict):
            joined = " ".join(str(v) for v in objet.values() if isinstance(v, str)).strip()
            if joined:
                return joined[:500]
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        if not sentences:
            return text[:300]
        return " ".join(sentences[:3])[:500]


class LLMSummarizer(Summarizer):
    """Stub de future intégration LLM.

    Notes
    -----
    Cette classe est volontairement inactive en V1 locale.
    """

    def summarize(self, text: str, meta: dict[str, object] | None = None) -> str:
        raise NotImplementedError(
            "LLMSummarizer est un stub. Brancher un provider ultérieurement."
        )
