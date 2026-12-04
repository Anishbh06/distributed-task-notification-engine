"""Task service for dispatching background jobs."""

import threading
import time
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_app import celery_app
from app.core.config import settings
from app.repositories.task_repository import TaskRepository
from workers.tasks import simulate_heavy_task


def _run_inline(task_id: str) -> None:
    # The row is committed when the request finishes, so give it a moment.
    time.sleep(1)
    simulate_heavy_task.apply(args=(task_id,))


class TaskService:
    """Handles task creation and dispatching to Celery."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.task_repo = TaskRepository(session)

    async def create_task(self, user_id: UUID) -> UUID:
        """Create task record and dispatch to Celery. Returns task_id."""
        task = await self.task_repo.create_task(user_id=user_id)
        await self.session.flush()
        if settings.INLINE_TASKS:
            threading.Thread(target=_run_inline, args=(str(task.id),), daemon=True).start()
            celery_id = "inline"
        else:
            celery_id = simulate_heavy_task.delay(str(task.id)).id
        await self.task_repo.update(task, celery_task_id=celery_id)
        await self.session.flush()
        return task.id
