"""Exports CSV/XLSX des résultats."""

from __future__ import annotations

import json
from pathlib import Path

try:
    import pandas as pd
except Exception:
    pd = None
import csv


def export_amendements_csv(rows: list[dict[str, object]], output_path: Path) -> None:
    """Exporte les amendements normalisés en CSV."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    normalized: list[dict[str, object]] = []
    for row in rows:
        normalized.append(
            {
                "uid": row.get("uid"),
                "json_url": row.get("json_url"),
                "official_url": row.get("official_url"),
                "text": row.get("text"),
                "content_hash": row.get("content_hash"),
                "fetched_at": row.get("fetched_at"),
            }
        )
    if pd is not None:
        pd.DataFrame(normalized).to_csv(output_path, index=False)
    else:
        with output_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(normalized[0].keys()) if normalized else ["uid","json_url","official_url","text","content_hash","fetched_at"])
            writer.writeheader()
            writer.writerows(normalized)


def export_matches(rows: list[dict[str, object]], csv_path: Path, xlsx_path: Path) -> None:
    """Exporte matches en CSV et XLSX avec feuille summary."""

    csv_path.parent.mkdir(parents=True, exist_ok=True)
    formatted: list[dict[str, object]] = []
    for row in rows:
        formatted.append({**row, "snippets": " | ".join(json.loads(str(row.get("snippets_json") or "[]")))})

    cols = ["run_id", "watchlist_id", "uid", "score", "niveau", "snippets", "explanation", "resume", "matched_at"]
    if pd is not None:
        df = pd.DataFrame(formatted)
        if df.empty:
            df = pd.DataFrame(columns=cols)
        df.to_csv(csv_path, index=False)
        summary = (df.groupby(["niveau", "watchlist_id"], dropna=False).size().reset_index(name="nb_matches") if not df.empty else pd.DataFrame(columns=["niveau", "watchlist_id", "nb_matches"]))
        with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="matches", index=False)
            summary.to_excel(writer, sheet_name="summary", index=False)
    else:
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=cols)
            writer.writeheader()
            for item in formatted:
                writer.writerow({k: item.get(k, "") for k in cols})
        # Fallback minimal sans dépendance openpyxl/pandas
        xlsx_path.write_text("Export XLSX indisponible sans pandas/openpyxl dans cet environnement.", encoding="utf-8")

