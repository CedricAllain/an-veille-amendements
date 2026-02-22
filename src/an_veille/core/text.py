"""Utilitaires de normalisation et extraction de snippets."""

from __future__ import annotations

import re
import unicodedata


def normalize_text(text: str) -> str:
    """Normalise un texte pour le matching.

    Parameters
    ----------
    text : str
        Texte brut.

    Returns
    -------
    str
        Texte en minuscule, sans accents, avec espaces unifiés.
    """

    lowered = text.lower()
    nkfd = unicodedata.normalize("NFKD", lowered)
    no_accents = "".join(ch for ch in nkfd if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^\w\s]", " ", no_accents)
    compact = re.sub(r"\s+", " ", cleaned).strip()
    return compact


def tokenize(text: str) -> list[str]:
    """Découpe un texte normalisé en tokens."""

    return normalize_text(text).split()


def extract_snippet(text: str, match_start: int, match_end: int, window_words: int = 40) -> str:
    """Extrait un snippet contextuel autour d'une zone de match.

    Parameters
    ----------
    text : str
        Texte source.
    match_start : int
        Index de début du match.
    match_end : int
        Index de fin du match.
    window_words : int, default=40
        Taille de la fenêtre autour du match.

    Returns
    -------
    str
        Extrait textuel tronqué.
    """

    words = text.split()
    if not words:
        return ""
    prefix = text[:match_start]
    start_word_idx = len(prefix.split())
    span_words = max(1, len(text[match_start:match_end].split()))
    snippet_start = max(0, start_word_idx - window_words)
    snippet_end = min(len(words), start_word_idx + span_words + window_words)
    snippet = " ".join(words[snippet_start:snippet_end])
    return snippet
