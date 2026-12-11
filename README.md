# HoudiniLock

Best password manager.

A local-first Windows desktop password generator and encrypted vault protected by **Windows Hello**, **Windows DPAPI**, and **AES-GCM**.

## Download
Visit **[HoudiniLock](https://houdinilock.vercel.app/)** 

## Features
- **Windows Hello Authentication:** Prompts for biometric or Windows PIN verification before unlocking the vault.
- **Layered Encryption:** Vault entries are encrypted at rest with **AES-256-GCM** in SQLite (`%LOCALAPPDATA%\HoudiniLock\vault.db`), with the master key wrapped via **Windows DPAPI** (`%LOCALAPPDATA%\HoudiniLock\vault.key.bin`).
- **Cryptographic Password Generator:** Uses Python's `secrets` module with configurable length (8–64), character sets, and guaranteed inclusion of every selected character type.
- **Safe Clipboard Handling:** Copies passwords on demand and automatically clears the clipboard after 20 seconds if the copied secret has not been overwritten.
- **Auto-Lock on Exit:** Locks the vault and clears unlocked key state cleanly when closing the app.

## Requirements
- Windows 10 / 11 with Windows Hello configured (PIN or biometrics)