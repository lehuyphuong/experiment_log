import os
import json
import psycopg2
from loguru import logger
from observability.telemetry import audit, DUPLICATE_ACTIONS, TOTAL_ACTIONS

DB_DSN = (
    f"postgresql://{os.getenv('POSTGRES_USER','agent')}:"
    f"{os.getenv('POSTGRES_PASSWORD','agentpass')}@"
    f"{os.getenv('POSTGRES_HOST','localhost')}:"
    f"{os.getenv('POSTGRES_PORT','5432')}/"
    f"{os.getenv('POSTGRES_DB','agentdb')}"
)

# Non-idempotent tools that must be tracked
NON_IDEMPOTENT_TOOLS = {"ticket_creator", "report_submitter"}

def record_side_effect(task_id: str, action_type: str,
                       payload: dict):
    """Record a non-idempotent action before execution."""
    if action_type not in NON_IDEMPOTENT_TOOLS:
        return
    TOTAL_ACTIONS.inc()
    try:
        conn = psycopg2.connect(DB_DSN)
        cur = conn.cursor()
        # Check for duplicate
        cur.execute(
            """SELECT COUNT(*) FROM side_effects
               WHERE task_id=%s AND action_type=%s
               AND compensated=FALSE""",
            (task_id, action_type)
        )
        existing = cur.fetchone()[0]
        if existing > 0:
            DUPLICATE_ACTIONS.inc()
            logger.warning(
                f"Duplicate non-idempotent action detected: "
                f"{action_type} for task {task_id}"
            )
            audit(task_id=task_id, event_type="duplicate_action",
                  action_type=action_type)

        cur.execute(
            """INSERT INTO side_effects
               (task_id, action_type, action_payload)
               VALUES (%s, %s, %s)""",
            (task_id, action_type, json.dumps(payload))
        )
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error(f"Side effect record failed: {e}")


def compensate(task_id: str):
    """
    Execute compensation for all uncompensated side effects.
    Called when a task fails after non-idempotent actions.
    """
    try:
        conn = psycopg2.connect(DB_DSN)
        cur = conn.cursor()
        cur.execute(
            """SELECT id, action_type, action_payload
               FROM side_effects
               WHERE task_id=%s AND compensated=FALSE
               ORDER BY id DESC""",
            (task_id,)
        )
        rows = cur.fetchall()
        for row_id, action_type, payload in rows:
            _run_compensation(task_id, action_type,
                              json.loads(payload))
            cur.execute(
                "UPDATE side_effects SET compensated=TRUE WHERE id=%s",
                (row_id,)
            )
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error(f"Compensation failed: {e}")


def _run_compensation(task_id: str, action_type: str,
                      payload: dict):
    """Compensation logic per action type."""
    logger.info(
        f"Compensating {action_type} for task {task_id}: {payload}"
    )
    audit(task_id=task_id, event_type="compensation",
          action_type=action_type, payload=payload)
    if action_type == "ticket_creator":
        ticket_id = payload.get("ticket_id")
        if ticket_id:
            logger.info(f"Would cancel ticket {ticket_id}")
    elif action_type == "report_submitter":
        submission_id = payload.get("submission_id")
        if submission_id:
            logger.info(
                f"Would retract submission {submission_id}")
