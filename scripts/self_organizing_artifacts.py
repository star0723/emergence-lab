"""Fast controlled pilot for complex HTML/SVG artifact tasks.

Conditions
----------
B0      : one agent, self-critique and repair
B4Loop  : five pre-assigned roles, two feedback rounds
SO-Role : five agents first negotiate roles and execution order, then execute

The script deliberately stores all prompts, outputs, role proposals, schedules,
usage, and browser validation reports so that the pilot can be audited later.
The API key is read only from DEEPSEEK_API_KEY and is never written to disk.
"""
from __future__ import annotations

import argparse
import sys
import concurrent.futures
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

PLATFORM_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(PLATFORM_ROOT))
import server

TASKS_FILE = PLATFORM_ROOT / "artifact_tasks.json"
OUT = Path(os.getenv("SO_OUT_DIR", str(PROJECT_ROOT / "实验结果" / "当前实验")))
ARTIFACTS = OUT / "artifacts"
CALLS = OUT / "calls"
EVENTS = OUT / "events"

API_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
API_URL = API_BASE_URL + "/chat/completions"
MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-flash")
REQUEST_TIMEOUT = float(os.getenv("DEEPSEEK_TIMEOUT", "120"))
RETRIES = int(os.getenv("DEEPSEEK_RETRIES", "2"))
TOTAL_CALLS = int(os.getenv("SO_TOTAL_CALLS", "10"))
MAX_HTML_TOKENS = int(os.getenv("SO_HTML_TOKENS", "4800"))
MAX_MSG_TOKENS = int(os.getenv("SO_MSG_TOKENS", "520"))
TOP_CONCURRENCY = int(os.getenv("SO_CONCURRENCY", "4"))

DEFAULT_TASKS = ["V-01", "V-04", "V-05", "V-06"]
DEFAULT_CONDITIONS = ["B0", "B4Loop", "SO-Role"]

FIXED_ROLES = [
    ("planner", "规划 Agent", "拆解需求，定义验收标准和关键时序"),
    ("designer", "设计 Agent", "设计 SVG 结构、视觉组成和动画机制"),
    ("builder", "实现 Agent", "输出或修订完整、可运行的 HTML"),
    ("verifier", "验证 Agent", "检查结构、动画、标签闭合和明显运行错误"),
    ("judge", "整合裁判 Agent", "综合判断当前版本是否可交付并提出修订指令"),
]


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def clip(text: str, limit: int) -> str:
    text = str(text or "")
    return text if len(text) <= limit else text[:limit] + "\n...[截断]..."


def load_tasks() -> list[dict[str, Any]]:
    data = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    return data.get("tasks", data if isinstance(data, list) else [])


def task_contract(task: dict[str, Any]) -> str:
    required = "、".join(str(x) for x in task.get("required_elements", []))
    return (
        f"任务：{task['title']}（{task['id']}）\n"
        f"{task['problem']}\n\n"
        f"必须覆盖的关键元素：{required}\n"
        f"交付契约：只输出完整、可独立运行的 HTML 源码；必须包含内联 SVG；"
        f"必须有可观察的循环动画；不得引用外部图片、库或网络资源；"
        f"不得输出 Markdown 代码围栏、解释、评审报告或省略号；必须闭合 HTML、SVG 和 script 标签。"
    )


def extract_json(text: str) -> dict[str, Any]:
    value = server.safe_json(text)
    return value if isinstance(value, dict) else {}


def extract_html(text: str) -> str:
    return server.extract_html_document(text)


class DeepSeekClient:
    def __init__(self, run_id: str):
        self.run_id = run_id
        self.key = os.getenv("DEEPSEEK_API_KEY", "")
        if not self.key:
            raise RuntimeError("缺少 DEEPSEEK_API_KEY")
        self.records: list[dict[str, Any]] = []
        self.lock = threading.Lock()

    def chat(self, system: str, user: str, max_tokens: int, agent: str) -> str:
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "thinking": {"type": "disabled"},
            "reasoning_effort": "none",
            "temperature": 0.35,
            "max_tokens": max_tokens,
            "stream": False,
        }
        last_error = ""
        for attempt in range(1, RETRIES + 1):
            started = time.perf_counter()
            req = urllib.request.Request(
                API_URL,
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + self.key,
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as response:
                    raw = response.read().decode("utf-8")
                data = json.loads(raw)
                message = (data.get("choices") or [{}])[0].get("message") or {}
                content = str(message.get("content") or "").strip()
                usage = data.get("usage") or {}
                elapsed = time.perf_counter() - started
                record = {
                    "run_id": self.run_id,
                    "created_at": now(),
                    "agent": agent,
                    "system": system,
                    "prompt": user,
                    "output": content,
                    "usage": usage,
                    "finish_reason": (data.get("choices") or [{}])[0].get("finish_reason"),
                    "elapsed_seconds": round(elapsed, 3),
                    "attempt": attempt,
                    "status": "completed" if content else "empty",
                }
                with self.lock:
                    self.records.append(record)
                if content:
                    return content
                last_error = "空响应"
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as exc:
                last_error = f"{type(exc).__name__}: {str(exc)[:300]}"
                with self.lock:
                    self.records.append({
                        "run_id": self.run_id,
                        "created_at": now(),
                        "agent": agent,
                        "system": system,
                        "prompt": user,
                        "output": "",
                        "usage": {},
                        "elapsed_seconds": round(time.perf_counter() - started, 3),
                        "attempt": attempt,
                        "status": "error",
                        "error": last_error,
                    })
            if attempt < RETRIES:
                time.sleep(0.8 * attempt)
        raise RuntimeError(f"{agent} 连续请求失败：{last_error}")


def usage_totals(client: DeepSeekClient) -> dict[str, int]:
    prompt = completion = total = 0
    missing = 0
    for record in client.records:
        usage = record.get("usage") or {}
        p = int(usage.get("prompt_tokens") or 0)
        c = int(usage.get("completion_tokens") or 0)
        t = int(usage.get("total_tokens") or (p + c))
        if not usage:
            missing += 1
        prompt += p
        completion += c
        total += t
    return {
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": total,
        "usage_missing": missing,
        "calls": len(client.records),
    }


def ask(client: DeepSeekClient, task: dict[str, Any], agent: str, system: str, prompt: str, max_tokens: int) -> str:
    return client.chat(system, task_contract(task) + "\n\n" + prompt, max_tokens, agent)


def parse_score(text: str) -> dict[str, Any]:
    data = extract_json(text)
    result: dict[str, Any] = {"score": None, "structure": None, "correctness": None, "animation": None, "clarity": None, "summary": text[:500]}
    for key in ("score", "structure", "correctness", "animation", "clarity"):
        try:
            if data.get(key) is not None:
                result[key] = float(data[key])
        except (ValueError, TypeError):
            pass
    if data.get("summary"):
        result["summary"] = str(data["summary"])
    return result


def judge_prompt(task: dict[str, Any], html: str) -> str:
    return (
        "请作为独立质量裁判评估当前 HTML 工件。不要重写 HTML。"
        "根据任务要求给出 0-100 分，并拆成结构、任务正确性、动画有效性、可读性四项。"
        "只返回 JSON："
        '{"score":0,"structure":0,"correctness":0,"animation":0,"clarity":0,"summary":"..."}\n\n'
        "当前 HTML：\n" + clip(html, 18000)
    )


def fixed_role_prompt(role: tuple[str, str, str], html: str, round_index: int) -> str:
    role_id, role_name, specialty = role
    if role_id == "planner":
        return (
            f"你是{role_name}，职责是{specialty}。\n"
            + ("当前版本：\n" + clip(html, 12000) + "\n请指出一条最关键的需求或时序缺陷。" if html else "请提出三条最关键的需求和验收标准。")
            + "最多 160 字，不要输出 HTML。"
        )
    if role_id == "designer":
        return (
            f"你是{role_name}，职责是{specialty}。\n"
            + ("当前版本：\n" + clip(html, 12000) + "\n请指出一条最关键的结构或动画设计缺陷。" if html else "请提出 SVG 结构和动画机制的初步设计。")
            + "最多 160 字，不要输出 HTML。"
        )
    if role_id == "verifier":
        return (
            f"你是{role_name}，职责是{specialty}。\n"
            + ("当前版本：\n" + clip(html, 12000) + "\n请列出最多三条可验证的缺陷。" if html else "请列出 HTML、SVG、动画和浏览器运行的验收清单。")
            + "不要输出 HTML。"
        )
    return (
        f"你是{role_name}，职责是{specialty}。\n"
        + ("当前版本：\n" + clip(html, 12000) + "\n请判断能否交付；若不能，给实现 Agent 一条最关键修改指令。" if html else "请给实现 Agent 一条第一版整合指令。")
        + '只返回 JSON：{"pass":false,"instructions":"..."}'
    )


def run_b0(task: dict[str, Any], client: DeepSeekClient) -> tuple[str, dict[str, Any]]:
    events: list[dict[str, Any]] = []
    html = ""
    critic = ""
    html = extract_html(ask(client, task, "B0:builder:1", "你是单 Agent，负责独立完成复杂动画工件。", "请输出第一版完整 HTML。", MAX_HTML_TOKENS))
    events.append({"kind": "artifact", "agent": "B0:builder", "round": 1})
    for round_index in range(1, 5):
        critic = ask(
            client, task, f"B0:critic:{round_index}", "你是同一个单 Agent 的严格自我批判模块。",
            "当前 HTML：\n" + clip(html, 14000) + "\n\n请指出最多三条最关键、可执行的缺陷，不要输出 HTML。",
            MAX_MSG_TOKENS,
        )
        events.append({"kind": "critique", "agent": "B0:critic", "round": round_index, "text": critic})
        repaired = ask(
            client, task, f"B0:builder:{round_index + 1}", "你是单 Agent，负责根据自我批判修订工件。",
            "当前 HTML：\n" + clip(html, 14000) + "\n\n自我批判：\n" + clip(critic, 3000) + "\n\n请输出修订后的完整 HTML。",
            MAX_HTML_TOKENS,
        )
        candidate = extract_html(repaired)
        if candidate:
            html = candidate
        events.append({"kind": "artifact", "agent": "B0:builder", "round": round_index + 1})
    final_judge = ask(client, task, "B0:judge", "你是独立质量裁判。", judge_prompt(task, html), MAX_MSG_TOKENS)
    return html, {"events": events, "judge": parse_score(final_judge)}


def run_b4loop(task: dict[str, Any], client: DeepSeekClient) -> tuple[str, dict[str, Any]]:
    events: list[dict[str, Any]] = []
    html = ""
    last_judge: dict[str, Any] = {}
    for round_index in range(1, 3):
        critic_roles = [role for role in FIXED_ROLES if role[0] != "builder"]
        outputs: dict[str, str] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            futures = {
                pool.submit(
                    ask,
                    client,
                    task,
                    f"B4Loop:{role[0]}:r{round_index}",
                    f"你是预设闭环中的{role[1]}，职责是{role[2]}。",
                    fixed_role_prompt(role, html, round_index),
                    MAX_MSG_TOKENS,
                ): role
                for role in critic_roles
            }
            for future in concurrent.futures.as_completed(futures):
                role = futures[future]
                try:
                    outputs[role[0]] = future.result()
                except Exception as exc:
                    outputs[role[0]] = f"调用失败：{exc}"
        events.append({"kind": "parallel_feedback", "round": round_index, "outputs": outputs})
        feedback = "\n\n".join(f"{key}: {clip(value, 1800)}" for key, value in outputs.items())
        prompt = (
            f"你是预设闭环中的实现 Agent，职责是输出完整 HTML。当前是第 {round_index} 轮。\n"
            + ("当前 HTML：\n" + clip(html, 14000) + "\n\n" if html else "")
            + "来自规划、设计、验证和裁判的反馈：\n" + feedback
            + "\n\n请整合反馈，只输出修订后的完整 HTML。"
        )
        output = ask(client, task, f"B4Loop:builder:r{round_index}", "你是预设闭环中的实现 Agent。", prompt, MAX_HTML_TOKENS)
        candidate = extract_html(output)
        if candidate:
            html = candidate
        if "judge" in outputs:
            last_judge = extract_json(outputs["judge"])
        events.append({"kind": "artifact", "agent": "B4Loop:builder", "round": round_index})
    return html, {"events": events, "judge": parse_score(json.dumps(last_judge, ensure_ascii=False)) if last_judge else {}}


def normalize_role(role_text: str, responsibilities: Any) -> str:
    text = (str(role_text or "") + " " + str(responsibilities or "")).lower()
    if any(x in text for x in ("验证", "测试", "检查", "debug", "test", "verify")):
        return "verifier"
    if any(x in text for x in ("实现", "编码", "编程", "html", "svg", "builder", "code")):
        return "builder"
    if any(x in text for x in ("设计", "视觉", "动画", "design", "visual")):
        return "designer"
    if any(x in text for x in ("规划", "需求", "拆解", "计划", "plan")):
        return "planner"
    if any(x in text for x in ("整合", "裁判", "评审", "协调", "judge", "review")):
        return "judge"
    return "generalist"


def self_org_proposal_prompt(agent_id: str) -> str:
    return (
        f"你是候选 Agent {agent_id}。当前没有预先指定角色。请为团队提出一个你愿意承担的功能角色，"
        "并说明你需要哪些输入、应该输出什么、依赖谁、建议第几步执行。角色名称可以自定义，"
        "但必须服务于完成 HTML/SVG 动画任务。只返回 JSON："
        '{"role_name":"...","responsibilities":["..."],"inputs_needed":["..."],'
        '"outputs":["..."],"depends_on":["..."],"suggested_order":1}'
    )


def run_so_role(task: dict[str, Any], client: DeepSeekClient) -> tuple[str, dict[str, Any]]:
    events: list[dict[str, Any]] = []
    agent_ids = [f"A{i}" for i in range(1, 6)]
    proposals: dict[str, dict[str, Any]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        futures = {
            pool.submit(
                ask,
                client,
                task,
                f"SO-Role:{agent_id}:proposal",
                "你是一个尚未分配角色的自治 Agent。",
                self_org_proposal_prompt(agent_id),
                MAX_MSG_TOKENS,
            ): agent_id
            for agent_id in agent_ids
        }
        for future in concurrent.futures.as_completed(futures):
            agent_id = futures[future]
            try:
                raw = future.result()
                data = extract_json(raw)
                if not data:
                    data = {"role_name": "通用协作者", "responsibilities": [raw[:300]], "raw": raw}
                data["agent_id"] = agent_id
                data["normalized_role"] = normalize_role(data.get("role_name"), data.get("responsibilities"))
                proposals[agent_id] = data
            except Exception as exc:
                proposals[agent_id] = {"agent_id": agent_id, "role_name": "通用协作者", "responsibilities": [str(exc)], "normalized_role": "generalist"}
    events.append({"kind": "role_proposals", "proposals": proposals})

    proposal_text = "\n".join(
        f"{agent_id}: {json.dumps(proposal, ensure_ascii=False)}" for agent_id, proposal in sorted(proposals.items())
    )
    organizer_prompt = (
        "以下是五个自治 Agent 的角色提案。请不要套用预设角色表，而是根据任务需要合并、修订并分配角色。"
        "必须让至少一个 Agent 负责生成 HTML，至少一个 Agent 负责验证；其余角色可按任务需要确定。"
        "请返回 JSON："
        '{"assignments":[{"agent_id":"A1","role_name":"...","normalized_role":"builder",'
        '"responsibilities":["..."]}],"execution_order":["A1","A2"],'
        '"handoffs":[{"from":"A1","to":"A2","reason":"..."}],"rationale":"..."}\n\n'
        + proposal_text
    )
    plan_raw = ask(client, task, "SO-Role:organizer", "你是自治团队的组织协调 Agent。", organizer_prompt, MAX_MSG_TOKENS)
    plan = extract_json(plan_raw)
    if not plan:
        plan = {"assignments": [], "execution_order": agent_ids, "handoffs": [], "rationale": plan_raw[:500]}
    events.append({"kind": "role_plan", "plan": plan})

    assignments = plan.get("assignments") if isinstance(plan.get("assignments"), list) else []
    by_agent = {str(item.get("agent_id")): item for item in assignments if isinstance(item, dict) and item.get("agent_id")}
    order = [str(x) for x in (plan.get("execution_order") or []) if str(x) in agent_ids]
    order.extend([agent_id for agent_id in agent_ids if agent_id not in order])

    def assigned(role_name: str, fallback: str) -> str:
        for agent_id, item in by_agent.items():
            if normalize_role(item.get("normalized_role") or item.get("role_name"), item.get("responsibilities")) == role_name:
                return agent_id
        for agent_id, item in proposals.items():
            if item.get("normalized_role") == role_name and agent_id not in by_agent:
                return agent_id
        return fallback

    builder_id = assigned("builder", order[0])
    verifier_id = assigned("verifier", order[-1])
    judge_id = assigned("judge", order[-2] if len(order) > 1 else order[-1])
    if judge_id == verifier_id and len(order) > 2:
        judge_id = order[-2]
    selected = {
        "builder": builder_id,
        "verifier": verifier_id,
        "judge": judge_id,
        "execution_order": order,
    }
    events.append({"kind": "resolved_schedule", "schedule": selected})

    role_context = json.dumps({"proposals": proposals, "plan": plan, "schedule": selected}, ensure_ascii=False)
    builder_prompt = (
        f"你是 {builder_id}，团队协商后承担实现职责。\n协商记录：\n{clip(role_context, 9000)}\n"
        "请依据协商出的角色、依赖和顺序，输出第一版完整 HTML。"
    )
    html = extract_html(ask(client, task, f"SO-Role:{builder_id}:builder", "你是自主形成组织中的实现 Agent。", builder_prompt, MAX_HTML_TOKENS))
    events.append({"kind": "artifact", "agent": builder_id, "stage": "builder"})

    verifier_prompt = (
        f"你是 {verifier_id}，团队协商后承担验证职责。\n协商记录：\n{clip(role_context, 7000)}\n"
        "当前 HTML：\n" + clip(html, 15000) + "\n\n"
        "请列出最多三条必须修复的缺陷，并说明对应的任务要求。不要输出 HTML。"
    )
    verifier = ask(client, task, f"SO-Role:{verifier_id}:verifier", "你是自主形成组织中的验证 Agent。", verifier_prompt, MAX_MSG_TOKENS)
    events.append({"kind": "handoff", "from": builder_id, "to": verifier_id, "message": verifier})

    repair_prompt = (
        f"你是 {builder_id}，根据 {verifier_id} 的验证反馈修订工件。\n"
        "当前 HTML：\n" + clip(html, 15000) + "\n\n验证反馈：\n" + clip(verifier, 3000)
        + "\n\n请输出修订后的完整 HTML。"
    )
    repaired = ask(client, task, f"SO-Role:{builder_id}:repair", "你是自主形成组织中的实现 Agent。", repair_prompt, MAX_HTML_TOKENS)
    candidate = extract_html(repaired)
    if candidate:
        html = candidate
    events.append({"kind": "artifact", "agent": builder_id, "stage": "repair"})

    judge_raw = ask(client, task, f"SO-Role:{judge_id}:judge", "你是自主形成组织中的最终裁判 Agent。", judge_prompt(task, html), MAX_MSG_TOKENS)
    events.append({"kind": "judge", "agent": judge_id, "output": judge_raw})
    return html, {
        "events": events,
        "judge": parse_score(judge_raw),
        "organization": {
            "proposals": proposals,
            "plan": plan,
            "schedule": selected,
            "role_count": len(assignments),
            "distinct_normalized_roles": sorted(set(str(x.get("normalized_role")) for x in proposals.values())),
        },
    }


def run_one(task: dict[str, Any], condition: str) -> dict[str, Any]:
    run_id = f"{task['id']}_{condition}_{int(time.time() * 1000)}"
    started = time.perf_counter()
    client = DeepSeekClient(run_id)
    error = None
    html = ""
    meta: dict[str, Any] = {}
    try:
        if condition == "B0":
            html, meta = run_b0(task, client)
        elif condition == "B4Loop":
            html, meta = run_b4loop(task, client)
        elif condition == "SO-Role":
            html, meta = run_so_role(task, client)
        else:
            raise ValueError(f"未知条件：{condition}")
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    technical = server.validate_html_artifact(html) if html else {
        "kind": "html_artifact", "available": False, "gate_passed": False,
        "technical_score": 0.0, "score": 0.0, "success": False,
    }
    usage = usage_totals(client)
    duration = round(time.perf_counter() - started, 3)
    record = {
        "run_id": run_id,
        "created_at": now(),
        "model": MODEL,
        "task_id": task["id"],
        "task_title": task["title"],
        "condition": condition,
        "total_call_budget": TOTAL_CALLS,
        "status": "completed" if not error else "failed",
        "error": error,
        "duration_seconds": duration,
        "complete": bool(html and html.lower().strip().endswith("</html>")),
        "html_size": len(html),
        "technical": technical,
        "judge": meta.get("judge", {}),
        "usage": usage,
        "events": meta.get("events", []),
        "organization": meta.get("organization"),
    }
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    CALLS.mkdir(parents=True, exist_ok=True)
    EVENTS.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS / f"{task['id']}_{condition}.html").write_text(html, encoding="utf-8")
    (CALLS / f"{task['id']}_{condition}.json").write_text(json.dumps(client.records, ensure_ascii=False, indent=2), encoding="utf-8")
    (EVENTS / f"{task['id']}_{condition}.json").write_text(json.dumps(meta.get("events", []), ensure_ascii=False, indent=2), encoding="utf-8")
    return record


def write_summary(results: list[dict[str, Any]], tasks: list[dict[str, Any]], conditions: list[str]) -> None:
    grouped: dict[str, list[dict[str, Any]]] = {condition: [r for r in results if r.get("condition") == condition] for condition in conditions}
    lines = [
        "# 当前画图实验快速结果",
        "",
        f"- 日期：{time.strftime('%Y-%m-%d')}",
        f"- 模型：`{MODEL}`",
        f"- 任务：{', '.join(t['id'] for t in tasks)}",
        f"- 条件：{', '.join(conditions)}",
        f"- 每个任务每个条件目标调用数：{TOTAL_CALLS}",
        "- 说明：这是快速并发 pilot，不以单次结果宣称统计显著性。主质量结论仍需盲评和重复运行。",
        "",
        "## 条件汇总",
        "",
        "| 条件 | 运行数 | 技术门禁通过 | 平均技术分 | 平均裁判分 | 平均 Token | 平均时延 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for condition in conditions:
        rows = grouped[condition]
        def avg(path: list[str], default: float = 0.0) -> float:
            values = []
            for row in rows:
                value: Any = row
                for key in path:
                    value = value.get(key) if isinstance(value, dict) else None
                if isinstance(value, (int, float)):
                    values.append(float(value))
            return sum(values) / len(values) if values else default
        passed = sum(1 for row in rows if (row.get("technical") or {}).get("gate_passed"))
        judge_values = [
            float(row["judge"]["score"])
            for row in rows
            if isinstance(row.get("judge"), dict) and isinstance(row["judge"].get("score"), (int, float))
        ]
        judge_text = f"{sum(judge_values) / len(judge_values):.1f}" if judge_values else "—"
        lines.append(
            f"| {condition} | {len(rows)} | {passed}/{len(rows)} | "
            f"{avg(['technical', 'technical_score']):.1f} | {judge_text} | "
            f"{avg(['usage', 'total_tokens']):.0f} | {avg(['duration_seconds']):.1f}s |"
        )
    lines += ["", "## 逐题结果", "", "| 任务 | 条件 | 门禁 | 技术分 | 裁判分 | Token | 时延 |", "|---|---|---|---:|---:|---:|---:|"]
    for task in tasks:
        for condition in conditions:
            rows = [r for r in results if r.get("task_id") == task["id"] and r.get("condition") == condition]
            if not rows:
                continue
            row = rows[-1]
            judge = row.get("judge") or {}
            lines.append(
                f"| {task['id']} {task['title']} | {condition} | "
                f"{'通过' if (row.get('technical') or {}).get('gate_passed') else '未通过'} | "
                f"{(row.get('technical') or {}).get('technical_score', 0):.1f} | "
                f"{judge.get('score') if judge.get('score') is not None else '—'} | "
                f"{row.get('usage', {}).get('total_tokens', 0)} | {row.get('duration_seconds', 0):.1f}s |"
            )
    lines += ["", "## 解释边界", "", "- `B4Loop` 与 `SO-Role` 的差别用于检验固定闭环和自主角色形成的初步差异。",
              "- `SO-Role` 当前仍有中央控制器负责预算和安全终止，因此只能称为自主角色形成，不是完整分布式自组织。",
              "- 技术门禁只说明工件能否运行和是否有可观察动画，不等于视觉质量。",
              "- 角色提案、角色计划和执行顺序保存在 `events/`，可用于后续分析功能分化、任务交接和可重复性。"]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (OUT / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    protocol = {
        "model": MODEL,
        "api_base_url": API_BASE_URL,
        "tasks": [t["id"] for t in tasks],
        "conditions": conditions,
        "total_calls_per_run": TOTAL_CALLS,
        "max_html_tokens": MAX_HTML_TOKENS,
        "max_message_tokens": MAX_MSG_TOKENS,
        "notes": "API key is intentionally absent from this file.",
    }
    (OUT / "protocol.json").write_text(json.dumps(protocol, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", default=",".join(DEFAULT_TASKS))
    parser.add_argument("--conditions", default=",".join(DEFAULT_CONDITIONS))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if not os.getenv("DEEPSEEK_API_KEY"):
        raise SystemExit("请通过 DEEPSEEK_API_KEY 环境变量传入 API Key；脚本不会从文件读取或保存 Key。")
    selected = {x.strip() for x in args.tasks.split(",") if x.strip()}
    tasks = [task for task in load_tasks() if task.get("id") in selected]
    conditions = [x.strip() for x in args.conditions.split(",") if x.strip()]
    if not tasks:
        raise SystemExit("没有找到任务。")
    if args.force and OUT.exists():
        for child in OUT.iterdir():
            if child.is_dir():
                import shutil
                shutil.rmtree(child)
            else:
                child.unlink()
    OUT.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    print(f"model={MODEL} tasks={','.join(t['id'] for t in tasks)} conditions={','.join(conditions)} concurrency={TOP_CONCURRENCY}", flush=True)

    def task_job(task: dict[str, Any]) -> list[dict[str, Any]]:
        local: list[dict[str, Any]] = []
        for condition in conditions:
            print(f"[start] {task['id']} {condition}", flush=True)
            record = run_one(task, condition)
            local.append(record)
            print(
                f"[done] {task['id']} {condition} status={record['status']} "
                f"gate={bool((record.get('technical') or {}).get('gate_passed'))} "
                f"tokens={record['usage']['total_tokens']} time={record['duration_seconds']}s",
                flush=True,
            )
        return local

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(TOP_CONCURRENCY, len(tasks))) as pool:
        futures = [pool.submit(task_job, task) for task in tasks]
        for future in concurrent.futures.as_completed(futures):
            results.extend(future.result())
    results.sort(key=lambda r: (r.get("task_id", ""), conditions.index(r.get("condition")) if r.get("condition") in conditions else 99))
    write_summary(results, tasks, conditions)
    print(f"[done] results={OUT / 'results.json'}", flush=True)
    print(f"[done] summary={OUT / 'summary.md'}", flush=True)


if __name__ == "__main__":
    main()
