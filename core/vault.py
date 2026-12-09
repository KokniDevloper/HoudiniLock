from __future__ import annotations

from datetime import date
from pathlib import Path
import secrets
from typing import Any

from core.crypto import DEFAULT_KEY_PATH, VaultCrypto
from core.storage import DEFAULT_DB_PATH, VaultStorage


class VaultLockedError(RuntimeError):
    """Raised when a vault operation requiring an active key is called while locked."""


class VaultError(Exception):
    """Base domain exception for vault operations."""


class VaultManager:
    """Orchestrates vault lifecycle, encryption via VaultCrypto, and SQLite persistence."""

    def __init__(
        self,
        db_path: str | Path = DEFAULT_DB_PATH,
        key_path: str | Path = DEFAULT_KEY_PATH,
        storage: VaultStorage | None = None,
        crypto: VaultCrypto | None = None,
    ) -> None:
        self.storage = storage if storage is not None else VaultStorage(db_path=db_path)
        self.crypto = crypto if crypto is not None else VaultCrypto(key_path=key_path)
        self._unlocked = False

    @property
    def is_unlocked(self) -> bool:
        """Return True if the vault is currently unlocked and ready for crypto operations."""
        crypto_unlocked = getattr(self.crypto, "is_unlocked", None)
        if isinstance(crypto_unlocked, bool):
            return self._unlocked and crypto_unlocked
        return self._unlocked

    def _require_unlocked(self) -> None:
        if not self.is_unlocked:
            self._unlocked = False
            raise VaultLockedError("Vault is locked. Unlock it first.")

    def create_vault(self) -> None:
        """Initialize the SQLite schema and generate/wrap the vault key if missing."""
        try:
            self.storage.initialize()
            self.crypto.load_or_create_key()
        except Exception as exc:
            raise VaultError(f"Failed to create vault: {exc}") from exc

    def unlock(self) -> None:
        """Initialize storage, unwrap the vault key into memory, and mark vault unlocked."""
        try:
            self.storage.initialize()
            self.crypto.unlock()
            self._unlocked = True
        except Exception as exc:
            self._unlocked = False
            raise VaultError(f"Failed to unlock vault: {exc}") from exc

    def lock(self) -> None:
        """Clear active cryptographic state from memory and mark the vault locked."""
        try:
            self.crypto.lock()
        finally:
            self._unlocked = False

    def list_entries(self) -> list[dict[str, Any]]:
        """Return all stored entries with encrypted password blobs intact."""
        self._require_unlocked()
        try:
            return self.storage.list_entries()
        except Exception as exc:
            raise VaultError(f"Failed to list vault entries: {exc}") from exc

    def add_entry(
        self,
        website: str,
        username: str,
        password: str,
        entry_id: str | None = None,
        updated_at: str | None = None,
    ) -> dict[str, Any]:
        """Validate inputs, encrypt the password via VaultCrypto, and store the entry."""
        self._require_unlocked()

        clean_website = self._normalize_required_text(website, "Website")
        clean_username = self._normalize_required_text(username, "Username")
        if not isinstance(password, str) or not password:
            raise ValueError("Password cannot be empty.")

        record_id = self._normalize_entry_id(entry_id) or secrets.token_hex(6)
        stamp = self._normalize_date(updated_at)

        try:
            encrypted_blob = self.crypto.encrypt(password)
            self.storage.insert_entry(
                entry_id=record_id,
                website=clean_website,
                username=clean_username,
                encrypted_password=encrypted_blob,
                updated_at=stamp,
            )
        except ValueError:
            raise
        except Exception as exc:
            raise VaultError(f"Failed to add entry '{clean_website}': {exc}") from exc

        return {
            "id": record_id,
            "website": clean_website,
            "username": clean_username,
            "password": bytes(encrypted_blob),
            "updated": stamp,
        }

    def update_entry(
        self,
        entry_id: str,
        website: str,
        username: str,
        password: str,
        updated_at: str | None = None,
    ) -> bool:
        """Validate inputs, re-encrypt the password, and update an existing entry."""
        self._require_unlocked()

        clean_id = self._normalize_entry_id(entry_id)
        if not clean_id:
            raise ValueError("Entry ID is required for updates.")

        clean_website = self._normalize_required_text(website, "Website")
        clean_username = self._normalize_required_text(username, "Username")
        if not isinstance(password, str) or not password:
            raise ValueError("Password cannot be empty.")

        stamp = self._normalize_date(updated_at)

        try:
            encrypted_blob = self.crypto.encrypt(password)
            return self.storage.update_entry(
                entry_id=clean_id,
                website=clean_website,
                username=clean_username,
                encrypted_password=encrypted_blob,
                updated_at=stamp,
            )
        except ValueError:
            raise
        except Exception as exc:
            raise VaultError(f"Failed to update entry '{clean_id}': {exc}") from exc

    def delete_entries(self, items: list[dict[str, Any] | str] | tuple[dict[str, Any] | str, ...]) -> int:
        """Delete entries given entry dictionaries or ID strings; returns deleted count."""
        self._require_unlocked()

        if not items:
            return 0

        ids: list[str] = []
        seen: set[str] = set()

        for item in items:
            candidate: str | None = None
            if isinstance(item, str):
                candidate = item.strip()
            elif isinstance(item, dict):
                raw_id = item.get("id")
                if isinstance(raw_id, str):
                    candidate = raw_id.strip()

            if candidate and candidate not in seen:
                seen.add(candidate)
                ids.append(candidate)

        if not ids:
            return 0

        try:
            return self.storage.delete_entries(ids)
        except Exception as exc:
            raise VaultError(f"Failed to delete vault entries: {exc}") from exc

    def get_decrypted_password(self, entry: dict[str, Any] | bytes | bytearray | memoryview) -> str:
        """Decrypt and return the plaintext password for a single entry dict or encrypted blob."""
        self._require_unlocked()

        if isinstance(entry, dict):
            blob = entry.get("password")
        else:
            blob = entry

        if not isinstance(blob, (bytes, bytearray, memoryview)) or len(blob) == 0:
            raise ValueError("Missing or invalid encrypted password data.")

        try:
            return self.crypto.decrypt(bytes(blob))
        except ValueError:
            raise
        except Exception as exc:
            raise VaultError(f"Failed to decrypt password: {exc}") from exc

    @staticmethod
    def _normalize_required_text(value: str, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} cannot be empty.")
        return value.strip()

    @staticmethod
    def _normalize_entry_id(entry_id: str | None) -> str | None:
        if entry_id is None:
            return None
        if not isinstance(entry_id, str):
            raise ValueError("Entry ID must be a string.")
        cleaned = entry_id.strip()
        return cleaned or None

    @staticmethod
    def _normalize_date(updated_at: str | None) -> str:
        if updated_at is None:
            return date.today().isoformat()
        if not isinstance(updated_at, str) or not updated_at.strip():
            raise ValueError("Updated date cannot be blank.")
        cleaned = updated_at.strip()
        # Validate ISO YYYY-MM-DD format so bad timestamps don't slip in silently
        date.fromisoformat(cleaned)
        return cleaned