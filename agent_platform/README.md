# Open-Source Agentic AI Platform
## Deployment Guide

### Prerequisites
- Docker Desktop installed and running
- Python 3.11+
- Ollama installed (https://ollama.com)
- 16GB RAM recommended

---

## Step 1 — Install Ollama and pull Mistral

```bash
# Install Ollama (macOS/Linux)
curl -fsSL https://ollama.com/install.sh | sh

# Pull Mistral model
ollama pull mistral

# Verify Ollama is running
curl http://localhost:11434/api/tags
```

---

## Step 2 — Start all infrastructure services

```bash
cd agent_platform
docker compose up -d

# Verify all services are healthy
docker compose ps
```

Expected services:
| Service | Port | Purpose |
|---|---|---|
| PostgreSQL | 5432 | Checkpoints, audit log, side effects |
| Redis | 6379 | Session store |
| ChromaDB | 8000 | Episodic memory |
| OPA | 8181 | Policy enforcement |
| LiteLLM | 4000 | LLM gateway → Ollama/Mistral |
| Jaeger UI | 16686 | Distributed traces |
| Prometheus | 9090 | Metrics |
| Grafana | 3000 | Dashboard (admin/admin) |

---

## Step 3 — Install Python dependencies

```bash
pip install -r requirements.txt
```

---

## Step 4 — Verify connectivity

```bash
python scripts/health_check.py
```

Expected output:
```
✓ PostgreSQL: connected
✓ Redis: connected
✓ ChromaDB: connected
✓ OPA: connected
✓ LiteLLM: connected
✓ Ollama/Mistral: connected
✓ Jaeger: connected
✓ All services healthy
```

---

## Step 5 — Run the experiment

```bash
python experiment/run_experiment.py
```

This will:
1. Load tasks from `experiment/tasks.json`
2. Run each task through the full platform
3. Save raw results to `results/raw_results.json`

---

## Step 6 — Compute scores

```bash
python experiment/compute_scores.py
```

This will:
1. Load `results/raw_results.json`
2. Apply all 6 formulas from Section X
3. Save scores to `results/scores.json`
4. Print a summary table

---

## Observability dashboards

- **Jaeger traces**: http://localhost:16686
- **Grafana metrics**: http://localhost:3000 (admin/admin)
- **Prometheus**: http://localhost:9090

---

## Notes on manual metrics

Two metrics require manual measurement after the experiment:

**D (mean debug time)**
- After the experiment, introduce a deliberate failure in one task
- Measure how long it takes to find the root cause in Jaeger
- Fill in `D` in `compute_scores.py` before running it

**Ms, Tm (component replacement)**
- Attempt to swap ChromaDB for another vector DB
- Record whether it succeeded (Ms) and how long it took (Tm)
- Fill in `Ms` and `Tm` in `compute_scores.py`
