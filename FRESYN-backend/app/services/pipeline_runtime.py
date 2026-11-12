"""One in-process executor per store, with PostgreSQL process ownership."""

from concurrent.futures import ThreadPoolExecutor
import logging
from threading import RLock

from sqlalchemy import text

from app.services.pipeline import execute_run, fail, recover_interrupted
from app.services.errors import OwnershipLost

logger = logging.getLogger(__name__)


class PipelineRuntime:
    def __init__(self, engine, store_id):
        self.engine, self.store_id = engine, store_id
        self.owner = None
        self.executor = None
        self._owner_lock = RLock()
        self._lost = False

    def start(self):
        self.owner = self.engine.connect()
        try:
            # Session lock: another API process must not fail this live process's runs.
            locked = self.owner.execute(text("SELECT pg_try_advisory_lock(:key)"), {"key": -self.store_id}).scalar_one()
            self.owner.commit()
            if not locked:
                raise RuntimeError("Another backend process already owns this store; use one worker")
            recover_interrupted(self.engine, self.store_id)
            self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="fresyn-pipeline")
        except Exception:
            self.close()
            raise
        return self

    def ensure_owner(self):
        # SQLAlchemy Connection is not thread-safe. Never reconnect/reacquire:
        # another process may already have recovered this process's runs.
        with self._owner_lock:
            try:
                if self._lost or self.owner is None or self.owner.closed or self.owner.invalidated:
                    raise OwnershipLost()
                key = -self.store_id
                locked = self.owner.execute(text("""SELECT EXISTS (
                    SELECT 1 FROM pg_locks WHERE locktype = 'advisory'
                    AND pid = pg_backend_pid() AND classid = :high AND objid = :low
                    AND objsubid = 1 AND granted)"""),
                    {"high": (key >> 32) & 0xffffffff, "low": key & 0xffffffff}).scalar_one()
                self.owner.commit()
                if not locked:
                    raise OwnershipLost()
            except Exception:
                self._lost = True
                raise OwnershipLost("Store ownership lost; restart the backend") from None

    def _execute(self, run_id):
        execute_run(self.engine, self.store_id, run_id, check_owner=self.ensure_owner)

    def submit(self, run_id):
        try:
            if self.executor is None:
                raise RuntimeError("Pipeline executor is not running")
            self.ensure_owner()
            return self.executor.submit(self._execute, run_id)
        except OwnershipLost:
            # Leave unfinished runs to the next owner's startup recovery.
            logger.error("Could not schedule pipeline: ownership lost")
            return None
        except Exception as error:
            logger.error("Could not schedule pipeline: %s", type(error).__name__)
            try:
                fail(self.engine, self.store_id, run_id, "scheduling_failed")
            except Exception as failure:
                logger.error("Could not record scheduling failure: %s", type(failure).__name__)
            return None

    def close(self):
        try:
            if self.executor is not None:
                self.executor.shutdown(wait=True)
                self.executor = None
        finally:
            if self.owner is not None:
                try:
                    with self._owner_lock:
                        if not self._lost and not self.owner.closed and not self.owner.invalidated:
                            try:
                                self.owner.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": -self.store_id})
                                self.owner.commit()
                            except Exception:
                                self.owner.invalidate()
                        else:
                            self.owner.invalidate()
                finally:
                    self.owner.close()
                    self.owner = None
