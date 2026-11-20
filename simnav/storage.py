"""Local SQLite storage for saved SimBrief OFPs (project spec section 3)."""

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


class Database:
    def __init__(self, path="simnav.db"):
        self.path = str(path)
        self._lock = threading.Lock()
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._session() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS plans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    dep TEXT NOT NULL DEFAULT '',
                    arr TEXT NOT NULL DEFAULT '',
                    flight_number TEXT NOT NULL DEFAULT '',
                    aircraft TEXT NOT NULL DEFAULT '',
                    route TEXT NOT NULL DEFAULT '',
                    plan TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_plans_created ON plans(created_at DESC)"
            )

    @contextmanager
    def _session(self):
        with self._lock:
            conn = sqlite3.connect(self.path, timeout=10)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

    def save_plan(self, plan):
        if not isinstance(plan, dict):
            raise ValueError("plano inválido")
        dep = str(plan.get("dep") or "").upper().strip()
        arr = str(plan.get("arr") or "").upper().strip()
        if not dep and not arr:
            raise ValueError("plano sem origem/destino")
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._session() as conn:
            cursor = conn.execute(
                "INSERT INTO plans (dep, arr, flight_number, aircraft, route, plan, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    dep,
                    arr,
                    str(plan.get("flight_number") or ""),
                    str(plan.get("aircraft") or ""),
                    str(plan.get("route") or ""),
                    json.dumps(plan, ensure_ascii=False),
                    created_at,
                ),
            )
            return cursor.lastrowid

    def list_plans(self, limit=20):
        limit = max(1, min(int(limit), 100))
        with self._session() as conn:
            rows = conn.execute(
                "SELECT id, dep, arr, flight_number, aircraft, created_at"
                " FROM plans ORDER BY created_at DESC, id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_plan(self, plan_id):
        with self._session() as conn:
            row = conn.execute(
                "SELECT id, dep, arr, flight_number, aircraft, route, plan, created_at"
                " FROM plans WHERE id = ?",
                (int(plan_id),),
            ).fetchone()
        if row is None:
            return None
        entry = dict(row)
        try:
            entry["plan"] = json.loads(entry["plan"])
        except (TypeError, ValueError):
            return None
        return entry

    def delete_plan(self, plan_id):
        with self._session() as conn:
            cursor = conn.execute("DELETE FROM plans WHERE id = ?", (int(plan_id),))
            return cursor.rowcount > 0

    def count(self):
        with self._session() as conn:
            row = conn.execute("SELECT COUNT(*) AS n FROM plans").fetchone()
        return int(row["n"])
