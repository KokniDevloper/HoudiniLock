from __future__ import annotations

from contextlib import closing
import os
from pathlib import Path
import sqlite3
from typing import Any


DEFAULT_DATA_DIR = Path(
    os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local"
) / "HoudiniLock"
DEFAULT_DB_PATH = DEFAULT_DATA_DIR / "vault.db"


class VaultStorage:
    """SQLite persistence layer for already-encrypted vault entries."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def initialize(self) -> None:
        """Create the SQLite database file and entries table if missing."""
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS entries (
                        id TEXT PRIMARY KEY,
                        website TEXT NOT NULL,
                        username TEXT NOT NULL,
                        encrypted_password BLOB NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )

    def insert_entry(
        self,
        entry_id: str,
        website: str,
        username: str,
        encrypted_password: bytes,
        updated_at: str,
    ) -> None:
        """Insert a new already-encrypted entry into SQLite."""
        blob = bytes(encrypted_password)
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO entries (id, website, username, encrypted_password, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (entry_id, website, username, sqlite3.Binary(blob), updated_at),
                )

    def list_entries(self) -> list[dict[str, Any]]:
        """Return all stored entries with encrypted_password as raw bytes."""
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT id, website, username, encrypted_password, updated_at
                FROM entries
                ORDER BY rowid DESC
                """
            ).fetchall()

        return [
            {
                "id": str(row["id"]),
                "website": str(row["website"]),
                "username": str(row["username"]),
                "password": bytes(row["encrypted_password"]),
                "updated": str(row["updated_at"]),
            }
            for row in rows
        ]

    def update_entry(
        self,
        entry_id: str,
        website: str,
        username: str,
        encrypted_password: bytes,
        updated_at: str,
    ) -> bool:
        """Update an existing entry by ID. Returns True if a row was updated."""
        blob = bytes(encrypted_password)
        with closing(self._connect()) as conn:
            with conn:
                cursor = conn.execute(
                    """
                    UPDATE entries
                    SET website = ?, username = ?, encrypted_password = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (website, username, sqlite3.Binary(blob), updated_at, entry_id),
                )
                return cursor.rowcount > 0

    def delete_entries(self, entry_ids: list[str]) -> int:
        """Delete entries matching the given IDs. Returns deleted row count."""
        cleaned_ids = [str(eid) for eid in entry_ids if eid]
        if not cleaned_ids:
            return 0

        placeholders = ", ".join("?" for _ in cleaned_ids)
        with closing(self._connect()) as conn:
            with conn:
                cursor = conn.execute(
                    f"DELETE FROM entries WHERE id IN ({placeholders})",
                    cleaned_ids,
                )
                return cursor.rowcount