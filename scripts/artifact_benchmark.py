"""Run artifact-generation benchmark: DeepSeek V4 Flash B0/B4 + Qwen3-VL visual judge."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import server  # noqa: E402
import visual_judge  # noqa: E402

API = "http://127.0.0.1:4173"
TASKS_FILE = ROOT / "artifact_tasks.json"
RESULTS_FILE = ROOT / "reports" / "artifact_benchmark" / "results.json"
MODEL = "deepseek-ai/DeepSeek-V4-Flash"


def opener():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def api_call(path: str, method: str = "GET", payload: dict | None = None, timeout: int = 60):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with opener().open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def load_results() -> list[dict]:
    if RESULTS_FILE.exists():
        try:
            return json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def save_results(results: list[dict]) -> None:
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_FILE.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


def key_of(task_id: str, baseline: str) -> str:
    return f"{task_id}:{baseline}"


def run_one(task: dict, baseline: str, key: str, timeout: int = 3600) -> dict:
    payload = {
        "problem": task["problem"],
        "baseline": baseline,
        "agent_count": 5,
        "capabilities": ([] if baseline == "B0" else
                         ["vote", "debate", "reflect", "memory", "judge", "redistribute"]),
        "base_url": "https://api.siliconflow.cn/v1",
        "model": MODEL,
        "api_key": os.getenv("SF_KEY") or os.getenv("SILICONFLOW_API_KEY") or "",
        "timeout": 900,
        "enable_thinking": False,
        "max_input_tokens": 32768,
        "max_output_tokens": 8192,
        "artifact_type": "html",
    }
    created = api_call("/api/runs", "POST", payload)
    run_id = created["run_id"]
    print(f"[{time.strftime('%H:%M:%S')}] {key} created {run_id}", flush=True)
    deadline = time.time() + timeout
    last_status = ""
    while time.time() < deadline:
        time.sleep(10)
        try:
            run = api_call("/api/runs/" + run_id)
        except Exception as exc:  # noqa: BLE001
            print(f"[{time.strftime('%H:%M:%S')}] {key} poll error: {exc}", flush=True)
            continue
        status = run.get("status")
        if status != last_status:
            print(f"[{time.strftime('%H:%M:%S')}] {key} status={status}", flush=True)
            last_status = status
        if status in ("completed", "failed"):
            break
    else:
        return {"task_id": task["id"], "task_title": task["title"], "baseline": baseline,
                "run_id": run_id, "status": "timeout", "error": f"超过 {timeout}s 未完成"}
    return {"task_id": task["id"], "task_title": task["title"], "baseline": baseline,
            "run_id": run_id, "status": run.get("status"), "error": run.get("error"),
            "usage": run.get("usage"), "duration_seconds": run.get("duration_seconds"),
            "result": run.get("result")}


def enrich(record: dict, task: dict) -> dict:
    result = record.pop("result", None) or {}
    evaluation = result.get("evaluation") or {}
    artifact = result.get("artifact_report") or evaluation.get("artifact") or {}
    record["technical_score"] = artifact.get("technical_score", artifact.get("score"))
    record["gate_passed"] = bool(artifact.get("gate_passed", artifact.get("success")))
    record["animated"] = bool(artifact.get("animated"))
    record["console_errors"] = len(artifact.get("console_errors") or [])
    record["html_size"] = artifact.get("html_size")
    html_text = server.extract_html_document(str(result.get("final_answer") or ""))
    if record["status"] == "completed" and html_text:
        try:
            print(f"[{time.strftime('%H:%M:%S')}] {record['task_id']}:{record['baseline']} Qwen3-VL scoring...", flush=True)
            visual = visual_judge.score_html(html_text, task["visual_rubric"])
            record["vlm"] = visual
            record["vlm_total"] = visual.get("total")
            record["vlm_summary"] = visual.get("summary", "")
        except Exception as exc:  # noqa: BLE001
            record["vlm"] = {"available": False, "error": str(exc), "total": None}
            record["vlm_total"] = None
            record["vlm_summary"] = ""
    else:
        record["vlm_total"] = None
        record["vlm_summary"] = ""
    if record["vlm_total"] is None:
        record["final_Q"] = None
    elif record["gate_passed"]:
        record["final_Q"] = record["vlm_total"]
    else:
        record["final_Q"] = min(record["vlm_total"], 5)
    return record


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", default="", help="逗号分隔任务 ID，默认全部")
    parser.add_argument("--baselines", default="B0,B4")
    args = parser.parse_args()
    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))["tasks"]
    wanted = {x.strip() for x in args.tasks.split(",") if x.strip()}
    if wanted:
        tasks = [t for t in tasks if t["id"] in wanted]
    baselines = [x.strip() for x in args.baselines.split(",") if x.strip()]
    if not os.getenv("SF_KEY") and not os.getenv("SILICONFLOW_API_KEY"):
        sys.exit("缺少 SF_KEY / SILICONFLOW_API_KEY 环境变量")
    results = load_results()
    done = {key_of(r["task_id"], r["baseline"]) for r in results if r.get("status") in ("completed", "failed")}
    for task in tasks:
        for baseline in baselines:
            key = key_of(task["id"], baseline)
            if key in done:
                print(f"[skip] {key} 已有结果", flush=True)
                continue
            try:
                record = run_one(task, baseline, key)
                record = enrich(record, task)
            except Exception as exc:  # noqa: BLE001
                record = {"task_id": task["id"], "task_title": task["title"], "baseline": baseline,
                          "status": "failed", "error": str(exc), "final_Q": None}
            results.append(record)
            save_results(results)
            print(f"[{time.strftime('%H:%M:%S')}] {key} finished status={record.get('status')} "
                  f"final_Q={record.get('final_Q')}", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
