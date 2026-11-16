"""实验 1：闭环角色消融（B4Loop role ablation）。

任务：V-01 鹈鹕骑自行车、V-04 四冲程发动机
条件（每条件重复 5 次，共 2 × 5 × 5 = 50 次运行）：
  B4Loop-full         完整闭环：规划/设计/实现/验证/整合裁判，裁判通过即停
  B4Loop-no-verifier  去掉验证 Agent；裁判仍然把关
  B4Loop-no-judge     去掉整合裁判；没有通过门禁，一直跑到预算/调用上限
  B4Loop-fixed-2      完整闭环，但强制至少完成 2 轮后才允许裁判叫停
  B4Loop-fixed-5      完整闭环，但强制至少完成 5 轮后才允许裁判叫停

所有条件共用同一 Token 预算与调用上限，因此比较的是「相同预算、不同结构」。
结果目录：emergence-lab/reports/loop_ablation/
  results.json        逐次运行记录（可断点续跑）
  report.md           汇总报告
  artifacts/          每次运行的最终 HTML 与原始过程
  calls/              每次运行的完整调用记录
  score_sheet.json    人工评分模板（不覆盖已填写内容）
  index.html          工件浏览页

运行前准备 API Key（任选其一）：
  export SILICONFLOW_API_KEY=sk-...
  或在 emergence-lab/.env 写入 SILICONFLOW_API_KEY=sk-...
可选环境变量：ABLATION_MODEL、ABLATION_API_URL、TOKEN_BUDGET、TOKEN_MAX_CALLS、ABLATION_REPEATS
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))


def load_dotenv() -> None:
    """从 emergence-lab/.env 与仓库根 .env 读取 KEY=VALUE（不覆盖已有环境变量）。"""
    for candidate in (ROOT / ".env", ROOT.parent / ".env"):
        try:
            if not candidate.exists():
                continue
            for raw in candidate.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
        except Exception:  # noqa: BLE001
            pass


load_dotenv()

import round_compare as rc  # noqa: E402
import loop_compare as lc  # noqa: E402
import server  # noqa: E402

TASKS_FILE = ROOT / "artifact_tasks.json"
OUT = Path(os.getenv("ABLATION_OUT", str(ROOT / "reports" / "loop_ablation")))
RESULTS_FILE = OUT / "results.json"
ARTIFACT_DIR = OUT / "artifacts"
CALLS_DIR = OUT / "calls"
SCORE_SHEET = OUT / "score_sheet.json"
TOKEN_BUDGET = int(os.getenv("TOKEN_BUDGET", "60000"))
MAX_CALLS = int(os.getenv("TOKEN_MAX_CALLS", "80"))
REPEATS = int(os.getenv("ABLATION_REPEATS", "5"))
DOCTYPE = "<" + chr(33) + "DOCTYPE html>"

# 让 round_compare 的输出目录、模型与端点都指向本次消融实验。
rc.OUTDIR = OUT
if os.getenv("ABLATION_MODEL"):
    rc.MODEL = os.getenv("ABLATION_MODEL")
if os.getenv("ABLATION_API_URL"):
    rc.API_URL = os.getenv("ABLATION_API_URL")
if os.getenv("ROUND_TIMEOUT"):
    rc.ROUND_TIMEOUT = int(os.getenv("ROUND_TIMEOUT"))
if os.getenv("ROUND_RETRIES"):
    rc.ROUND_RETRIES = int(os.getenv("ROUND_RETRIES"))

CONDITIONS: dict[str, dict] = {
    "B4Loop-full": {"drop": [], "min_rounds": 0, "stop_on_judge": True},
    "B4Loop-no-verifier": {"drop": ["verifier"], "min_rounds": 0, "stop_on_judge": True},
    "B4Loop-no-judge": {"drop": ["judge"], "min_rounds": 0, "stop_on_judge": False},
    "B4Loop-fixed-2": {"drop": [], "min_rounds": 2, "stop_on_judge": True},
    "B4Loop-fixed-5": {"drop": [], "min_rounds": 5, "stop_on_judge": True},
}
LOCK = threading.Lock()


def total_tokens(llm: rc.LLM) -> int:
    return rc.usage_totals(llm)["total_tokens"]


def run_once(task: dict, condition: str, repeat: int, seed: int | None = None) -> dict:
    """执行一次闭环消融运行，返回结构化记录。"""
    config = CONDITIONS[condition]
    drop = set(config["drop"])
    roles = [role for role in lc.LOOP_ROLES if role[0] not in drop]
    llm = rc.LLM()
    artifact = ""
    memories = {role[1]: [] for role in roles}
    history: list[str] = []
    rounds_completed = 0
    last_round_cost = 0
    judge_passes = 0
    stop_reason = "max_calls"
    critics = [role for role in roles if role[0] != "builder"]

    def ask(role: tuple[str, str, str]) -> tuple[tuple[str, str, str], str]:
        role_id, role_name, specialty = role
        text, max_tokens = lc.role_prompt(role, artifact, "\n".join(memories[role_name][-2:]))
        try:
            out = llm.chat(
                f"你是闭环多 Agent 工件团队中的{role_name}，职责：{specialty}。只处理发给你的上下文。",
                text, max_tokens, f"{condition}:{role_name}", seed=seed,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[{condition}:{role_name}] failed: {exc}", flush=True)
            out = ""
        memories[role_name].append(out)
        history.append(out)
        return role, out

    while total_tokens(llm) < TOKEN_BUDGET and len(llm.records) < MAX_CALLS:
        current_tokens = total_tokens(llm)
        if rounds_completed > 0 and current_tokens + last_round_cost > TOKEN_BUDGET * 1.08:
            stop_reason = "budget_guard"
            print(f"[{condition} r{repeat}] budget guard stop current={current_tokens} last={last_round_cost}", flush=True)
            break
        round_start = current_tokens
        outputs: list[tuple[tuple[str, str, str], str]] = []
        if critics:
            with ThreadPoolExecutor(max_workers=min(6, len(critics))) as pool:
                outputs = list(pool.map(ask, critics))

        passed = False
        instructions = ""
        judge_text = next((out for role, out in outputs if role[0] == "judge"), "")
        if judge_text:
            passed, instructions = lc.parse_judge(judge_text)
            if passed:
                judge_passes += 1

        # 裁判通过并且已完成最少轮数时，允许停止。
        if artifact and passed and config["stop_on_judge"] and rounds_completed >= config["min_rounds"]:
            stop_reason = "judge_pass"
            print(f"[{condition} r{repeat}] judge pass at round={rounds_completed}", flush=True)
            break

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
                builder_prompt, rc.MAX_HTML_TOKENS, f"{condition}:实现 Agent", seed=seed,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[{condition}] builder failed: {exc}", flush=True)
            builder_out = ""
        history.append(builder_out)
        html = rc.extract_html(builder_out)
        if html:
            artifact = html
        last_round_cost = total_tokens(llm) - round_start
        rounds_completed += 1
        print(f"[{condition} r{repeat}] round={rounds_completed} tokens={total_tokens(llm)} calls={len(llm.records)}", flush=True)

    if total_tokens(llm) >= TOKEN_BUDGET and stop_reason == "max_calls":
        stop_reason = "token_budget"

    # 收尾：若 HTML 不完整，最多修补 2 次。
    for _ in range(2):
        if rc.html_complete(artifact):
            break
        artifact = rc.repair_if_incomplete(task, llm, artifact, f"{condition}:r{repeat}")

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    CALLS_DIR.mkdir(parents=True, exist_ok=True)
    key = f"{task['id']}_{condition}_{repeat}"
    (ARTIFACT_DIR / f"{key}.html").write_text(artifact, encoding="utf-8")
    (ARTIFACT_DIR / f"{key}.raw.md").write_text("\n\n".join(history), encoding="utf-8")
    records = list(llm.records)
    (CALLS_DIR / f"{key}.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")

    totals = rc.usage_totals(llm)
    technical = server.validate_html_artifact(artifact) if artifact else {"available": False, "gate_passed": False}
    return {
        "task_id": task["id"],
        "task_title": task["title"],
        "condition": condition,
        "repeat": repeat,
        "seed": seed,
        "stop_reason": stop_reason,
        "generation_calls": totals["calls"],
        "total_tokens": totals["total_tokens"],
        "prompt_tokens": totals["prompt_tokens"],
        "completion_tokens": totals["completion_tokens"],
        "rounds": rounds_completed,
        "judge_passes": judge_passes,
        "html_size": len(artifact),
        "complete": rc.html_complete(artifact),
        "technical_score": technical.get("technical_score"),
        "gate_passed": bool(technical.get("gate_passed")),
        "animated": bool(technical.get("animated")),
        "animation_mechanism_count": technical.get("animation_mechanism_count"),
        "console_errors": len(technical.get("console_errors") or []),
        "features": technical.get("features"),
        "manual_score": None,
    }


def load_results() -> list[dict]:
    if RESULTS_FILE.exists():
        try:
            return json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return []
    return []


def save_results(results: list[dict]) -> None:
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    results.sort(key=lambda r: (r.get("task_id", ""), r.get("condition", ""), r.get("repeat", 0)))
    RESULTS_FILE.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _sd(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = _mean(values)
    return (sum((v - m) ** 2 for v in values) / (len(values) - 1)) ** 0.5


def build_report(tasks: list[dict], results: list[dict], conditions: list[str]) -> None:
    lines = [
        "# 实验 1：闭环角色消融",
        "",
        f"- 模型：`{rc.MODEL}`",
        f"- 目标预算：{TOKEN_BUDGET:,} Token / 运行；调用上限 {MAX_CALLS}",
        f"- 任务：{', '.join(t['id'] for t in tasks)}",
        f"- 条件：{', '.join(conditions)}",
        f"- 每条件重复：{REPEATS}",
        "",
        "## 主结果（按题目 × 条件聚合）",
        "",
        "| 题目 | 条件 | n | 平均Token | Token SD | 平均调用 | 平均轮数 | 完整性 | 门禁通过 | 裁判通过轮数均值 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for task in tasks:
        for cond in conditions:
            rs = [r for r in results if r.get("task_id") == task["id"] and r.get("condition") == cond]
            if not rs:
                continue
            n = len(rs)
            toks = [r.get("total_tokens", 0) for r in rs]
            complete = sum(1 for r in rs if r.get("complete"))
            gate = sum(1 for r in rs if r.get("gate_passed"))
            lines.append(
                f"| {task['id']} | {cond} | {n} | {_mean(toks):,.0f} | {_sd(toks):,.0f} | "
                f"{_mean([r.get('generation_calls', 0) for r in rs]):.1f} | "
                f"{_mean([r.get('rounds', 0) for r in rs]):.1f} | "
                f"{complete}/{n} | {gate}/{n} | "
                f"{_mean([r.get('judge_passes', 0) for r in rs]):.1f} |"
            )
    lines += [
        "",
        "## 逐次运行明细",
        "",
        "| 题目 | 条件 | 第几次 | 停止原因 | 调用 | Token | 轮数 | 完整 | 门禁 |",
        "|---|---|---:|---|---:|---:|---:|---|---|",
    ]
    for r in sorted(results, key=lambda x: (x.get("task_id", ""), conditions.index(x["condition"]) if x.get("condition") in conditions else 99, x.get("repeat", 0))):
        if r.get("error"):
            lines.append(f"| {r['task_id']} | {r['condition']} | {r['repeat']} | 失败 | - | - | - | - | - |")
            continue
        lines.append(
            f"| {r['task_id']} | {r['condition']} | {r['repeat']} | {r.get('stop_reason', '')} | "
            f"{r.get('generation_calls', 0)} | {r.get('total_tokens', 0):,} | {r.get('rounds', 0)} | "
            f"{'是' if r.get('complete') else '否'} | {'通过' if r.get('gate_passed') else '未通过'} |"
        )
    lines += [
        "",
        "## 口径说明",
        "",
        "- `B4Loop-no-judge` 移除了通过门禁，因此会一直运行到 Token 预算或调用上限；它与其他条件共用同一预算，",
        "  所以「是否更贵、是否更多轮」本身就是移除裁判门禁的后果之一，需要与质量一起解读。",
        "- `B4Loop-fixed-2/5` 保留裁判，但裁判通过后仍强制完成至少 2/5 轮。",
        "- 技术分与门禁来自浏览器客观验证器；最终质量 Q 仍需人工盲评（见 `score_sheet.json`）。",
        "",
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.md").write_text("\n".join(lines), encoding="utf-8")


def build_index(tasks: list[dict], results: list[dict], conditions: list[str]) -> None:
    sections = []
    for task in tasks:
        cards = []
        for cond in conditions:
            rs = [r for r in results if r.get("task_id") == task["id"] and r.get("condition") == cond]
            links = "".join(
                f'<a href="artifacts/{task["id"]}_{cond}_{r["repeat"]}.html" target="_blank">#{r["repeat"]}</a> '
                for r in sorted(rs, key=lambda x: x.get("repeat", 0))
            )
            cards.append(f'<div class="card"><b>{cond}</b><div class="muted">n={len(rs)}</div><div>{links}</div></div>')
        sections.append(f'<h2>{task["id"]} · {task["title"]}</h2><div class="grid">{"".join(cards)}</div>')
    page = DOCTYPE + (
        '<html><head><meta charset="utf-8"><title>闭环角色消融 · 工件</title><style>'
        'body{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;background:#0b1220;color:#e5e7eb;padding:28px}'
        'a{color:#7dd3fc} h2{margin-top:28px} .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}'
        '.card{background:#172033;border:1px solid #2b3a55;border-radius:12px;padding:12px}'
        '.muted{color:#94a3b8;font-size:12px}</style></head><body>'
        '<h1>闭环角色消融 · 工件浏览</h1>' + "".join(sections) + "</body></html>"
    )
    (OUT / "index.html").write_text(page, encoding="utf-8")


def build_score_sheet(tasks: list[dict], conditions: list[str]) -> None:
    if SCORE_SHEET.exists():
        return
    template = {
        "rater": "",
        "scale": {"结构完整度": 30, "任务正确性": 30, "动画有效性": 20, "可读性": 20},
        "instruction": "每个条件每个重复项打 0-100 分；可先看 index.html 中的工件。",
        "scores": {
            task["id"]: {cond: [None] * REPEATS for cond in conditions}
            for task in tasks
        },
    }
    SCORE_SHEET.parent.mkdir(parents=True, exist_ok=True)
    SCORE_SHEET.write_text(json.dumps(template, ensure_ascii=False, indent=2), encoding="utf-8")


def dry_run(tasks: list[dict], conditions: list[str], repeats: int) -> None:
    print(f"模型={rc.MODEL} 端点={rc.API_URL} 预算={TOKEN_BUDGET:,} 调用上限={MAX_CALLS}")
    total = 0
    for task in tasks:
        for cond in conditions:
            for rep in range(1, repeats + 1):
                print(f"  - {task['id']} / {cond} / repeat {rep}")
                total += 1
    print(f"共 {total} 次运行，预计 Token 上限 {total * TOKEN_BUDGET:,}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", default="V-01,V-04")
    parser.add_argument("--conditions", default=",".join(CONDITIONS.keys()))
    parser.add_argument("--repeats", type=int, default=REPEATS)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    tasks = [
        t for t in json.loads(TASKS_FILE.read_text(encoding="utf-8"))["tasks"]
        if t["id"] in {x.strip() for x in args.tasks.split(",") if x.strip()}
    ]
    conditions = [x.strip() for x in args.conditions.split(",") if x.strip()]
    for cond in conditions:
        if cond not in CONDITIONS:
            raise SystemExit(f"未知条件：{cond}，可选：{', '.join(CONDITIONS)}")

    if args.dry_run:
        dry_run(tasks, conditions, args.repeats)
        return

    if args.force and OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    results = load_results()
    done = {(r["task_id"], r["condition"], r["repeat"]) for r in results if r.get("complete")}

    for task in tasks:
        for cond in conditions:
            for rep in range(1, args.repeats + 1):
                key = (task["id"], cond, rep)
                artifact_path = ARTIFACT_DIR / f"{task['id']}_{cond}_{rep}.html"
                if (not args.force) and key in done and artifact_path.exists():
                    print(f"[skip] {task['id']} {cond} r{rep}", flush=True)
                    continue
                print(f"[start] {task['id']} {cond} r{rep}", flush=True)
                digest = hashlib.md5(f"{task['id']}|{cond}|{rep}".encode("utf-8")).hexdigest()
                seed = int(digest[:8], 16)
                try:
                    record = run_once(task, cond, rep, seed=seed)
                except Exception as exc:  # noqa: BLE001
                    record = {
                        "task_id": task["id"], "task_title": task["title"], "condition": cond,
                        "repeat": rep, "seed": seed, "error": f"{type(exc).__name__}: {exc}",
                        "complete": False, "gate_passed": False, "total_tokens": 0,
                        "generation_calls": 0, "rounds": 0,
                    }
                    print(f"[error] {task['id']} {cond} r{rep}: {record['error']}", flush=True)
                results = [r for r in results if (r.get("task_id"), r.get("condition"), r.get("repeat")) != key]
                results.append(record)
                save_results(results)
                build_report(tasks, results, conditions)
                build_index(tasks, results, conditions)
                build_score_sheet(tasks, conditions)
                print(
                    f"[done] {task['id']} {cond} r{rep} calls={record.get('generation_calls')} "
                    f"tokens={record.get('total_tokens')} complete={record.get('complete')}",
                    flush=True,
                )
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
