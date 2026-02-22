"""Récupération et normalisation des amendements JSON."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime

from .models import AmendementRecord


class AmendementError(RuntimeError):
    """Erreur de récupération amendement."""


def derive_json_url(source_url: str) -> str:
    """Dérive l'URL JSON opendata à partir d'une URL source."""

    if "/dyn/opendata/" in source_url and source_url.endswith(".json"):
        return source_url
    uid_match = re.search(r"([A-Za-z0-9]+)$", source_url.split("?")[0].rstrip("/"))
    if uid_match:
        uid = uid_match.group(1).replace(".xml", "").replace(".pdf", "").replace(".json", "")
        return f"https://www.assemblee-nationale.fr/dyn/opendata/{uid}.json"
    raise AmendementError(f"Impossible de dériver UID depuis {source_url}")


def extract_uid(json_url: str) -> str:
    """Extrait l'UID depuis une URL JSON opendata."""

    return json_url.rsplit("/", 1)[-1].replace(".json", "")


def official_url_from_uid(uid: str, legislature: str | None = None) -> str:
    """Construit le lien officiel dyn."""

    if legislature:
        return f"https://www.assemblee-nationale.fr/dyn/{legislature}/amendements/{uid}"
    return f"https://www.assemblee-nationale.fr/dyn/opendata/{uid}.json"


def fetch_amendement_json(url: str, timeout: int = 20, retries: int = 2) -> dict[str, object]:
    """Télécharge le JSON amendement avec retry."""

    last_exc: Exception | None = None
    for _ in range(retries + 1):
        try:
            import requests
            r = requests.get(url, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except Exception as exc:
            last_exc = exc
    raise AmendementError(f"Échec téléchargement amendement: {url}") from last_exc


def _flatten_text(node: object) -> str:
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        return " ".join(_flatten_text(v) for v in node.values())
    if isinstance(node, list):
        return " ".join(_flatten_text(v) for v in node)
    return ""


def normalize_amendement_payload(payload: dict[str, object], json_url: str) -> AmendementRecord:
    """Transforme le JSON en enregistrement normalisé.

    Parameters
    ----------
    payload : dict[str, object]
        JSON amendement brut.
    json_url : str
        URL d'origine JSON.

    Returns
    -------
    AmendementRecord
        Donnée normalisée persistable.
    """

    uid = (
        str(payload.get("uid") or payload.get("uidAmendement") or payload.get("id") or extract_uid(json_url))
    )
    legislature = str(payload.get("legislature") or "") or None
    objet = _flatten_text(payload.get("objet"))
    expose = _flatten_text(payload.get("exposeSommaire") or payload.get("expose"))
    dispositif = _flatten_text(payload.get("dispositif") or payload.get("dispositifModifie"))
    fallback = _flatten_text(payload)
    texte = "\n\n".join(part for part in [objet, expose, dispositif] if part).strip() or fallback
    content_hash = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return AmendementRecord(
        uid=uid,
        json_url=json_url,
        official_url=official_url_from_uid(uid, legislature),
        texte=texte,
        meta=payload,
        content_hash=content_hash,
        fetched_at=datetime.utcnow(),
    )
