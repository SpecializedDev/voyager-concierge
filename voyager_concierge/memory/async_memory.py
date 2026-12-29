"""Background persistence of traveler preferences, so replies are never delayed."""

from __future__ import annotations

import asyncio
import uuid
from functools import lru_cache

import structlog

from voyager_concierge.memory.preference_store import PreferenceStore, get_preference_store
from voyager_concierge.schemas.travel import TravelerPreferenceInput

logger = structlog.get_logger(__name__)


class AsyncMemoryConsolidator:
    """Saves preferences in background tasks."""

    def __init__(self, store: PreferenceStore) -> None:
        self._store = store
        # The event loop keeps only weak references to tasks, so hold them until they finish.
        self._tasks: set[asyncio.Task[None]] = set()

    def enqueue_preference(self, *, user_id: str, preference: TravelerPreferenceInput) -> str:
        """Start saving a preference and return its job ID. Needs a running event loop."""
        job_id = f"memjob-{uuid.uuid4().hex[:10]}"
        task = asyncio.create_task(self._save(job_id, user_id, preference), name=job_id)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return job_id

    async def _save(self, job_id: str, user_id: str, preference: TravelerPreferenceInput) -> None:
        try:
            await asyncio.to_thread(
                self._store.save_preference,
                user_id=user_id,
                category=preference.category,
                preference_text=preference.preference_text,
            )
        except Exception:
            # Nobody awaits this task, so an unlogged failure would disappear.
            logger.exception("memory.async.failed", job_id=job_id)
        else:
            logger.info("memory.async.completed", job_id=job_id)

    async def flush(self) -> None:
        """Wait for all pending saves."""
        await asyncio.gather(*self._tasks)


@lru_cache(maxsize=1)
def get_memory_consolidator() -> AsyncMemoryConsolidator:
    """Return the shared consolidator."""
    return AsyncMemoryConsolidator(get_preference_store())
