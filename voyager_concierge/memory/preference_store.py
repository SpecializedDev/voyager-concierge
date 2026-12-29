"""SQLite store for traveler preferences, ranked by vector similarity.

Embeddings are hashed bags of words: deterministic and offline, but they match shared words
rather than meaning. Swap ``embed`` for an embedding model to get semantic search.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import closing, contextmanager
from functools import lru_cache
from pathlib import Path

import structlog

from voyager_concierge.config.settings import get_settings
from voyager_concierge.observability.pii_redactor import redact_for_storage
from voyager_concierge.schemas.travel import TravelerPreferenceRecord

logger = structlog.get_logger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_EMBEDDING_DIM = 256

_SCHEMA = """
CREATE TABLE IF NOT EXISTS preferences (
    preference_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    category TEXT NOT NULL,
    preference_text TEXT NOT NULL COLLATE NOCASE,
    embedding_json TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, category, preference_text)
)
"""


def embed(text: str) -> list[float]:
    """Return an L2-normalized hashed bag-of-words vector."""
    vector = [0.0] * _EMBEDDING_DIM
    for token in _TOKEN_RE.findall(text.lower()):
        digest = hashlib.sha256(token.encode()).digest()
        bucket = int.from_bytes(digest[:4], "big") % _EMBEDDING_DIM
        vector[bucket] += 1.0 if digest[4] % 2 == 0 else -1.0
    norm = math.hypot(*vector) or 1.0
    return [value / norm for value in vector]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Return the similarity of two normalized vectors, clamped to 0..1."""
    return max(0.0, min(1.0, math.sumprod(a, b)))


class PreferenceStore:
    """Persists and searches traveler preferences."""

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(_SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a connection, commit on success, and always close it."""
        with closing(sqlite3.connect(self._db_path)) as conn, conn:
            yield conn

    def save_preference(self, *, user_id: str, category: str, preference_text: str) -> None:
        """Scrub PII and store a preference, ignoring exact duplicates."""
        text = redact_for_storage(preference_text).strip()
        embedding = json.dumps(embed(f"{category} {text}"))
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO preferences "
                "(preference_id, user_id, category, preference_text, embedding_json) "
                "VALUES (?, ?, ?, ?, ?)",
                (f"pref-{uuid.uuid4().hex[:10]}", user_id, category, text, embedding),
            )
        logger.info("memory.preference.saved", user_id=user_id, category=category)

    def search_preferences(
        self, *, user_id: str, query: str, top_k: int = 5
    ) -> list[TravelerPreferenceRecord]:
        """Return one user's preferences, most similar to the query first."""
        query_vector = embed(query)
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT preference_id, category, preference_text, embedding_json "
                "FROM preferences WHERE user_id = ?",
                (user_id,),
            ).fetchall()
        records = [
            TravelerPreferenceRecord(
                preference_id=preference_id,
                user_id=user_id,
                category=category,
                preference_text=text,
                similarity_score=round(cosine_similarity(query_vector, json.loads(vector)), 4),
            )
            for preference_id, category, text, vector in rows
        ]
        return sorted(records, key=lambda r: r.similarity_score, reverse=True)[:top_k]


@lru_cache(maxsize=1)
def get_preference_store() -> PreferenceStore:
    """Return the shared preference store."""
    return PreferenceStore(get_settings().preferences_db_path)
