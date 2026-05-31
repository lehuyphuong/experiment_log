"""
Health check — verifies all platform services are reachable
before running the experiment.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from dotenv import load_dotenv
load_dotenv()

import httpx
import redis
import psycopg2
import chromadb

def check(name: str, fn):
    try:
        fn()
        print(f"✓ {name}: connected")
        return True
    except Exception as e:
        print(f"✗ {name}: FAILED — {e}")
        return False

results = []

results.append(check("PostgreSQL", lambda: psycopg2.connect(
    f"postgresql://{os.getenv('POSTGRES_USER','agent')}:"
    f"{os.getenv('POSTGRES_PASSWORD','agentpass')}@"
    f"{os.getenv('POSTGRES_HOST','localhost')}:"
    f"{os.getenv('POSTGRES_PORT','5432')}/"
    f"{os.getenv('POSTGRES_DB','agentdb')}"
)))

results.append(check("Redis", lambda: redis.Redis(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=int(os.getenv("REDIS_PORT", 6379))
).ping()))

results.append(check("ChromaDB", lambda: chromadb.HttpClient(
    host=os.getenv("CHROMA_HOST", "localhost"),
    port=int(os.getenv("CHROMA_PORT", 8000))
).heartbeat()))

results.append(check("OPA", lambda: httpx.get(
    f"http://{os.getenv('OPA_HOST','localhost')}:"
    f"{os.getenv('OPA_PORT','8181')}/health",
    timeout=5.0
).raise_for_status()))

results.append(check("LiteLLM", lambda: httpx.get(
    f"{os.getenv('LITELLM_BASE_URL','http://localhost:4000')}/health",
    timeout=10.0
).raise_for_status()))

results.append(check("Ollama", lambda: httpx.get(
    f"{os.getenv('OLLAMA_BASE_URL','http://localhost:11434')}/api/tags",
    timeout=10.0
).raise_for_status()))

results.append(check("Jaeger", lambda: httpx.get(
    "http://localhost:16686/", timeout=5.0
).raise_for_status()))

print()
if all(results):
    print("✓ All services healthy — ready to run experiment")
else:
    failed = results.count(False)
    print(f"✗ {failed} service(s) failed — fix before running")
    sys.exit(1)
