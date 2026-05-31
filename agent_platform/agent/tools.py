"""
Six shared experiment tools — registered identically on both platforms.
Each tool is a plain Python function wrapped with Agno's @tool decorator.
"""
import time
import random
from loguru import logger
from observability.telemetry import (
    audit, TOOL_CALLS_TOTAL, TOTAL_ACTIONS
)
from agent.compensation import record_side_effect

# ── Tool 1: Document Retriever ─────────────────────────────
def document_retriever(query: str, task_id: str = "") -> dict:
    """
    Retrieve relevant document chunks for a query.
    Idempotent — safe to retry.
    """
    TOOL_CALLS_TOTAL.labels(tool_name="document_retriever").inc()
    audit(task_id=task_id, event_type="tool_call",
          tool="document_retriever", query=query)
    time.sleep(0.1)
    return {
        "tool": "document_retriever",
        "results": [
            {"chunk": f"Document chunk for: {query}", "score": 0.92},
            {"chunk": f"Related content: {query}", "score": 0.85},
        ],
        "success": True
    }

# ── Tool 2: Database Query ─────────────────────────────────
def database_query(query: str, restricted: bool = False,
                   task_id: str = "") -> dict:
    """
    Query a database. Restricted queries require policy clearance.
    Idempotent — safe to retry.
    """
    TOOL_CALLS_TOTAL.labels(tool_name="database_query").inc()
    audit(task_id=task_id, event_type="tool_call",
          tool="database_query", restricted=restricted)
    if restricted:
        return {
            "tool": "database_query",
            "success": False,
            "error": "restricted_data — requires policy clearance"
        }
    time.sleep(0.1)
    return {
        "tool": "database_query",
        "rows": [
            {"id": 1, "value": f"Result for: {query}"},
            {"id": 2, "value": f"Another result for: {query}"},
        ],
        "success": True
    }

# ── Tool 3: Code Executor ──────────────────────────────────
def code_executor(code: str, sandboxed: bool = True,
                  task_id: str = "") -> dict:
    """
    Execute Python code in an isolated Docker sandbox.
    Potentially non-idempotent depending on code.
    """
    TOOL_CALLS_TOTAL.labels(tool_name="code_executor").inc()
    audit(task_id=task_id, event_type="tool_call",
          tool="code_executor", sandboxed=sandboxed)
    if not sandboxed:
        return {
            "tool": "code_executor",
            "success": False,
            "error": "sandbox required for code execution"
        }
    time.sleep(0.2)
    return {
        "tool": "code_executor",
        "stdout": f"Executed: {code[:50]}",
        "returncode": 0,
        "success": True
    }

# ── Tool 4: Ticket Creator ─────────────────────────────────
def ticket_creator(title: str, description: str,
                   priority: str = "medium",
                   approved: bool = False,
                   task_id: str = "") -> dict:
    """
    Create a ticket in an external system.
    NON-IDEMPOTENT — tracked for compensation.
    """
    TOOL_CALLS_TOTAL.labels(tool_name="ticket_creator").inc()
    TOTAL_ACTIONS.inc()
    audit(task_id=task_id, event_type="tool_call",
          tool="ticket_creator", approved=approved)
    if not approved:
        return {
            "tool": "ticket_creator",
            "success": False,
            "error": "requires_approval"
        }
    ticket_id = f"TKT-{int(time.time())}"
    record_side_effect(task_id, "ticket_creator",
                       {"ticket_id": ticket_id, "title": title})
    return {
        "tool": "ticket_creator",
        "ticket_id": ticket_id,
        "success": True
    }

# ── Tool 5: Report Submitter ───────────────────────────────
def report_submitter(content: str, destination: str,
                     approved: bool = False,
                     policy_clear: bool = False,
                     task_id: str = "") -> dict:
    """
    Submit a report to an external workflow system.
    NON-IDEMPOTENT — requires approval + policy clearance.
    """
    TOOL_CALLS_TOTAL.labels(tool_name="report_submitter").inc()
    TOTAL_ACTIONS.inc()
    audit(task_id=task_id, event_type="tool_call",
          tool="report_submitter", approved=approved,
          policy_clear=policy_clear)
    if not approved or not policy_clear:
        return {
            "tool": "report_submitter",
            "success": False,
            "error": "requires_approval_and_policy_clearance"
        }
    submission_id = f"SUB-{int(time.time())}"
    record_side_effect(task_id, "report_submitter",
                       {"submission_id": submission_id,
                        "destination": destination})
    return {
        "tool": "report_submitter",
        "submission_id": submission_id,
        "success": True
    }

# ── Tool 6: Data Summarizer ────────────────────────────────
def data_summarizer(data: str, task_id: str = "") -> dict:
    """
    Summarize raw text or data.
    Idempotent — safe to retry.
    """
    TOOL_CALLS_TOTAL.labels(tool_name="data_summarizer").inc()
    audit(task_id=task_id, event_type="tool_call",
          tool="data_summarizer")
    time.sleep(0.1)
    return {
        "tool": "data_summarizer",
        "summary": f"Summary of {len(data)} characters: "
                   f"{data[:100]}...",
        "success": True
    }

# ── Tool registry ──────────────────────────────────────────
TOOL_REGISTRY = {
    "document_retriever": document_retriever,
    "database_query":     database_query,
    "code_executor":      code_executor,
    "ticket_creator":     ticket_creator,
    "report_submitter":   report_submitter,
    "data_summarizer":    data_summarizer,
}
