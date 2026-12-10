from __future__ import annotations

import secrets
import string
from dataclasses import dataclass

LOWERCASE: str = string.ascii_lowercase
UPPERCASE: str = string.ascii_uppercase
DIGITS: str = string.digits
SYMBOLS: str = "!@#$%^&*()-_=+"


@dataclass(frozen=True)
class GeneratorConfig:
    length: int = 16
    use_uppercase: bool = True
    use_lowercase: bool = True
    use_digits: bool = True
    use_symbols: bool = True


def has_selected_character_set(config: GeneratorConfig) -> bool:
    """Return True if at least one character set option is enabled."""
    return any(
        (
            config.use_uppercase,
            config.use_lowercase,
            config.use_digits,
            config.use_symbols,
        )
    )


def build_character_pools(config: GeneratorConfig) -> list[str]:
    """Build non-empty character pools for enabled options; raise if none selected."""
    pools: list[str] = []
    if config.use_uppercase:
        pools.append(UPPERCASE)
    if config.use_lowercase:
        pools.append(LOWERCASE)
    if config.use_digits:
        pools.append(DIGITS)
    if config.use_symbols:
        pools.append(SYMBOLS)

    if not pools:
        raise ValueError("Select at least one character option before generating a password.")

    return pools


def generate_password(config: GeneratorConfig | None = None) -> str:
    """Generate a password using CSPRNG with at least one char per selected pool."""
    cfg = config if config is not None else GeneratorConfig()

    if cfg.length < 1:
        raise ValueError("Password length must be at least 1 character.")

    pools = build_character_pools(cfg)
    if cfg.length < len(pools):
        raise ValueError(
            f"Password length ({cfg.length}) must be at least {len(pools)} "
            "to include every selected character type."
        )

    combined_pool = "".join(pools)

    chars: list[str] = [secrets.choice(pool) for pool in pools]

    for _ in range(cfg.length - len(chars)):
        chars.append(secrets.choice(combined_pool))

    for i in range(len(chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]

    return "".join(chars)