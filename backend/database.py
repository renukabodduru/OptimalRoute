"""SQLite database management for RouteOpt AI."""

from __future__ import annotations

import os
import sqlite3
import tempfile
from pathlib import Path
from typing import Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "routeopt.db"

_SCHEMA_SQL = """
    CREATE TABLE IF NOT EXISTS depots (
        depot_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        created_at TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS customers (
        customer_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        demand INTEGER NOT NULL CHECK (demand > 0),
        created_at TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS vehicles (
        vehicle_id TEXT PRIMARY KEY,
        capacity INTEGER NOT NULL CHECK (capacity > 0),
        depot_id TEXT NOT NULL,
        cost_per_km REAL NOT NULL CHECK (cost_per_km >= 0),
        fixed_cost REAL NOT NULL DEFAULT 0 CHECK (fixed_cost >= 0),
        ownership_type TEXT NOT NULL DEFAULT 'leased',
        available INTEGER NOT NULL DEFAULT 1,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY (depot_id) REFERENCES depots(depot_id) ON DELETE RESTRICT
    );

    CREATE TABLE IF NOT EXISTS optimization_runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        label TEXT NOT NULL DEFAULT 'Optimization Run',
        status TEXT NOT NULL,
        message TEXT NOT NULL,
        distance_source TEXT NOT NULL,
        time_limit_seconds INTEGER NOT NULL,
        optimized_distance_km REAL,
        baseline_distance_km REAL,
        distance_saved_km REAL,
        distance_saved_pct REAL,
        optimized_cost REAL,
        baseline_cost REAL,
        cost_saved REAL,
        avg_utilization_pct REAL,
        result_json TEXT NOT NULL,
        created_at TEXT DEFAULT (datetime('now'))
    );
"""


def _is_writable_dir(directory: Path) -> bool:
    """Return True if the directory exists (or can be created) and is writable."""
    try:
        directory.mkdir(parents=True, exist_ok=True)
        return os.access(directory, os.W_OK)
    except OSError:
        return False


def get_db_path() -> Path:
    """Return the active SQLite database file path (overrideable via env var)."""
    custom = os.environ.get("ROUTEOPT_DB_PATH")
    if custom:
        return Path(custom)
    # Vercel/serverless deployments mount /var/task read-only; /tmp is writable.
    if (
        os.environ.get("VERCEL")
        or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")
        or not _is_writable_dir(DEFAULT_DB_PATH.parent)
    ):
        return Path(tempfile.gettempdir()) / "routeopt.db"
    return DEFAULT_DB_PATH


def get_connection() -> sqlite3.Connection:
    """Open a SQLite connection with row factory and foreign keys enabled."""
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _apply_schema(conn: sqlite3.Connection) -> None:
    """Create tables and run backwards-compatible column migrations."""
    conn.executescript(_SCHEMA_SQL)
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(vehicles)").fetchall()}
    if "fixed_cost" not in cols:
        conn.execute("ALTER TABLE vehicles ADD COLUMN fixed_cost REAL NOT NULL DEFAULT 0")
    if "ownership_type" not in cols:
        conn.execute("ALTER TABLE vehicles ADD COLUMN ownership_type TEXT NOT NULL DEFAULT 'leased'")
    conn.commit()


def init_db() -> None:
    """Create database tables if they do not already exist."""
    conn = get_connection()
    try:
        _apply_schema(conn)
    finally:
        conn.close()


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency yielding a SQLite connection."""
    conn = get_connection()
    try:
        has_tables = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='depots'"
        ).fetchone()
        if has_tables is None:
            _apply_schema(conn)
        yield conn
    finally:
        conn.close()
