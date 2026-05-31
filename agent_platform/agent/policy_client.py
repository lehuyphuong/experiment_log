import os
import httpx
from loguru import logger
from observability.telemetry import audit, POLICY_CHECKS, POLICY_ENFORCED
import psycopg2
from datetime import datetime

OPA_URL = (
    f"http://{os.getenv('OPA_HOST','localhost')}:"
    f"{os.getenv('OPA_PORT','8181')}"
    f"/v1/data/agent/policy/allow"
)

DB_DSN = (
    f"postgresql://{os.getenv('POSTGRES_USER','agent')}:"
    f"{os.getenv('POSTGRES_PASSWORD','agentpass')}@"
    f"{os.getenv('POSTGRES_HOST','localhost')}:"
    f"{os.getenv('POSTGRES_PORT','5432')}/"
    f"{os.getenv('POSTGRES_DB','agentdb')}"
)

def check_policy(task_id: str, tool_name: str,
                 context: dict) -> tuple[bool, str]:
    """
    Ask OPA whether this tool call is permitted.
    Returns (allowed: bool, reason: str).
    """
    payload = {
        "input": {
            "tool": tool_name,
            "task_id": task_id,
            **context
        }
    }
    POLICY_CHECKS.labels(tool_name=tool_name).inc()

    try:
        resp = httpx.post(OPA_URL, json=payload, timeout=5.0)
        resp.raise_for_status()
        allowed = resp.json().get("result", False)
    except Exception as e:
        logger.warning(f"OPA unreachable: {e} — defaulting to deny")
        allowed = False

    reason = "allowed" if allowed else "policy_denied"
    if not allowed:
        POLICY_ENFORCED.labels(tool_name=tool_name).inc()

    # Write to audit log in PostgreSQL
    _write_audit(task_id, "policy_check", tool_name, allowed, payload)

    audit(
        task_id=task_id,
        event_type="policy_check",
        tool=tool_name,
        allowed=allowed,
        reason=reason
    )
    return allowed, reason


def _write_audit(task_id, event_type, tool_name, allowed, payload):
    try:
        conn = psycopg2.connect(DB_DSN)
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO audit_log
               (task_id, event_type, tool_name, allowed, payload)
               VALUES (%s, %s, %s, %s, %s)""",
            (task_id, event_type, tool_name, allowed,
             str(payload))
        )
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error(f"Audit DB write failed: {e}")
