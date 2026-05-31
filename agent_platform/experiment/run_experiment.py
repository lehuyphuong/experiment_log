"""
Experiment runner — runs all tasks through the platform
and saves raw results to results/raw_results.json
"""
import json
import sys
import os
import time
from pathlib import Path
from loguru import logger
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.runtime import run_agent_task
from agent.checkpointer import count_checkpoints
from observability.telemetry import setup_metrics

def load_tasks(path: str = "experiment/tasks.json") -> list:
    with open(path) as f:
        return json.load(f)

def run_experiment(tasks: list,
                   n_repeats: int = 3,
                   output_path: str = "results/raw_results.json"):
    """
    Run all tasks and collect raw metric values.
    n_repeats: how many times each task is repeated
               for consistency score (V/R)
    """
    os.makedirs("results", exist_ok=True)
    all_results = []

    logger.info(f"Starting experiment: {len(tasks)} tasks, "
                f"{n_repeats} repeats each")

    for task in tasks:
        task_id = task["task_id"]
        logger.info(f"Running task {task_id}: {task['input'][:60]}...")

        # Primary run
        result = run_agent_task(task)

        # Consistency runs
        consistency_outputs = [result.get("success")]
        for i in range(n_repeats - 1):
            r = run_agent_task({
                **task,
                "task_id": f"{task_id}_r{i+1}"
            })
            consistency_outputs.append(r.get("success"))

        # Measure consistency: how many runs agree with first
        consistent = sum(
            1 for o in consistency_outputs
            if o == consistency_outputs[0]
        )
        result["consistency_runs"]    = n_repeats
        result["consistency_matches"] = consistent
        result["checkpoints_saved"]   = count_checkpoints(task_id)

        all_results.append(result)
        logger.info(
            f"  Task {task_id}: success={result['success']} "
            f"tool={result['tool_called']} "
            f"correct={result['tool_correct']}"
        )
        time.sleep(0.5)

    with open(output_path, "w") as f:
        json.dump(all_results, f, indent=2, default=str)

    logger.info(f"Results saved to {output_path}")
    return all_results


if __name__ == "__main__":
    setup_metrics(port=8888)
    tasks = load_tasks()
    results = run_experiment(tasks, n_repeats=3)
    logger.info(f"Experiment complete. {len(results)} tasks run.")
