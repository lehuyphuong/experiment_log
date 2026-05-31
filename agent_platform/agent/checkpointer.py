import os
import json
import psycopg2
from loguru import logger
from observability.telemetry import CHECKPOINTS_TOTAL, audit

DB_DSN = (
    f"postgresql://{os.getenv('POSTGRES_USER','agent')}:"
    f"{os.getenv('POSTGRES_PASSWORD','agentpass')}@"
    f"{os.getenv('POSTGRES_HOST','localhost')}:"
    f"{os.getenv('POSTGRES_PORT','5432')}/"
    f"{os.getenv('POSTGRES_DB','agentdb')}"
)

def save_checkpoint(thread_id: str, step: int, state: dict):
    """Write a checkpoint to PostgreSQL WAL."""
    try:
        conn = psycopg2.connect(DB_DSN)
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO checkpoints (thread_id, step, state_json)
               VALUES (%s, %s, %s)
               ON CONFLICT (thread_id, step)
               DO UPDATE SET state_json = EXCLUDED.state_json""",
            (thread_id, step, json.dumps(state))
        )
        conn.commit()
        cur.close()
        conn.close()
        CHECKPOINTS_TOTAL.inc()
        logger.debug(f"Checkpoint saved: {thread_id} step={step}")
    except Exception as e:
        logger.error(f"Checkpoint save failed: {e}")


def load_checkpoint(thread_id: str) -> tuple[int, dict] | None:
    """Load the latest checkpoint for a thread."""
    try:
        conn = psycopg2.connect(DB_DSN)
        cur = conn.cursor()
        cur.execute(
            """SELECT step, state_json FROM checkpoints
               WHERE thread_id = %s
               ORDER BY step DESC LIMIT 1""",
            (thread_id,)
        )
        row = cur.fetchone()
        cur.close()
        conn.close()
        if row:
            return row[0], json.loads(row[1])
        return None
    except Exception as e:
        logger.error(f"Checkpoint load failed: {e}")
        return None


def count_checkpoints(thread_id: str) -> int:
    """Count total checkpointed steps for a task — feeds S_c metric."""
    try:
        conn = psycopg2.connect(DB_DSN)
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM checkpoints WHERE thread_id = %s",
            (thread_id,)
        )
        count = cur.fetchone()[0]
        cur.close()
        conn.close()
        return count
    except Exception as e:
        logger.error(f"Checkpoint count failed: {e}")
        return 0
