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
        launch_app(auth_status=message, vault=vault)
    except VaultError as exc:
        print(f"Vault error: {exc}")
    finally:
        vault.lock()


if __name__ == "__main__":
    main()