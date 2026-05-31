#!/bin/bash
# setup_native.sh — installs and starts all services natively
# Run as root on Vast.ai GPU instance
set -e

echo "=== Step 1: System packages ==="
apt update -qq
apt install -y postgresql postgresql-contrib redis-server \
    curl wget tar python3-pip python3-venv libpq-dev \
    build-essential git 2>/dev/null

echo "=== Step 2: PostgreSQL ==="
# Start PostgreSQL using pg_ctlcluster (works without systemd)
pg_ctlcluster 16 main start 2>/dev/null || \
pg_ctlcluster 14 main start 2>/dev/null || true

# Wait for postgres
sleep 3

# Create user and database
sudo -u postgres psql -c "CREATE USER agent WITH PASSWORD 'agentpass';" 2>/dev/null || true
sudo -u postgres psql -c "CREATE DATABASE agentdb OWNER agent;" 2>/dev/null || true

# Run init.sql
sudo -u postgres psql -d agentdb -f /workspace/agent_platform/docker/init.sql
echo "✓ PostgreSQL ready"

echo "=== Step 3: Redis ==="
redis-server --daemonize yes \
    --logfile /tmp/redis.log \
    --bind 0.0.0.0 \
    --port 6379
sleep 2
redis-cli ping && echo "✓ Redis ready"

echo "=== Step 4: ChromaDB ==="
pip install chromadb --quiet --break-system-packages
nohup chroma run --host 0.0.0.0 --port 8000 \
    > /tmp/chroma.log 2>&1 &
sleep 5
echo "✓ ChromaDB started (port 8000)"

echo "=== Step 5: Open Policy Agent ==="
OPA_VERSION="v0.65.0"
OPA_BIN="/usr/local/bin/opa"
if [ ! -f "$OPA_BIN" ]; then
    wget -q -O "$OPA_BIN" \
      "https://github.com/open-policy-agent/opa/releases/download/${OPA_VERSION}/opa_linux_amd64_static"
    chmod +x "$OPA_BIN"
fi
nohup opa run --server \
    --addr 0.0.0.0:8181 \
    --log-level info \
    /workspace/agent_platform/policies/ \
    > /tmp/opa.log 2>&1 &
sleep 3
curl -s http://localhost:8181/health | grep -q "true" && \
    echo "✓ OPA ready" || echo "⚠ OPA may still be starting"

echo "=== Step 6: Jaeger ==="
JAEGER_VERSION="1.57.0"
JAEGER_DIR="/opt/jaeger"
if [ ! -f "$JAEGER_DIR/jaeger-all-in-one" ]; then
    mkdir -p "$JAEGER_DIR"
    wget -q -O /tmp/jaeger.tar.gz \
      "https://github.com/jaegertracing/jaeger/releases/download/v${JAEGER_VERSION}/jaeger-${JAEGER_VERSION}-linux-amd64.tar.gz"
    tar -xzf /tmp/jaeger.tar.gz -C "$JAEGER_DIR" --strip-components=1
fi
nohup "$JAEGER_DIR/jaeger-all-in-one" \
    --collector.otlp.enabled=true \
    > /tmp/jaeger.log 2>&1 &
sleep 3
echo "✓ Jaeger started (UI: port 16686)"

echo "=== Step 7: Prometheus ==="
PROM_VERSION="2.52.0"
PROM_DIR="/opt/prometheus"
if [ ! -f "$PROM_DIR/prometheus" ]; then
    mkdir -p "$PROM_DIR"
    wget -q -O /tmp/prom.tar.gz \
      "https://github.com/prometheus/prometheus/releases/download/v${PROM_VERSION}/prometheus-${PROM_VERSION}.linux-amd64.tar.gz"
    tar -xzf /tmp/prom.tar.gz -C "$PROM_DIR" --strip-components=1
fi
nohup "$PROM_DIR/prometheus" \
    --config.file=/workspace/agent_platform/observability/prometheus.yml \
    --storage.tsdb.retention.time=7d \
    --web.listen-address=0.0.0.0:9090 \
    > /tmp/prometheus.log 2>&1 &
sleep 3
echo "✓ Prometheus started (port 9090)"

echo "=== Step 8: LiteLLM ==="
pip install litellm --quiet --break-system-packages
nohup litellm \
    --config /workspace/agent_platform/gateway/litellm_config.yaml \
    --port 4000 \
    > /tmp/litellm.log 2>&1 &
sleep 5
echo "✓ LiteLLM started (port 4000)"

echo "=== Step 9: Ollama + Mistral ==="
if ! command -v ollama &> /dev/null; then
    curl -fsSL https://ollama.com/install.sh | sh
fi
# Start Ollama server
nohup ollama serve > /tmp/ollama.log 2>&1 &
sleep 5
# Pull Mistral
ollama pull mistral
echo "✓ Ollama + Mistral ready"

echo "=== Step 10: Python dependencies ==="
cd /workspace/agent_platform
pip install -r requirements.txt --quiet --break-system-packages
echo "✓ Python packages installed"

echo ""
echo "========================================"
echo "All services started. Running health check..."
echo "========================================"
python3 scripts/health_check.py
