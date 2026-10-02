"""Run equal-call comparison for all artifact tasks and build the comparison pages."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import round_compare as rc  # noqa: E402
import server  # noqa: E402

TASKS_FILE = ROOT / "artifact_tasks.json"
OUT = ROOT / "reports" / "round_compare"
RESULTS_FILE = OUT / "results.json"
CALLS_DIR = OUT / "calls"
DOCTYPE = "<" + chr(33) + "DOCTYPE html>"
CONDITIONS = ["B0", "B4", "BAll"]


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


def run_condition(task: dict, condition: str, llm: rc.LLM) -> dict:
    if condition == "B0":
        produced = rc.produce_b0(task, llm)
        roles = ["通用 Agent"]
    elif condition == "B4":
        produced = rc.produce_team(task, server.ROLES[:5], "B4", llm)
        roles = produced.get("roles", [])
    elif condition == "BAll":
        produced = rc.produce_team(task, server.ROLES[:10], "BAll", llm)
        roles = produced.get("roles", [])
    else:
        raise ValueError(condition)
    html = produced.get("html") or ""
    html = rc.repair_if_incomplete(task, llm, html, condition)
    if html:
        (rc.OUTDIR / "artifacts" / f"{task['id']}_{condition}.html").write_text(html, encoding="utf-8")
    technical = server.validate_html_artifact(html) if html else {"available": False, "technical_score": 0, "gate_passed": False}
    totals = rc.usage_totals(llm)
    calls = list(llm.records)
    CALLS_DIR.mkdir(parents=True, exist_ok=True)
    (CALLS_DIR / f"{task['id']}_{condition}.json").write_text(json.dumps(calls, ensure_ascii=False, indent=2), encoding="utf-8")
    record = {
        "task_id": task["id"],
        "task_title": task["title"],
        "condition": condition,
        "generation_calls": totals["calls"],
        "expected_calls": rc.TOTAL_CALLS,
        "failed_calls": max(0, rc.TOTAL_CALLS - totals["calls"]),
        "prompt_tokens": totals["prompt_tokens"],
        "completion_tokens": totals["completion_tokens"],
        "total_tokens": totals["total_tokens"],
        "html_size": len(html),
        "complete": rc.html_complete(html),
        "technical": technical,
        "manual_score": None,
        "roles": roles,
        "completed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    return record


def build_pages(results: list[dict]) -> None:
    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))["tasks"]
    artifacts = OUT / "artifacts"
    by_key = {(r["task_id"], r["condition"]): r for r in results}

    def available(task_id: str) -> bool:
        return all((artifacts / f"{task_id}_{cond}.html").exists() for cond in CONDITIONS)

    cards = []
    for task in tasks:
        ok = available(task["id"])
        link = f'{task["id"]}.html' if ok else "#"
        status = "已运行" if ok else "待补充"
        cards.append(f'<a class="card" href="{link}"><h3>{task["id"]} · {task["title"]}</h3><p>{status}</p></a>')
    index = DOCTYPE + f'''<html><head><meta charset="utf-8"><title>Round Compare</title>
<style>body{{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;background:#0b1220;color:#e5e7eb;margin:0;padding:32px}}
h1{{margin:0 0 8px}}.sub{{color:#94a3b8;margin-bottom:24px}}.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}
.card{{display:block;background:#172033;border:1px solid #2b3a55;border-radius:14px;padding:18px;color:#e5e7eb;text-decoration:none}}
.card:hover{{border-color:#60a5fa}}.card h3{{margin:0 0 8px;font-size:16px}}.card p{{margin:0;color:#94a3b8;font-size:13px}}</style></head>
<body><h1>等 Token / 等轮数多 Agent 对比实验</h1><div class="sub">模型：DeepSeek V4 Flash · 每条件 20 次生成调用 · 人工评分（不用视觉模型）</div>
<div class="grid">{''.join(cards)}</div></body></html>'''
    (OUT / "index.html").write_text(index, encoding="utf-8")

    labels = {"B0": "B0 · 单 Agent", "B4": "B4 · 5 Agent", "BAll": "BAll · 10 Agent"}
    for task in tasks:
        if not available(task["id"]):
            continue
        panels = []
        for cond in CONDITIONS:
            r = by_key.get((task["id"], cond)) or {}
            q = r.get("manual_score")
            token = r.get("total_tokens")
            calls = r.get("generation_calls")
            gate = "通过" if (r.get("technical") or {}).get("gate_passed") else "未通过"
            meta = f'调用 {calls} · Token {token} · 门禁 {gate} · 人工 {q if q is not None else "待评"}'
            panels.append(
                f'<div class="pane"><div class="head"><b>{labels[cond]}</b><span>{meta}</span></div>'
                f'<iframe src="artifacts/{task["id"]}_{cond}.html"></iframe></div>'
            )
        compare = DOCTYPE + f'''<html><head><meta charset="utf-8"><title>{task["id"]} 三方对比</title>
<style>html,body{{margin:0;height:100%;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;background:#0f172a;color:#e5e7eb}}
.top{{padding:12px 18px;background:#111827;border-bottom:1px solid #334155;display:flex;justify-content:space-between}}
.top a{{color:#7dd3fc;text-decoration:none;margin-right:14px}}.wrap{{display:grid;grid-template-columns:1fr 1fr 1fr;height:calc(100% - 52px);gap:2px;background:#334155}}
.pane{{display:flex;flex-direction:column;min-width:0;background:#0f172a}}.head{{padding:10px 12px;background:#1e293b;border-bottom:1px solid #334155;font-size:13px}}
.head span{{display:block;color:#94a3b8;font-size:11px;margin-top:2px}}iframe{{flex:1;width:100%;border:0;background:#fff}}</style></head>
<body><div class="top"><div><a href="index.html">返回题目列表</a><b>{task["id"]} · {task["title"]}</b></div><div>每条件 20 次生成调用</div></div>
<div class="wrap">{''.join(panels)}</div></body></html>'''
        (OUT / f'{task["id"]}.html').write_text(compare, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))["tasks"]
    if args.force and OUT.exists() and OUT.is_dir():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    results = load_results()
    existing = {
        (r["task_id"], r["condition"]) for r in results
        if r.get("generation_calls") == r.get("expected_calls") and r.get("complete")
    }
    artifacts = OUT / "artifacts"
    for task in tasks:
        print(f"=== {task['id']} {task['title']} ===", flush=True)
        for condition in CONDITIONS:
            key = (task["id"], condition)
            if (not args.force) and key in existing and (artifacts / f"{task['id']}_{condition}.html").exists():
                print(f"[{task['id']} {condition}] skip existing", flush=True)
                continue
            print(f"[{task['id']} {condition}] start", flush=True)
            llm = rc.LLM()
            record = run_condition(task, condition, llm)
            results = [r for r in results if (r.get("task_id"), r.get("condition")) != key]
            results.append(record)
            save_results(results)
            build_pages(results)
            print(f"[{task['id']} {condition}] done calls={record['generation_calls']} "
                  f"tokens={record['total_tokens']} complete={record.get('complete')} "
                  f"tech={record['technical'].get('technical_score')}", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
