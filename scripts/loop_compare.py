"""Closed-loop 5-Agent condition (B4Loop) for artifact generation."""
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
OUT = ROOT / "reports" / os.getenv("LOOP_OUT_NAME", "token_compare_loop")
rc.OUTDIR = OUT
RESULTS_FILE = OUT / "results.json"
CALLS_DIR = OUT / "calls"
TOKEN_BUDGET = int(os.getenv("TOKEN_BUDGET", "60000"))
MAX_CALLS = int(os.getenv("TOKEN_MAX_CALLS", "80"))
DOCTYPE = "<" + chr(33) + "DOCTYPE html>"

LOOP_ROLES = [
    ("planner", "规划 Agent", "拆解需求，定义验收标准"),
    ("designer", "设计 Agent", "规划 SVG 结构、视觉组成和动画机制"),
    ("builder", "实现 Agent", "根据需求和反馈输出或修订完整 HTML"),
    ("verifier", "验证 Agent", "检查 HTML 完整性、SVG 元素、动画机制和标签闭合"),
    ("judge", "整合裁判 Agent", "评估当前工件，决定是否通过，并给实现 Agent 明确指令"),
]


def total_tokens(llm: rc.LLM) -> int:
    return rc.usage_totals(llm)["total_tokens"]


def role_prompt(role: tuple[str, str, str], artifact: str, memory: str) -> tuple[str, int]:
    role_id, role_name, specialty = role
    if role_id == "planner":
        if artifact:
            text = ("当前 HTML：\n" + artifact[:12000] + "\n\n请检查是否满足原始需求，"
                    "只指出 1 条最关键、可执行的修改建议，最多 120 字。")
        else:
            text = "团队还没有初稿。请提出最重要的 3 条需求和验收标准，最多 150 字。"
    elif role_id == "designer":
        if artifact:
            text = ("当前 HTML：\n" + artifact[:12000] + "\n\n请从 SVG 视觉结构、部件组成和动画设计角度，"
                    "只指出 1 条最关键修改建议，最多 120 字。")
        else:
            text = "请给出 SVG 视觉结构、关键部件和动画机制的初始设计方案，最多 150 字。"
    elif role_id == "verifier":
        if artifact:
            text = ("当前 HTML：\n" + artifact[:12000] + "\n\n请检查：HTML 是否完整闭合、SVG 元素是否齐全、"
                    "是否存在循环动画机制、是否存在明显 JS 或选择器错误。最多列出 3 条具体缺陷，不要输出 HTML。")
        else:
            text = "请给出一个可执行的验收清单：HTML 完整性、SVG 部件、动画机制、标签闭合，最多 120 字。"
    else:
        if artifact:
            text = ("当前 HTML：\n" + artifact[:12000] + "\n\n你是整合裁判。请判断当前版本是否可交付。"
                    "若不可交付，请给实现 Agent 一条最关键的修改指令，并用一句话说明原因。"
                    '只返回 JSON：{"pass":true或false,"instructions":"..."}')
        else:
            text = ("团队还没有初稿。请给实现 Agent 一条第一版整合指令，"
                    '只返回 JSON：{"pass":false,"instructions":"..."}')
    return text, rc.MAX_MSG_TOKENS


def parse_judge(text: str) -> tuple[bool, str]:
    data = server.safe_json(text)
    if data:
        passed = bool(data.get("pass"))
        instructions = str(data.get("instructions") or "")
        return passed, instructions
    return False, text[:500]


def run_loop(task: dict) -> dict:
    llm = rc.LLM()
    artifact = ""
    memories = {role[1]: [] for role in LOOP_ROLES}
    history: list[str] = []
    round_index = 0
    last_round_cost = 0
    while total_tokens(llm) < TOKEN_BUDGET and len(llm.records) < MAX_CALLS:
        current_tokens = total_tokens(llm)
        if round_index > 0 and current_tokens + last_round_cost > TOKEN_BUDGET * 1.08:
            print(f"[B4Loop] budget guard stop current={current_tokens} last_round={last_round_cost}", flush=True)
            break
        round_start_tokens = current_tokens

        def ask(role: tuple[str, str, str]) -> tuple[tuple[str, str, str], str]:
            role_id, role_name, specialty = role
            text, max_tokens = role_prompt(role, artifact, "\n".join(memories[role_name][-2:]))
            try:
                out = llm.chat(
                    f"你是闭环多 Agent 工件团队中的{role_name}，职责：{specialty}。只处理发给你的上下文。",
                    text, max_tokens, f"B4Loop:{role_name}",
                )
            except Exception as exc:  # noqa: BLE001
                print(f"[B4Loop:{role_name}] failed: {exc}", flush=True)
                out = ""
            memories[role_name].append(out)
            history.append(out)
            return role, out

        critic_roles = [r for r in LOOP_ROLES if r[0] != "builder"]
        with ThreadPoolExecutor(max_workers=4) as pool:
            outputs = list(pool.map(ask, critic_roles))
        judge_text = next((out for role, out in outputs if role[0] == "judge"), "")
        passed, instructions = parse_judge(judge_text)
        ignore_pass = os.getenv("LOOP_IGNORE_PASS", "0") == "1"
        if artifact and passed and not ignore_pass:
            print("[B4Loop] judge passed, stop loop", flush=True)
            break
        if artifact and passed and ignore_pass:
            print("[B4Loop] judge passed, but continue because LOOP_IGNORE_PASS=1", flush=True)

        feedback = "\n".join(f"{role[1]}：{out}" for role, out in outputs if out)
        if artifact and passed:
            feedback += "\n【继续优化】裁判已通过，但本轮继续在不破坏现有结构的前提下提升清晰度、动画和细节。"
        if artifact:
            builder_prompt = (
                rc.task_contract(task)
                + "\n\n你是实现 Agent。当前 HTML：\n" + artifact[:12000]
                + "\n\n团队意见：\n" + feedback[:7000]
                + "\n\n请输出修订后的完整 HTML。"
            )
        else:
            builder_prompt = (
                rc.task_contract(task)
                + "\n\n你是实现 Agent。团队意见：\n" + feedback[:7000]
                + "\n\n请输出第一版完整 HTML。"
            )
        try:
            builder_out = llm.chat(
                "你是闭环多 Agent 工件团队中的实现 Agent，只输出完整 HTML。",
                builder_prompt, rc.MAX_HTML_TOKENS, "B4Loop:实现 Agent",
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[B4Loop:builder] failed: {exc}", flush=True)
            builder_out = ""
        history.append(builder_out)
        html = rc.extract_html(builder_out)
        if html:
            artifact = html
        last_round_cost = total_tokens(llm) - round_start_tokens
        round_index += 1
        print(f"[B4Loop] round={round_index} tokens={total_tokens(llm)} calls={len(llm.records)}", flush=True)
    for _ in range(2):
        if rc.html_complete(artifact):
            break
        artifact = rc.repair_if_incomplete(task, llm, artifact, "B4Loop")
    artdir = OUT / "artifacts"
    artdir.mkdir(parents=True, exist_ok=True)
    (artdir / f"{task['id']}_B4Loop.html").write_text(artifact, encoding="utf-8")
    (artdir / f"{task['id']}_B4Loop.raw.md").write_text("\n\n".join(history), encoding="utf-8")
    return {"condition": "B4Loop", "html": artifact, "records": list(llm.records), "usage": rc.usage_totals(llm)}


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


def build_pages(tasks: list[dict], results: list[dict]) -> None:
    source = ROOT / "reports" / "token_compare" / "artifacts"
    dest = OUT / "artifacts"
    dest.mkdir(parents=True, exist_ok=True)
    by = {(r["task_id"], r["condition"]): r for r in results}
    source_results_file = ROOT / "reports" / "token_compare" / "results.json"
    if source_results_file.exists():
        try:
            for r in json.loads(source_results_file.read_text(encoding="utf-8")):
                if r.get("condition") in {"B0", "B4", "BAll"}:
                    by.setdefault((r["task_id"], r["condition"]), r)
        except Exception:
            pass
    for task in tasks:
        for cond in ["B0", "B4", "BAll"]:
            src = source / f"{task['id']}_{cond}.html"
            if src.exists():
                shutil.copy2(src, dest / f"{task['id']}_{cond}.html")
        panels = []
        for cond in ["B0", "B4", "BAll", "B4Loop"]:
            r = by.get((task["id"], cond)) or {}
            meta = (f'调用 {r.get("generation_calls")} · Token {r.get("total_tokens")} · '
                    f'人工 {r.get("manual_score") if r.get("manual_score") is not None else "待评"}')
            panels.append(f'<div class="pane"><div class="head"><b>{cond}</b><span>{meta}</span></div>'
                          f'<iframe src="artifacts/{task["id"]}_{cond}.html"></iframe></div>')
        page = DOCTYPE + f'''<html><head><meta charset="utf-8"><title>{task["id"]} 四条件对比</title>
<style>html,body{{margin:0;height:100%;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;background:#0f172a;color:#e5e7eb}}
.top{{padding:10px 16px;background:#111827;border-bottom:1px solid #334155}}
.top a{{color:#7dd3fc;text-decoration:none;margin-right:12px}}.wrap{{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;height:calc(100% - 46px);gap:2px;background:#334155}}
.pane{{display:flex;flex-direction:column;min-width:0;background:#0f172a}}.head{{padding:8px 10px;background:#1e293b;border-bottom:1px solid #334155;font-size:12px}}
.head span{{display:block;color:#94a3b8;font-size:11px;margin-top:1px}}iframe{{flex:1;width:100%;border:0;background:#fff}}</style></head>
<body><div class="top"><a href="index.html">返回</a><b>{task["id"]} · {task["title"]}</b></div>
<div class="wrap">{''.join(panels)}</div></body></html>'''
        (OUT / f'{task["id"]}.html').write_text(page, encoding="utf-8")
    index = DOCTYPE + f'''<html><head><meta charset="utf-8"><title>B4Loop Comparison</title>
<style>body{{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;background:#0b1220;color:#e5e7eb;margin:0;padding:32px}}
h1{{margin:0 0 8px}}.sub{{color:#94a3b8;margin-bottom:24px}}.grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}}
.card{{display:block;background:#172033;border:1px solid #2b3a55;border-radius:14px;padding:18px;color:#e5e7eb;text-decoration:none}}
.card:hover{{border-color:#60a5fa}}.card h3{{margin:0 0 8px;font-size:16px}}.card p{{margin:0;color:#94a3b8;font-size:13px}}</style></head>
<body><h1>闭环 5-Agent 对比</h1><div class="sub">B0 / B4 / BAll / B4Loop · 目标预算 {TOKEN_BUDGET:,} Token</div><div class="grid">
{''.join(f'<a class="card" href="{t["id"]}.html"><h3>{t["id"]} · {t["title"]}</h3><p>B0 / B4 / BAll / B4Loop</p></a>' for t in tasks)}
</div></body></html>'''
    (OUT / "index.html").write_text(index, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", default="V-01,V-04")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    all_tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))["tasks"]
    wanted = {x.strip() for x in args.tasks.split(",") if x.strip()}
    tasks = [t for t in all_tasks if t["id"] in wanted]
    if args.force and OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    results = load_results()
    existing = {(r["task_id"], r["condition"]) for r in results if r.get("complete")}
    for task in tasks:
        key = (task["id"], "B4Loop")
        if (not args.force) and key in existing and (OUT / "artifacts" / f"{task['id']}_B4Loop.html").exists():
            print(f"[{task['id']} B4Loop] skip existing", flush=True)
            continue
        print(f"[{task['id']} B4Loop] start", flush=True)
        produced = run_loop(task)
        html = produced["html"]
        technical = server.validate_html_artifact(html) if html else {"available": False, "gate_passed": False}
        totals = produced["usage"]
        CALLS_DIR.mkdir(parents=True, exist_ok=True)
        (CALLS_DIR / f"{task['id']}_B4Loop.json").write_text(json.dumps(produced["records"], ensure_ascii=False, indent=2), encoding="utf-8")
        record = {
            "task_id": task["id"], "task_title": task["title"], "condition": "B4Loop",
            "generation_calls": totals["calls"], "total_tokens": totals["total_tokens"],
            "prompt_tokens": totals["prompt_tokens"], "completion_tokens": totals["completion_tokens"],
            "html_size": len(html), "complete": rc.html_complete(html),
            "technical": technical, "manual_score": None,
        }
        results = [r for r in results if (r.get("task_id"), r.get("condition")) != key]
        results.append(record)
        save_results(results)
        build_pages(tasks, results)
        print(f"[{task['id']} B4Loop] done calls={record['generation_calls']} tokens={record['total_tokens']} complete={record['complete']}", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
