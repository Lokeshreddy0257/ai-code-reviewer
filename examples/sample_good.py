"""Sample Python file demonstrating clean, well-written code."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class Config:
    """Application configuration loaded from environment variables."""

    db_host: str = field(default_factory=lambda: os.environ["DB_HOST"])
    db_user: str = field(default_factory=lambda: os.environ["DB_USER"])
    db_pass: str = field(default_factory=lambda: os.environ["DB_PASS"])
    secret_key: str = field(default_factory=lambda: os.environ["SECRET_KEY"])

    @classmethod
    def from_env(cls) -> Config:
        """Load config from environment, raising clear errors for missing vars."""
        return cls()


def hash_password(password: str) -> str:
    """Hash a password using SHA-256 with a random salt."""
    salt = secrets.token_hex(16)
    digest = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return f"{salt}:{digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against its stored hash."""
    salt, digest = stored_hash.split(":", 1)
    return secrets.compare_digest(
        hashlib.sha256(f"{salt}{password}".encode()).hexdigest(),
        digest,
    )


def divide(a: float, b: float) -> float:
    """Divide a by b, raising ValueError on zero divisor."""
    if b == 0:
        raise ValueError("Division by zero is not allowed")
    return a / b


def remove_negatives(items: list[int]) -> list[int]:
    """Return a new list with negative values removed."""
    return [item for item in items if item >= 0]


def read_config(path: str | Path = "config.json") -> Optional[dict]:
    """Read JSON config from disk. Returns None and logs on failure."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        logger.warning("Config file not found: %s", path)
        return None
    except json.JSONDecodeError as exc:
        logger.error("Invalid JSON in config %s: %s", path, exc)
        return None


class DataProcessor:
    """Process and deduplicate numeric data."""

    def __init__(self) -> None:
        self._seen: set[float] = set()
        self._data: list[float] = []

    def add(self, item: float) -> None:
        """Add an item, ignoring duplicates."""
        if item not in self._seen:
            self._seen.add(item)
            self._data.append(item)

    def get_stats(self) -> dict:
        """Return basic statistics. Returns zeros on empty data."""
        if not self._data:
            return {"total": 0, "avg": 0.0, "count": 0}
        total = sum(self._data)
        return {"total": total, "avg": total / len(self._data), "count": len(self._data)}
