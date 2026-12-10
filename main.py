from __future__ import annotations

from auth.hello import authenticate
from core.vault import VaultError, VaultManager
from ui.app import launch_app


def main() -> None:
    success, message = authenticate()
    print(message)

    if not success:
        return

    vault = VaultManager()
    try:
        vault.unlock()
        saved_entries = []
        for entry in vault.list_entries():
            saved_entries.append(
                {
                    "id": entry["id"],
                    "website": entry["website"],
                    "username": entry["username"],
                    "password": vault.get_decrypted_password(entry),
                    "updated": entry["updated"],
                }
            )

        def save_entry(record: dict[str, str]) -> dict[str, str]:
            saved = vault.add_entry(
                website=record["website"],
                username=record["username"],
                password=record["password"],
                entry_id=record["id"],
                updated_at=record["updated"],
            )
            return {
                "id": saved["id"],
                "website": saved["website"],
                "username": saved["username"],
                "password": record["password"],
                "updated": saved["updated"],
            }

        def delete_entries(records: list[dict[str, str]]) -> None:
            vault.delete_entries(records)

        def copy_entry(record: dict[str, str]) -> str:
            entry = next(
                (item for item in vault.list_entries() if item["id"] == record["id"]),
                None,
            )
            if entry is None:
                raise LookupError(f"Vault entry '{record['id']}' no longer exists.")
            return vault.get_decrypted_password(entry)

        launch_app(
            auth_status=message,
            saved_entries=saved_entries,
            on_save=save_entry,
            on_delete=delete_entries,
            on_copy=copy_entry,
        )
    except VaultError as exc:
        print(f"Vault error: {exc}")
    finally:
        vault.lock()


if __name__ == "__main__":
    main()