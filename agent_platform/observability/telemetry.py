import os
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from prometheus_client import Counter, Histogram, Gauge, start_http_server
from loguru import logger
import sys

# ── Loguru setup ──────────────────────────────────────────
logger.remove()
logger.add(
    sys.stdout,
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
    level="INFO",
    serialize=False
)
logger.add(
    "results/audit.jsonl",
    format="{message}",
    level="INFO",
    filter=lambda r: r["extra"].get("audit", False),
    serialize=True
)

def audit(task_id: str, event_type: str, **kwargs):
    logger.bind(audit=True).info(
        "",
        task_id=task_id,
        event_type=event_type,
        **kwargs
    )

# ── OpenTelemetry setup ───────────────────────────────────
def setup_tracer() -> trace.Tracer:
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT",
                         "http://localhost:4318")
    resource = Resource.create({
        "service.name": os.getenv("OTEL_SERVICE_NAME", "agent-platform"),
        "platform": "open_source_agno"
    })
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=f"{endpoint}/v1/traces")
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    return trace.get_tracer("agent.platform")

tracer = setup_tracer()

# ── Prometheus metrics ────────────────────────────────────
def setup_metrics(port: int = 8888):
    start_http_server(port)
    logger.info(f"Prometheus metrics server started on :{port}")

TASK_TOTAL         = Counter("agent_tasks_total",
                             "Total tasks attempted")
TASK_SUCCESS       = Counter("agent_tasks_success",
                             "Tasks completed successfully")
TOOL_CALLS_TOTAL   = Counter("agent_tool_calls_total",
                             "Total tool calls", ["tool_name"])
TOOL_CALLS_CORRECT = Counter("agent_tool_calls_correct",
                             "Correct tool selections", ["tool_name"])
POLICY_CHECKS      = Counter("agent_policy_checks_total",
                             "Policy checks triggered", ["tool_name"])
POLICY_ENFORCED    = Counter("agent_policy_enforced_total",
                             "Policy checks enforced (blocked)", ["tool_name"])
AUDIT_EVENTS       = Counter("agent_audit_events_total",
                             "Audit events logged")
APPROVAL_REQUIRED  = Counter("agent_approvals_required_total",
                             "Workflows requiring approval")
APPROVAL_ROUTED    = Counter("agent_approvals_routed_total",
                             "Approvals correctly routed")
DUPLICATE_ACTIONS  = Counter("agent_duplicate_actions_total",
                             "Non-idempotent actions duplicated")
TOTAL_ACTIONS      = Counter("agent_total_actions_total",
                             "Total non-idempotent actions")
CHECKPOINTS_TOTAL  = Gauge("agent_checkpoints_total",
                           "Total execution steps checkpointed")
TASK_DURATION      = Histogram("agent_task_duration_seconds",
                               "Task execution duration")
