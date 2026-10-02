"""Step 2: fixed-token-budget comparison for B0 / B4 / BAll."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import round_compare as rc  # noqa: E402
import server  # noqa: E402

TASKS_FILE = ROOT / "artifact_tasks.json"
OUT = ROOT / "reports" / "token_compare"
rc.OUTDIR = OUT
RESULTS_FILE = OUT / "results.json"
CALLS_DIR = OUT / "calls"
TOKEN_BUDGET = int(os.getenv("TOKEN_BUDGET", "100000"))
MAX_CALLS = int(os.getenv("TOKEN_MAX_CALLS", "80"))
DOCTYPE = "<" + chr(33) + "DOCTYPE html>"
CONDITIONS = ["B0", "B4", "BAll"]


def total_tokens(llm: rc.LLM) -> int:
    return rc.usage_totals(llm)["total_tokens"]


def run_b0(task: dict, llm: rc.LLM) -> dict:
    artifact = ""
    critique = ""
    history: list[str] = []
    index = 0
    while total_tokens(llm) < TOKEN_BUDGET and len(llm.records) < MAX_CALLS:
        if index == 0:
            prompt = rc.task_contract(task) + "\n\n请给出第一版完整 HTML。"
        elif index % 2 == 1:
            prompt = (
                rc.task_contract(task)
                + "\n\n当前 HTML 版本：\n" + artifact[:12000]
                + "\n\n作为同一个 Agent 的自我批判轮：请列出当前版本最需要改进的 3 个问题，"
                  "只输出问题清单，不要输出 HTML。"
            )
        else:
            prompt = (
                rc.task_contract(task)
                + "\n\n当前 HTML 版本：\n" + artifact[:12000]
                + "\n\n自我批判意见：\n" + critique[:2000]
                + "\n\n请输出修订后的完整 HTML。"
            )
        is_html_call = index % 2 == 0
        try:
            out = llm.chat("你是单 Agent，独立完成全部任务。", prompt,
                           rc.MAX_HTML_TOKENS if is_html_call else rc.MAX_MSG_TOKENS, "B0")
        except Exception as exc:  # noqa: BLE001
            print(f"[B0] call {index} failed: {exc}", flush=True)
            out = ""
        history.append(out)
        if is_html_call:
            html = rc.extract_html(out)
            if html:
                artifact = html
        else:
            critique = out
        index += 1
    artifact = rc.repair_if_incomplete(task, llm, artifact, "B0")
    rc.save_artifact(task["id"], "B0", artifact, "\n\n".join(history))
    return {"condition": "B0", "html": artifact, "roles": ["通用 Agent"]}


def run_team(task: dict, roles: list[tuple[str, str, str]], condition: str, llm: rc.LLM) -> dict:
    producer = roles[0]
    critics = roles[1:]
    artifact = ""
    memories: dict[str, list[str]] = {role[1]: [] for role in roles}
    history: list[str] = []

    def call_critic(role: tuple[str, str, str]) -> tuple[tuple[str, str, str], str]:
        role_id, role_name, specialty = role
        memory = "\n".join(memories[role_name][-2:])[:1200]
        if artifact:
            prompt = (
                rc.task_contract(task)
                + f"\n\n你是 {role_name}，职责：{specialty}。"
                + "\n\n当前 HTML：\n" + artifact[:12000]
                + (f"\n\n你的私有记忆：\n{memory}" if memory else "")
                + "\n\n请只给生产者一条最关键、可执行的修改建议，最多 150 字。不要输出 HTML。"
            )
        else:
            prompt = (
                rc.task_contract(task)
                + f"\n\n你是 {role_name}，职责：{specialty}。"
                + "\n\n团队还没有初稿，请从职责出发提出 2 条设计要求，最多 120 字，不要输出 HTML。"
            )
        try:
            out = llm.chat(
                f"你是多 Agent 团队中的{role_name}，只从职责出发发言。",
                prompt,
                rc.MAX_MSG_TOKENS,
                f"{condition}:{role_name}",
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[{condition}:{role_name}] call failed: {exc}", flush=True)
            out = ""
        memories[role_name].append(out)
        history.append(out)
        return role, out

    round_index = 0
    last_round_cost = 0
    while total_tokens(llm) < TOKEN_BUDGET and len(llm.records) < MAX_CALLS:
        current_tokens = total_tokens(llm)
        if round_index > 0 and current_tokens + last_round_cost > TOKEN_BUDGET * 1.08:
            print(f"[{condition}] budget guard stop: current={current_tokens} last_round={last_round_cost}", flush=True)
            break
        round_start_tokens = current_tokens
        feedback: list[str] = []
        with ThreadPoolExecutor(max_workers=min(10, len(critics))) as pool:
            for role, out in pool.map(call_critic, critics):
                feedback.append(f"{role[1]}：{out}")
        if total_tokens(llm) >= TOKEN_BUDGET or len(llm.records) >= MAX_CALLS:
            break
        if round_index == 0:
            prompt = (
                rc.task_contract(task)
                + f"\n\n你是 {producer[1]}，负责整合团队意见并输出第一版完整 HTML。"
                + "\n\n团队意见：\n" + "\n".join(feedback)[:6000]
                + "\n\n请输出完整 HTML。"
            )
        else:
            prompt = (
                rc.task_contract(task)
                + f"\n\n你是 {producer[1]}，负责根据本轮显式消息更新 HTML。"
                + "\n\n当前 HTML：\n" + artifact[:12000]
                + "\n\n本轮消息：\n" + "\n".join(feedback)[:6000]
                + "\n\n请只输出修复后的完整 HTML。"
            )
        try:
            out = llm.chat(
                f"你是多 Agent 团队中的{producer[1]}，只处理发给你的消息和当前工件。",
                prompt,
                rc.MAX_HTML_TOKENS,
                f"{condition}:{producer[1]}",
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[{condition}:{producer[1]}] producer failed: {exc}", flush=True)
            out = ""
        history.append(out)
        html = rc.extract_html(out)
        if html:
            artifact = html
        last_round_cost = total_tokens(llm) - round_start_tokens
        round_index += 1
    artifact = rc.repair_if_incomplete(task, llm, artifact, condition)
    rc.save_artifact(task["id"], condition, artifact, "\n\n".join(history))
    return {"condition": condition, "html": artifact, "roles": [r[1] for r in roles]}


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


def run_condition(task: dict, condition: str) -> dict:
    llm = rc.LLM()
    if condition == "B0":
        produced = run_b0(task, llm)
    elif condition == "B4":
        produced = run_team(task, server.ROLES[:5], "B4", llm)
    elif condition == "BAll":
        produced = run_team(task, server.ROLES[:10], "BAll", llm)
    else:
        raise ValueError(condition)
    html = produced["html"]
    technical = server.validate_html_artifact(html) if html else {"available": False, "gate_passed": False}
    totals = rc.usage_totals(llm)
    CALLS_DIR.mkdir(parents=True, exist_ok=True)
    (CALLS_DIR / f"{task['id']}_{condition}.json").write_text(
        json.dumps(llm.records, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "task_id": task["id"], "task_title": task["title"], "condition": condition,
        "generation_calls": totals["calls"], "total_tokens": totals["total_tokens"],
        "prompt_tokens": totals["prompt_tokens"], "completion_tokens": totals["completion_tokens"],
        "budget": TOKEN_BUDGET, "html_size": len(html), "complete": rc.html_complete(html),
        "technical": technical, "manual_score": None, "roles": produced.get("roles", []),
        "completed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


def build_pages(results: list[dict]) -> None:
    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))["tasks"]
    artifacts = OUT / "artifacts"
    by = {(r["task_id"], r["condition"]): r for r in results}

    def available(tid: str) -> bool:
        return all((artifacts / f"{tid}_{c}.html").exists() for c in CONDITIONS)

    cards = []
    for task in tasks:
        ok = available(task["id"])
        link = f'{task["id"]}.html' if ok else "#"
        cards.append(f'<a class="card" href="{link}"><h3>{task["id"]} · {task["title"]}</h3><p>{"已运行" if ok else "待补充"}</p></a>')
    index = DOCTYPE + f'''<html><head><meta charset="utf-8"><title>Token Compare</title>
<style>body{{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;background:#0b1220;color:#e5e7eb;margin:0;padding:32px}}
h1{{margin:0 0 8px}}.sub{{color:#94a3b8;margin-bottom:24px}}.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}
.card{{display:block;background:#172033;border:1px solid #2b3a55;border-radius:14px;padding:18px;color:#e5e7eb;text-decoration:none}}
.card:hover{{border-color:#60a5fa}}.card h3{{margin:0 0 8px;font-size:16px}}.card p{{margin:0;color:#94a3b8;font-size:13px}}</style></head>
<body><h1>第二步：相同 Token 预算对比</h1><div class="sub">预算：{TOKEN_BUDGET:,} Token / 条件 · 人工评分</div><div class="grid">{''.join(cards)}</div></body></html>'''
    (OUT / "index.html").write_text(index, encoding="utf-8")
    labels = {"B0": "B0 · 单 Agent", "B4": "B4 · 5 Agent", "BAll": "BAll · 10 Agent"}
    for task in tasks:
        if not available(task["id"]):
            continue
        panels = []
        for cond in CONDITIONS:
            r = by.get((task["id"], cond)) or {}
            meta = (f'调用 {r.get("generation_calls")} · Token {r.get("total_tokens")} · '
                    f'目标 {TOKEN_BUDGET:,} · 门禁 {"通过" if (r.get("technical") or {}).get("gate_passed") else "未通过"} · '
                    f'人工 {r.get("manual_score") if r.get("manual_score") is not None else "待评"}')
            panels.append(f'<div class="pane"><div class="head"><b>{labels[cond]}</b><span>{meta}</span></div>'
                          f'<iframe src="artifacts/{task["id"]}_{cond}.html"></iframe></div>')
        compare = DOCTYPE + f'''<html><head><meta charset="utf-8"><title>{task["id"]} 等 Token 对比</title>
<style>html,body{{margin:0;height:100%;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;background:#0f172a;color:#e5e7eb}}
.top{{padding:12px 18px;background:#111827;border-bottom:1px solid #334155;display:flex;justify-content:space-between}}
.top a{{color:#7dd3fc;text-decoration:none;margin-right:14px}}.wrap{{display:grid;grid-template-columns:1fr 1fr 1fr;height:calc(100% - 52px);gap:2px;background:#334155}}
.pane{{display:flex;flex-direction:column;min-width:0;background:#0f172a}}.head{{padding:10px 12px;background:#1e293b;border-bottom:1px solid #334155;font-size:13px}}
.head span{{display:block;color:#94a3b8;font-size:11px;margin-top:2px}}iframe{{flex:1;width:100%;border:0;background:#fff}}</style></head>
<body><div class="top"><div><a href="index.html">返回题目列表</a><b>{task["id"]} · {task["title"]}</b></div><div>相同 Token 预算：{TOKEN_BUDGET:,}</div></div>
<div class="wrap">{''.join(panels)}</div></body></html>'''
        (OUT / f'{task["id"]}.html').write_text(compare, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", default="")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))["tasks"]
    if args.tasks:
        wanted = {x.strip() for x in args.tasks.split(",") if x.strip()}
        tasks = [t for t in tasks if t["id"] in wanted]
    if args.force and OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    results = load_results()
    artifacts = OUT / "artifacts"
    existing = {(r["task_id"], r["condition"]) for r in results if r.get("complete")}
    for task in tasks:
        print(f"=== {task['id']} {task['title']} ===", flush=True)
        for condition in CONDITIONS:
            key = (task["id"], condition)
            if (not args.force) and key in existing and (artifacts / f"{task['id']}_{condition}.html").exists():
                print(f"[{task['id']} {condition}] skip existing", flush=True)
                continue
            print(f"[{task['id']} {condition}] start budget={TOKEN_BUDGET}", flush=True)
            record = run_condition(task, condition)
            results = [r for r in results if (r.get("task_id"), r.get("condition")) != key]
            results.append(record)
            save_results(results)
            build_pages(results)
            print(f"[{task['id']} {condition}] done calls={record['generation_calls']} "
                  f"tokens={record['total_tokens']} complete={record['complete']} "
                  f"tech={record['technical'].get('technical_score')}", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
