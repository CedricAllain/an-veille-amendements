"""Moteur de matching watchlist/amendement."""

from __future__ import annotations

import re
from datetime import datetime

try:
    from rapidfuzz import fuzz
except Exception:
    import difflib

    class _Fuzz:
        @staticmethod
        def partial_ratio(a: str, b: str) -> int:
            return int(difflib.SequenceMatcher(a=a, b=b).ratio() * 100)

    fuzz = _Fuzz()

from ..models import MatchResult, NiveauAlerte, RuleConfig, Watchlist
from ..text import extract_snippet, normalize_text

DEFAULT_WEIGHTS = {
    "terme": 10.0,
    "expression": 12.0,
    "synonyme": 8.0,
    "fuzzy": 5.0,
}

LEVEL_ORDER = {
    NiveauAlerte.INFO: 1,
    NiveauAlerte.IMPORTANT: 2,
    NiveauAlerte.CRITIQUE: 3,
}


def _safe_finditer(pattern: str, text: str) -> list[re.Match[str]]:
    try:
        return list(re.finditer(pattern, text))
    except re.error:
        return []


def _apply_surclassement(text: str, current: NiveauAlerte, surclassement: list[dict[str, object]]) -> NiveauAlerte:
    words = text.split()
    for rule in surclassement:
        patterns = [normalize_text(p) for p in rule.get("patterns", []) if isinstance(p, str)]
        window = int(rule.get("fenetre_mots", 30))
        target = NiveauAlerte(str(rule.get("niveau", "critique")))
        if len(patterns) < 2:
            continue
        positions: dict[str, list[int]] = {}
        for pat in patterns:
            positions[pat] = [i for i, w in enumerate(words) if pat in w or w in pat]
        if all(positions.values()):
            for a in positions[patterns[0]]:
                for other in patterns[1:]:
                    if any(abs(a - b) <= window for b in positions[other]):
                        if LEVEL_ORDER[target] > LEVEL_ORDER[current]:
                            return target
    return current


def match_watchlist(
    watchlist: Watchlist,
    uid: str,
    raw_text: str,
    resume: str,
    fuzzy_threshold: int = 90,
    enable_fuzzy: bool = False,
) -> list[MatchResult]:
    """Applique les règles d'une watchlist à un texte d'amendement."""

    normalized = normalize_text(raw_text)
    results: list[MatchResult] = []
    for rule in watchlist.rules:
        score = 0.0
        snippets: list[str] = []
        reasons: list[str] = []
        weights = {**DEFAULT_WEIGHTS, **rule.ponderations}

        for term in rule.termes_exact:
            nterm = normalize_text(term)
            for match in _safe_finditer(rf"\b{re.escape(nterm)}\b", normalized):
                score += weights["terme"]
                snippets.append(extract_snippet(raw_text, match.start(), match.end()))
                reasons.append(f"terme:{term}")

        for expr in rule.expressions:
            for match in _safe_finditer(expr, normalized):
                score += weights["expression"]
                snippets.append(extract_snippet(raw_text, match.start(), match.end()))
                reasons.append(f"expression:{expr}")

        for syn in rule.synonymes:
            nsyn = normalize_text(syn)
            for match in _safe_finditer(rf"\b{re.escape(nsyn)}\b", normalized):
                score += weights["synonyme"]
                snippets.append(extract_snippet(raw_text, match.start(), match.end()))
                reasons.append(f"synonyme:{syn}")
            if enable_fuzzy:
                ratio = fuzz.partial_ratio(nsyn, normalized)
                if ratio >= fuzzy_threshold:
                    score += weights["fuzzy"]
                    reasons.append(f"fuzzy:{syn}:{ratio}")

        if score <= 0:
            continue

        niveau = _apply_surclassement(normalized, rule.niveau_base, rule.surclassement)
        explanation = f"{rule.label} -> {', '.join(reasons)} | score={score:.1f}"
        results.append(
            MatchResult(
                watchlist_id=watchlist.id or -1,
                watchlist_name=watchlist.name,
                uid=uid,
                score=score,
                niveau=niveau,
                snippets=snippets[:3],
                explanation=explanation,
                resume=resume,
                matched_at=datetime.utcnow(),
            )
        )
    return results
