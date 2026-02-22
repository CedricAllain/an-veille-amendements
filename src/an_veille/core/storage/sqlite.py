"""Couche SQLite: schéma et DAO principal."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from pathlib import Path

from ..models import AmendementRecord, MatchResult, RuleConfig, RunStats, Watchlist


class SQLiteStorage:
    """Accès principal à la base locale SQLite."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row

    def close(self) -> None:
        self.conn.close()

    def init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS watchlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                watchlist_id INTEGER NOT NULL,
                label TEXT NOT NULL,
                niveau_base TEXT NOT NULL,
                json_config TEXT NOT NULL,
                FOREIGN KEY(watchlist_id) REFERENCES watchlists(id)
            );
            CREATE TABLE IF NOT EXISTS publications_seen (
                date TEXT,
                timestamp TEXT,
                url TEXT,
                content_hash TEXT,
                PRIMARY KEY (date, timestamp, url)
            );
            CREATE TABLE IF NOT EXISTS amendements (
                uid TEXT PRIMARY KEY,
                json_url TEXT,
                official_url TEXT,
                text TEXT,
                meta_json TEXT,
                content_hash TEXT,
                fetched_at TEXT
            );
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT DEFAULT CURRENT_TIMESTAMP,
                period_json TEXT,
                watchlists_json TEXT,
                stats_json TEXT
            );
            CREATE TABLE IF NOT EXISTS matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER,
                watchlist_id INTEGER,
                uid TEXT,
                score REAL,
                niveau TEXT,
                snippets_json TEXT,
                explanation TEXT,
                resume TEXT,
                matched_at TEXT,
                FOREIGN KEY(run_id) REFERENCES runs(id)
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_publications_unique ON publications_seen(date, timestamp, url);
            CREATE UNIQUE INDEX IF NOT EXISTS idx_amendements_uid ON amendements(uid);
            """
        )
        self.conn.commit()

    def upsert_watchlist(self, name: str, rules: list[RuleConfig], active: bool = True) -> int:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO watchlists(name, active, updated_at)
            VALUES(?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(name) DO UPDATE SET active=excluded.active, updated_at=CURRENT_TIMESTAMP
            """,
            (name, int(active)),
        )
        watchlist_id = cur.execute("SELECT id FROM watchlists WHERE name=?", (name,)).fetchone()["id"]
        cur.execute("DELETE FROM rules WHERE watchlist_id=?", (watchlist_id,))
        for rule in rules:
            cur.execute(
                "INSERT INTO rules(watchlist_id, label, niveau_base, json_config) VALUES(?,?,?,?)",
                (watchlist_id, rule.label, rule.niveau_base.value, json.dumps(asdict(rule), ensure_ascii=False)),
            )
        self.conn.commit()
        return int(watchlist_id)

    def list_watchlists(self) -> list[Watchlist]:
        cur = self.conn.cursor()
        rows = cur.execute("SELECT id, name, active FROM watchlists ORDER BY name").fetchall()
        watchlists: list[Watchlist] = []
        for row in rows:
            rules_rows = cur.execute("SELECT json_config FROM rules WHERE watchlist_id=?", (row["id"],)).fetchall()
            rules = []
            for r in rules_rows:
                cfg = json.loads(r["json_config"])
                cfg["niveau_base"] = cfg.get("niveau_base", "info")
                from ..models import NiveauAlerte

                cfg["niveau_base"] = NiveauAlerte(cfg["niveau_base"])
                rules.append(RuleConfig(**cfg))
            watchlists.append(Watchlist(id=row["id"], name=row["name"], active=bool(row["active"]), rules=rules))
        return watchlists

    def set_watchlist_active(self, name: str, active: bool) -> None:
        self.conn.execute(
            "UPDATE watchlists SET active=?, updated_at=CURRENT_TIMESTAMP WHERE name=?", (int(active), name)
        )
        self.conn.commit()

    def remove_watchlist(self, name: str) -> None:
        cur = self.conn.cursor()
        row = cur.execute("SELECT id FROM watchlists WHERE name=?", (name,)).fetchone()
        if row:
            cur.execute("DELETE FROM rules WHERE watchlist_id=?", (row["id"],))
            cur.execute("DELETE FROM watchlists WHERE id=?", (row["id"],))
            self.conn.commit()

    def save_amendement(self, record: AmendementRecord) -> bool:
        cur = self.conn.cursor()
        existing = cur.execute("SELECT content_hash FROM amendements WHERE uid=?", (record.uid,)).fetchone()
        if existing and existing["content_hash"] == record.content_hash:
            return False
        cur.execute(
            """
            INSERT INTO amendements(uid, json_url, official_url, text, meta_json, content_hash, fetched_at)
            VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(uid) DO UPDATE SET
              json_url=excluded.json_url,
              official_url=excluded.official_url,
              text=excluded.text,
              meta_json=excluded.meta_json,
              content_hash=excluded.content_hash,
              fetched_at=excluded.fetched_at
            """,
            (
                record.uid,
                record.json_url,
                record.official_url,
                record.texte,
                json.dumps(record.meta, ensure_ascii=False),
                record.content_hash,
                record.fetched_at.isoformat(),
            ),
        )
        self.conn.commit()
        return True

    def get_all_amendements(self) -> list[dict[str, object]]:
        rows = self.conn.execute(
            "SELECT uid, json_url, official_url, text, meta_json, content_hash, fetched_at FROM amendements ORDER BY fetched_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]

    def create_run(self, period: dict[str, object], watchlists: list[str]) -> int:
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO runs(period_json, watchlists_json, stats_json) VALUES(?,?,?)",
            (json.dumps(period), json.dumps(watchlists), json.dumps({})),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def save_match(self, run_id: int, match: MatchResult) -> None:
        self.conn.execute(
            """
            INSERT INTO matches(run_id, watchlist_id, uid, score, niveau, snippets_json, explanation, resume, matched_at)
            VALUES(?,?,?,?,?,?,?,?,?)
            """,
            (
                run_id,
                match.watchlist_id,
                match.uid,
                match.score,
                match.niveau.value,
                json.dumps(match.snippets, ensure_ascii=False),
                match.explanation,
                match.resume,
                match.matched_at.isoformat(),
            ),
        )
        self.conn.commit()

    def update_run_stats(self, run_id: int, stats: RunStats) -> None:
        self.conn.execute(
            "UPDATE runs SET stats_json=? WHERE id=?",
            (json.dumps(asdict(stats), ensure_ascii=False), run_id),
        )
        self.conn.commit()

    def get_matches_for_run(self, run_id: int) -> list[dict[str, object]]:
        rows = self.conn.execute(
            "SELECT run_id, watchlist_id, uid, score, niveau, snippets_json, explanation, resume, matched_at FROM matches WHERE run_id=?",
            (run_id,),
        ).fetchall()
        return [dict(r) for r in rows]
