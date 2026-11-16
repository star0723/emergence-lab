"""Round-matched comparison: B0 vs B4 vs BAll.

Generates HTML artifacts with equal total generation calls and writes a
multi-task comparison page.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import server  # noqa: E402
import visual_judge  # noqa: E402

TASKS_FILE = ROOT / "artifact_tasks.json"
OUTDIR = ROOT / "reports" / "round_compare"
API_URL = "https://api.siliconflow.cn/v1/chat/completions"
MODEL = os.getenv("ROUND_MODEL", "deepseek-ai/DeepSeek-V4-Flash")
TOTAL_CALLS = int(os.getenv("ROUND_CALLS", "20"))
MAX_HTML_TOKENS = int(os.getenv("ROUND_HTML_TOKENS", "8192"))
MAX_MSG_TOKENS = int(os.getenv("ROUND_MSG_TOKENS", "600"))
ROUND_TIMEOUT = int(os.getenv("ROUND_TIMEOUT", "120"))
ROUND_RETRIES = int(os.getenv("ROUND_RETRIES", "2"))
DOCTYPE = "<" + chr(33) + "DOCTYPE html>"


def api_key() -> str:
    return (os.getenv("SILICONFLOW_API_KEY") or os.getenv("SF_KEY")
            or os.getenv("OPENAI_API_KEY") or "")


class LLM:
    def __init__(self) -> None:
        self.key = api_key()
        if not self.key:
            raise RuntimeError("缺少 SILICONFLOW_API_KEY / SF_KEY / OPENAI_API_KEY")
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.lock = threading.Lock()
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.records = []

    def chat(self, system: str, user: str, max_tokens: int, agent: str,
             seed: int | None = None, temperature: float | None = None) -> str:
        payload = {
            "model": MODEL,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.4 if temperature is None else temperature,
            "max_tokens": max_tokens,
            "enable_thinking": False,
            "stream": False,
        }
        if seed is not None:
            payload["seed"] = seed
        req = urllib.request.Request(
            API_URL,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + self.key},
            method="POST",
        )
        last_error = ""
        for attempt in range(ROUND_RETRIES):
            print(f"[LLM:{agent}] attempt {attempt + 1}/{ROUND_RETRIES}", flush=True)
            try:
                with self.opener.open(req, timeout=ROUND_TIMEOUT) as resp:
                    data = json.loads(resp.read().decode())
                message = data["choices"][0]["message"]
                content = str(message.get("content") or "").strip()
                usage = data.get("usage") or {}
                with self.lock:
                    self.calls += 1
                    self.prompt_tokens += int(usage.get("prompt_tokens") or 0)
                    self.completion_tokens += int(usage.get("completion_tokens") or 0)
                    self.records.append({
                        "agent": agent,
                        "max_tokens": max_tokens,
                        "content": content,
                        "usage": usage,
                        "finish_reason": data["choices"][0].get("finish_reason"),
                    })
                print(f"[LLM:{agent}] ok prompt={usage.get('prompt_tokens')} completion={usage.get('completion_tokens')}", flush=True)
                return content
            except urllib.error.HTTPError as exc:
                last_error = f"HTTP {exc.code}: {exc.read().decode('utf-8', errors='replace')[:300]}"
            except Exception as exc:  # noqa: BLE001
                last_error = f"{type(exc).__name__}: {exc}"
            time.sleep(4 * (attempt + 1))
        raise RuntimeError(f"模型调用失败：{last_error}")


def usage_totals(llm: "LLM") -> dict:
    prompt = 0
    completion = 0
    total = 0
    for record in llm.records:
        usage = record.get("usage") or {}
        prompt += int(usage.get("prompt_tokens") or 0)
        completion += int(usage.get("completion_tokens") or 0)
        total += int(usage.get("total_tokens") or 0)
    if total == 0:
        total = prompt + completion
    return {"calls": len(llm.records), "prompt_tokens": prompt,
            "completion_tokens": completion, "total_tokens": total}


def html_complete(html: str) -> bool:
    text = (html or "").strip().lower()
    if not text.endswith("</html>"):
        return False
    for tag in ("svg", "script"):
        if text.count("<" + tag) != text.count("</" + tag + ">"):
            return False
    return True


def repair_if_incomplete(task: dict, llm: "LLM", artifact: str, condition: str) -> str:
    if html_complete(artifact):
        return artifact
    print(f"[{condition}] artifact incomplete, requesting repair", flush=True)
    prompt = (
        task_contract(task)
        + "\n\n上一次输出未完整闭合或被截断。当前内容：\n" + artifact[:20000]
        + "\n\n请补全缺失部分并输出完整 HTML，保持已有内容，只输出 HTML。"
    )
    try:
        out = llm.chat("你是 HTML 修复 Agent，只输出完整 HTML。", prompt, MAX_HTML_TOKENS, f"{condition}:repair")
    except Exception as exc:  # noqa: BLE001
        print(f"[{condition}] repair failed: {exc}", flush=True)
        return artifact
    repaired = extract_html(out)
    if repaired and html_complete(repaired):
        return repaired
    return repaired or artifact


def task_contract(task: dict) -> str:
    return (
        f"任务：{task['problem']}\n\n"
        "交付契约：只输出完整、可独立运行的 HTML 源码；必须包含内联 SVG；"
        "必须使用内联 animate/animateTransform/animateMotion 或 JavaScript 实现循环动画；"
        "不要引用外部资源；不要输出 Markdown 代码块、解释、分析或评审报告。"
        "输出务必紧凑：不要写大段注释，不要重复样式，尽量控制在约 6000 Token 内；"
        "必须在末尾输出 </html>，并闭合所有 svg 和 script 标签。"
    )


def extract_html(text: str) -> str:
    found = server.extract_html_document(text)
    return found


def save_artifact(task_id: str, condition: str, html: str, raw: str) -> Path:
    artdir = OUTDIR / "artifacts"
    artdir.mkdir(parents=True, exist_ok=True)
    (artdir / f"{task_id}_{condition}.html").write_text(html, encoding="utf-8")
    (artdir / f"{task_id}_{condition}.raw.md").write_text(raw, encoding="utf-8")
    return artdir / f"{task_id}_{condition}.html"


def produce_b0(task: dict, llm: LLM) -> dict:
    artifact = ""
    critique = ""
    history = []
    for index in range(TOTAL_CALLS):
        if index == 0:
            prompt = task_contract(task) + "\n\n请给出第一版完整 HTML。"
        elif index % 2 == 1:
            prompt = (
                task_contract(task)
                + "\n\n当前 HTML 版本：\n" + artifact[:12000]
                + "\n\n作为同一个 Agent 的自我批判轮：请列出当前版本最需要改进的 3 个具体问题，"
                  "只输出问题清单，不要输出 HTML。"
            )
        else:
            prompt = (
                task_contract(task)
                + "\n\n当前 HTML 版本：\n" + artifact[:12000]
                + "\n\n自我批判意见：\n" + critique[:2000]
                + "\n\n请根据自我批判意见输出修订后的完整 HTML。"
            )
        if index == TOTAL_CALLS - 1:
            prompt = (
                task_contract(task)
                + "\n\n当前 HTML 版本：\n" + artifact[:12000]
                + "\n\n自我批判意见：\n" + critique[:2000]
                + "\n\n这是最后一次修订：请输出最终完整 HTML。"
            )
        is_final = index == TOTAL_CALLS - 1
        try:
            out = llm.chat("你是单 Agent，独立完成全部任务。", prompt,
                           MAX_HTML_TOKENS if (index % 2 == 0 or is_final) else MAX_MSG_TOKENS, "B0")
        except Exception as exc:  # noqa: BLE001
            print(f"[B0] call {index} failed: {exc}", flush=True)
            out = ""
        history.append(out)
        if index % 2 == 1:
            critique = out
        else:
            html = extract_html(out)
            if html:
                artifact = html
    save_artifact(task["id"], "B0", artifact, "\n\n".join(history))
    return {"condition": "B0", "html": artifact, "calls": list(llm.records)}


def produce_team(task: dict, roles: list[tuple[str, str, str]], condition: str, llm: LLM) -> dict:
    if TOTAL_CALLS % len(roles):
        raise RuntimeError(f"{TOTAL_CALLS} 次调用不能被 {len(roles)} 个 Agent 整除")
    rounds = TOTAL_CALLS // len(roles)
    producer = roles[0]
    critics = roles[1:]
    artifact = ""
    memories: dict[str, list[str]] = {role[1]: [] for role in roles}
    all_outputs: list[str] = []

    def call_critic(role: tuple[str, str, str], round_index: int) -> tuple[tuple[str, str, str], str]:
        role_id, role_name, specialty = role
        memory = "\n".join(memories[role_name][-2:])[:1200]
        if artifact:
            prompt = (
                task_contract(task)
                + f"\n\n你是 {role_name}，职责：{specialty}。"
                + "\n\n当前团队 HTML 草稿：\n" + artifact[:12000]
                + (f"\n\n你上一轮的私有记忆：\n{memory}" if memory else "")
                + "\n\n请只给生产者一条最关键、可执行的修改建议，最多 180 字。"
                  "不要输出 HTML，不要重复其他角色的观点。"
            )
        else:
            prompt = (
                task_contract(task)
                + f"\n\n你是 {role_name}，职责：{specialty}。"
                + "\n\n团队还没有初稿。请从你的职责出发，提出最重要的 2 条设计要求，最多 150 字。"
                  "不要输出 HTML。"
            )
        try:
            out = llm.chat(
                f"你是多 Agent 团队中的{role_name}。只从你的职责出发发言，不读其他 Agent 的私有上下文。",
                prompt,
                MAX_MSG_TOKENS,
                f"{condition}:{role_name}",
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[{condition}:{role_name}] call failed: {exc}", flush=True)
            out = ""
        memories[role_name].append(out)
        all_outputs.append(out)
        return role, out

    for round_index in range(rounds):
        if round_index == 0:
            feedback = []
            with ThreadPoolExecutor(max_workers=min(10, len(critics))) as pool:
                for role, out in pool.map(lambda r: call_critic(r, round_index), critics):
                    feedback.append(f"{role[1]}：{out}")
            prompt = (
                task_contract(task)
                + f"\n\n你是 {producer[1]}，负责把团队意见整合成第一版完整 HTML。"
                + "\n\n团队意见：\n" + "\n".join(feedback)[:6000]
                + "\n\n请输出完整 HTML。"
            )
        else:
            feedback = []
            with ThreadPoolExecutor(max_workers=min(10, len(critics))) as pool:
                for role, out in pool.map(lambda r: call_critic(r, round_index), critics):
                    feedback.append(f"{role[1]}：{out}")
            prompt = (
                task_contract(task)
                + f"\n\n你是 {producer[1]}，负责根据本轮团队消息更新 HTML。"
                + "\n\n当前 HTML：\n" + artifact[:12000]
                + "\n\n本轮收到的显式消息：\n" + "\n".join(feedback)[:6000]
                + "\n\n请只输出修复后的完整 HTML。"
            )
        try:
            out = llm.chat(
                f"你是多 Agent 团队中的{producer[1]}，只处理发给你的消息和当前工件。",
                prompt,
                MAX_HTML_TOKENS,
                f"{condition}:{producer[1]}",
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[{condition}:{producer[1]}] producer call failed: {exc}", flush=True)
            out = ""
        all_outputs.append(out)
        html = extract_html(out)
        if html:
            artifact = html
    save_artifact(task["id"], condition, artifact, "\n\n".join(all_outputs))
    return {"condition": condition, "html": artifact, "calls": list(llm.records), "roles": [r[1] for r in roles]}


def build_pages(task: dict, results: list[dict]) -> None:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))["tasks"]
    cards = []
    for item in tasks:
        available = item["id"] == task["id"]
        link = f'{item["id"]}.html' if available else "#"
        status = "已运行" if available else "待补充"
        cards.append(
            f'<a class="card" href="{link}"><h3>{item["id"]} · {item["title"]}</h3>'
            f'<p>{status}</p></a>'
        )
    index = DOCTYPE + f'''<html><head><meta charset="utf-8"><title>Round Compare</title>
<style>body{{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;background:#0b1220;color:#e5e7eb;margin:0;padding:32px}}
h1{{margin:0 0 8px}}.sub{{color:#94a3b8;margin-bottom:24px}}.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}
.card{{display:block;background:#172033;border:1px solid #2b3a55;border-radius:14px;padding:18px;color:#e5e7eb;text-decoration:none}}
.card:hover{{border-color:#60a5fa}}.card h3{{margin:0 0 8px;font-size:16px}}.card p{{margin:0;color:#94a3b8;font-size:13px}}</style></head>
<body><h1>等轮数多 Agent 对比实验</h1><div class="sub">B0 / B4 / BAll，相同总生成调用次数：{TOTAL_CALLS} 次</div>
<div class="grid">{''.join(cards)}</div></body></html>'''
    (OUTDIR / "index.html").write_text(index, encoding="utf-8")

    panels = []
    labels = {"B0": "B0 · 单 Agent", "B4": "B4 · 5 Agent 动态协作", "BAll": "BAll · 10 Agent 全员协作"}
    for r in results:
        q = r.get("visual", {}).get("total")
        tech = r.get("technical", {}).get("technical_score")
        panels.append(
            f'<div class="pane"><div class="head"><b>{labels.get(r["condition"], r["condition"])}</b>'
            f'<span>调用 {r.get("generation_calls", "?")} · 技术分 {tech if tech is not None else "—"} · Qwen3-VL {q if q is not None else "—"}</span></div>'
            f'<iframe src="artifacts/{task["id"]}_{r["condition"]}.html"></iframe></div>'
        )
    compare = DOCTYPE + f'''<html><head><meta charset="utf-8"><title>{task["id"]} 三方对比</title>
<style>html,body{{margin:0;height:100%;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;background:#0f172a;color:#e5e7eb}}
.top{{padding:12px 18px;background:#111827;border-bottom:1px solid #334155;display:flex;justify-content:space-between}}
.top a{{color:#7dd3fc;text-decoration:none;margin-right:14px}}.wrap{{display:grid;grid-template-columns:1fr 1fr 1fr;height:calc(100% - 52px);gap:2px;background:#334155}}
.pane{{display:flex;flex-direction:column;min-width:0;background:#0f172a}}.head{{padding:10px 12px;background:#1e293b;border-bottom:1px solid #334155;font-size:13px}}
.head span{{display:block;color:#94a3b8;font-size:11px;margin-top:2px}}iframe{{flex:1;width:100%;border:0;background:#fff}}</style></head>
<body><div class="top"><div><a href="index.html">返回题目列表</a><b>{task["id"]} · {task["title"]}</b></div><div>相同总调用：{TOTAL_CALLS} 次</div></div>
<div class="wrap">{''.join(panels)}</div></body></html>'''
    (OUTDIR / f'{task["id"]}.html').write_text(compare, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", default="V-01")
    args = parser.parse_args()
    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))["tasks"]
    task = next((t for t in tasks if t["id"] == args.task), None)
    if task is None:
        raise SystemExit(f"任务不存在: {args.task}")
    llm0, llm4, llm_all = LLM(), LLM(), LLM()
    print(f"[B0] start calls={TOTAL_CALLS}", flush=True)
    r0 = produce_b0(task, llm0)
    print(f"[B4] start calls={TOTAL_CALLS}", flush=True)
    r4 = produce_team(task, server.ROLES[:5], "B4", llm4)
    print(f"[BAll] start calls={TOTAL_CALLS}", flush=True)
    rall = produce_team(task, server.ROLES[:10], "BAll", llm_all)
    results = []
    for r, llm in ((r0, llm0), (r4, llm4), (rall, llm_all)):
        html = r["html"]
        tech = server.validate_html_artifact(html) if html else {"available": False, "technical_score": 0}
        visual = visual_judge.score_html(html, task["visual_rubric"]) if html else {"available": False, "total": None}
        results.append({
            "task_id": task["id"],
            "condition": r["condition"],
            "generation_calls": llm.calls,
            "prompt_tokens": llm.prompt_tokens,
            "completion_tokens": llm.completion_tokens,
            "html_size": len(html),
            "technical": tech,
            "visual": visual,
            "roles": r.get("roles"),
        })
        print(f"[{r['condition']}] done html={len(html)} tech={tech.get('technical_score')} vlm={visual.get('total')}", flush=True)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    build_pages(task, results)
    print("PAGES DONE", flush=True)


if __name__ == "__main__":
    main()
