-- Checkpoint table for LangGraph-style WAL
CREATE TABLE IF NOT EXISTS checkpoints (
    thread_id    TEXT NOT NULL,
    step         INTEGER NOT NULL,
    state_json   JSONB NOT NULL,
    created_at   TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY  (thread_id, step)
);

-- Audit log table
CREATE TABLE IF NOT EXISTS audit_log (
    id           SERIAL PRIMARY KEY,
    task_id      TEXT NOT NULL,
    event_type   TEXT NOT NULL,
    tool_name    TEXT,
    allowed      BOOLEAN,
    payload      JSONB,
    created_at   TIMESTAMPTZ DEFAULT NOW()
);

-- Side effects table for compensation manager
CREATE TABLE IF NOT EXISTS side_effects (
    id              SERIAL PRIMARY KEY,
    task_id         TEXT NOT NULL,
    action_type     TEXT NOT NULL,
    action_payload  JSONB NOT NULL,
    compensated     BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- HITL approvals table
CREATE TABLE IF NOT EXISTS approvals (
    id           SERIAL PRIMARY KEY,
    task_id      TEXT NOT NULL,
    tool_name    TEXT NOT NULL,
    status       TEXT DEFAULT 'pending',
    requested_at TIMESTAMPTZ DEFAULT NOW(),
    resolved_at  TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_checkpoints_thread ON checkpoints(thread_id);
CREATE INDEX IF NOT EXISTS idx_audit_task ON audit_log(task_id);
CREATE INDEX IF NOT EXISTS idx_side_effects_task ON side_effects(task_id);
CREATE INDEX IF NOT EXISTS idx_approvals_task ON approvals(task_id);
