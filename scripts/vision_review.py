"""Review saved artifact screenshots with a vision model, then a text-only reviewer.

DEEPSEEK_API_KEY is required. The key and base64 image payloads are never saved.
The Pro pass sees only Flash's observations, not the images; reports distinguish them.
"""
from __future__ import annotations

import base64
import concurrent.futures
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]
PLATFORM = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "实验结果" / "当前实验" / "vision_review"
FRAMES = OUTPUT / "frames"
TASKS = json.loads((PLATFORM / "artifact_tasks.json").read_text(encoding="utf-8"))["tasks"]
TASK_BY_ID = {task["id"]: task for task in TASKS}
CONDITIONS = ("B0", "B4Loop", "SO-Role")
TASK_IDS = ("V-01", "V-04", "V-05", "V-06")
TIMES = (1000, 4500, 9000)
BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
VISION_MODEL = "deepseek-flash"
TEXT_MODEL = "deepseek-v4-pro"
CAPS = {
    "V-01": {"structure": 30, "correctness": 25, "animation": 20, "clarity": 25},
    "V-04": {"structure": 25, "correctness": 30, "animation": 25, "clarity": 20},
    "V-05": {"structure": 20, "correctness": 25, "animation": 30, "clarity": 25},
    "V-06": {"structure": 20, "correctness": 30, "animation": 25, "clarity": 25},
}


def request(model: str, content: list[dict[str, Any]] | str) -> dict[str, Any]:
    key = os.environ["DEEPSEEK_API_KEY"]
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "thinking": {"type": "disabled"},
        "max_tokens": 1400,
        "temperature": 0.1,
        "stream": False,
    }
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    for attempt in range(3):
        req = urllib.request.Request(
            BASE_URL + "/chat/completions",
            data=body,
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as response:
                data = json.loads(response.read())
            choice = data["choices"][0]
            answer = (choice.get("message") or {}).get("content") or ""
            if answer and choice.get("finish_reason") != "length":
                return {"text": answer, "usage": data.get("usage", {}), "model": data.get("model", model)}
            error = f"empty or truncated response: finish_reason={choice.get('finish_reason')}"
        except urllib.error.HTTPError as exc:
            error = f"HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')[:400]}"
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
        time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(error)


def parse_json(text: str) -> dict[str, Any]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        result = json.loads(cleaned)
        return result if isinstance(result, dict) else {}
    except json.JSONDecodeError:
        start = cleaned.find("{")
        if start >= 0:
            try:
                result, _ = json.JSONDecoder().raw_decode(cleaned[start:])
                return result if isinstance(result, dict) else {}
            except json.JSONDecodeError:
                pass
    return {}


def grade_valid(data: dict[str, Any], task_id: str) -> tuple[bool, str]:
    scores = data.get("scores")
    if not isinstance(scores, dict):
        return False, "missing scores"
    try:
        values = [float(scores[key]) for key in ("structure", "correctness", "animation", "clarity")]
        total = float(data["total"])
    except (KeyError, TypeError, ValueError):
        return False, "missing or invalid numeric score"
    if not all(0 <= value <= 100 for value in values) or not 0 <= total <= 100:
        return False, "score outside 0..100"
    if abs(sum(values) - total) > 0.01:
        return False, "total does not equal component sum"
    for key, value in zip(("structure", "correctness", "animation", "clarity"), values):
        if value > CAPS[task_id][key]:
            return False, f"{key} exceeds rubric cap {CAPS[task_id][key]}"
    return True, ""


def vision_job(task_id: str, condition: str) -> dict[str, Any]:
    task = TASK_BY_ID[task_id]
    text = (
        "你是独立的视觉评审，只根据以下同一HTML动画的3张截图判断。"
        "不得假定没有被画面证明的行为；若动画周期与截帧采样重合，标明无法判断。"
        "必须先观察再评分，特别检查部件连接、位置、方向、时序和任务机制。"
        "截图是浏览器实际播放约1、4.5、9秒后的画面，不能仅凭少数帧相似断定动画完全不存在。\n"
        f"任务：{task['title']}。要求：{task['problem']}\n"
        f"评分量表：{task['visual_rubric']}\n"
        f"分项上限：{json.dumps(CAPS[task_id])}；总分为四项之和。\n"
        "返回严格JSON，字段为 observations（3-6个具体可见事实的字符串数组）、"
        "issues（具体缺陷字符串数组）、uncertain（无法从这些截图确认的事项数组）、"
        "scores（structure/correctness/animation/clarity 四项数值；总和必须为100分制的total）、total、reason。"
        "各项分数遵循任务量表中的上限，不要给没有视觉证据的项目满分。"
    )
    content: list[dict[str, Any]] = [{"type": "text", "text": text}]
    for ms in TIMES:
        image = FRAMES / f"{task_id}_{condition}_{ms}.png"
        content.extend([
            {"type": "text", "text": f"第{len(content) // 2 + 1}帧：实际播放约 {ms} ms"},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(image.read_bytes()).decode("ascii"), "detail": "high"}},
        ])
    response = request(VISION_MODEL, content)
    parsed = parse_json(response["text"])
    valid, warning = grade_valid(parsed, task_id)
    return {
        "task_id": task_id,
        "condition": condition,
        "frames": [f"frames/{task_id}_{condition}_{ms}.png" for ms in TIMES],
        "artifact_complete": (OUTPUT.parent / "artifacts" / f"{task_id}_{condition}.html").read_text(encoding="utf-8").lower().rstrip().endswith("</html>"),
        "vision": {"model": response["model"], "raw": response["text"], "parsed": parsed, "valid": valid, "warning": warning, "usage": response["usage"]},
    }


def pro_job(record: dict[str, Any]) -> dict[str, Any]:
    task = TASK_BY_ID[record["task_id"]]
    vision = record.get("vision", {})
    if not vision.get("parsed"):
        record["pro"] = {"error": "vision observations unavailable"}
        return record
    observations = vision["parsed"]
    prompt = (
        "你不能看到图片，只能审核另一个视觉模型从3帧截图写出的文字观察。"
        "请只据这些观察为任务评分，不能声称自己看过图片，也不能采信它的原评分。"
        "对无法确认的动画、动态因果链保持保守；指出视觉观察可能自相矛盾或证据不足之处。\n"
        f"任务：{task['title']}。要求：{task['problem']}\n"
        f"量表：{task['visual_rubric']}\n"
        f"分项上限：{json.dumps(CAPS[record['task_id']])}；总分为四项之和。\n"
        f"独立视觉描述：{json.dumps({key: observations.get(key) for key in ('observations', 'issues', 'uncertain')}, ensure_ascii=False)}\n"
        "严格返回JSON：scores（structure/correctness/animation/clarity四项数值）、total（四项和）、reason、caveat。"
    )
    try:
        response = request(TEXT_MODEL, prompt)
        parsed = parse_json(response["text"])
        valid, warning = grade_valid(parsed, record["task_id"])
        record["pro"] = {"model": response["model"], "method": "text-only audit of Flash vision observations", "raw": response["text"], "parsed": parsed, "valid": valid, "warning": warning, "usage": response["usage"]}
    except Exception as exc:
        record["pro"] = {"error": str(exc)}
    return record


def write_report(records: list[dict[str, Any]]) -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "results.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# 动画工件多帧视觉复核", "",
        "- 日期：2026-09-29", "- 每个工件使用浏览器实际播放约1、4.5、9秒后的截图，共12个工件、36帧；精确时间见 `capture_meta.json`。",
        "- `deepseek-flash`：实际接收图像的视觉评审。", "- `deepseek-v4-pro`：官方接口不支持图像输入，本次只根据 Flash 的文字观察做二次评分，不是 Pro 识图。",
        "- 分数为模型辅助意见；技术门禁和人工语义复核保留原口径，不互相覆盖。", "",
        "| 任务 | 条件 | 文件完整 | Flash 视觉分 | Pro 文字复核分 | Flash 的主要缺陷 |",
        "|---|---|---|---:|---:|---|",
    ]
    for r in records:
        vision = r.get("vision", {})
        pro = r.get("pro", {})
        vis = vision.get("parsed") or {}
        pr = pro.get("parsed") or {}
        issues = vis.get("issues") or []
        issues_text = "；".join(str(x) for x in issues[:2]).replace("|", "\\|") or "—"
        vscore = vis.get("total") if vision.get("valid") else "—"
        pscore = pr.get("total") if pro.get("valid") else "—"
        complete = "是" if r.get("artifact_complete") else "否"
        lines.append(f"| {r['task_id']} | {r['condition']} | {complete} | {vscore} | {pscore} | {issues_text} |")
    lines += [
        "", "## 助手多帧独立审查", "",
        "下表是助手直接查看图像的图面暂评分，并非用户给分；截图之外还发现 5 件工件的 HTML 在 JavaScript 中途截断，这些工件不能按完整动画交付。", "",
        "| 任务 | B0 | B4Loop | SO-Role | 关键判断 |",
        "|---|---:|---:|---:|---|",
        "| V-01 | 62 | 74 | 84 | B0 车座/把手位置错误；B4Loop 腿与身体脱离；SO-Role 脚未跟随踏板 |",
        "| V-05 | 40 | 52 | 68 | B0 文件截断且画面昏暗；B4Loop 长路参与很弱；SO-Role 双路可见，但路径偏好不能由三帧证明正确 |",
        "", "V-01 上 Flash 把 B4Loop 打 91、SO-Role 打 84，与助手和用户观察的排序相反：它遗漏了腿与身体分离的关键问题。模型分数不能直接代替人工结论。", "",
        "## 逐件观察",
    ]
    for r in records:
        lines += ["", f"### {r['task_id']} {r['condition']}"]
        lines.append(f"- 完整 HTML：{'是' if r.get('artifact_complete') else '否，最终文件在脚本中途截断，不能作为有效交付'}")
        vision = r.get("vision", {})
        parsed = vision.get("parsed") or {}
        if vision.get("error"):
            lines.append(f"- 视觉请求失败：{vision['error']}")
            continue
        if not vision.get("valid"):
            lines.append(f"- 视觉输出格式异常：{vision.get('warning')}")
        lines.append(f"- Flash 视觉分：{parsed.get('total', '—')}；理由：{parsed.get('reason', '—')}")
        for label, key in (("观察", "observations"), ("缺陷", "issues"), ("不确定", "uncertain")):
            for item in parsed.get(key, []) if isinstance(parsed.get(key), list) else []:
                lines.append(f"- {label}：{item}")
        pro = r.get("pro", {})
        if pro.get("parsed"):
            pp = pro["parsed"]
            lines.append(f"- Pro 文字复核分：{pp.get('total', '—')}；理由：{pp.get('reason', '—')}；限制：{pp.get('caveat', '—')}")
    lines += ["", "## 方法限制", "", "- 三帧不能充分证明脚与踏板的附着、蚂蚁路径偏好随时间改变或 TCP 的完整时序，尤其动画周期可能与截帧时刻重合。", "- 视觉模型可能把画面中的车座、车把等几何结构认错；关键争议仍以人工逐帧复核和代码行为检验为准。"]
    (OUTPUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    sections = []
    for task_id in TASK_IDS:
        cells = []
        for condition in CONDITIONS:
            record = next(r for r in records if r["task_id"] == task_id and r["condition"] == condition)
            vision = record.get("vision", {})
            pro = record.get("pro", {})
            vis_score = (vision.get("parsed") or {}).get("total") if vision.get("valid") else "—"
            pro_score = (pro.get("parsed") or {}).get("total") if pro.get("valid") else "—"
            complete = record.get("artifact_complete", False)
            issues = (vision.get("parsed") or {}).get("issues") or []
            thumbs = "".join(
                f'<a href="{html.escape(frame)}" target="_blank"><img src="{html.escape(frame)}" alt="{html.escape(task_id + " " + condition + " " + str(ms) + "ms")}"></a>'
                for frame, ms in zip(record.get("frames", []), TIMES)
            )
            cells.append(
                '<article class="result">'
                f'<h3>{html.escape(condition)} <span class="status {"good" if complete else "fail"}">{"完整" if complete else "文件截断"}</span></h3>'
                f'<p class="scores">Flash 识图 <strong>{vis_score}</strong> · Pro 文字复核 <strong>{pro_score}</strong></p>'
                f'<div class="frames">{thumbs}</div>'
                f'<p class="issue">{html.escape(str(issues[0])) if issues else "视觉观察不足"}</p>'
                f'<a class="artifact" href="../artifacts/{task_id}_{condition}.html" target="_blank">打开动画工件 ↗</a>'
                '</article>'
            )
        sections.append(f'<section id="{task_id}"><h2>{html.escape(task_id)} · {html.escape(TASK_BY_ID[task_id]["title"])}</h2><div class="grid">{"".join(cells)}</div></section>')
    stylesheet = '''*{box-sizing:border-box}body{margin:0;font:14px/1.5 system-ui,"PingFang SC",sans-serif;background:#f5f7f9;color:#16212a}header{padding:22px 28px;border-bottom:1px solid #c8d1d8;background:white}h1{font-size:22px;margin:0 0 6px}header p{margin:0;color:#596b78}nav{display:flex;gap:12px;margin-top:12px}a{color:#126878}main{max-width:1500px;margin:auto;padding:20px 28px 48px}.warning{border-left:3px solid #b36b18;padding:9px 13px;background:#fff9ee;margin-bottom:20px}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}section{margin:26px 0}h2{font-size:17px;margin:0 0 10px}.result{background:white;border:1px solid #d1dbe1;border-radius:6px;padding:13px;min-width:0}h3{font-size:15px;margin:0 0 4px;display:flex;justify-content:space-between;gap:5px}.scores{margin:0 0 9px;color:#40535f}.scores strong{color:#172f3a}.status{font-size:11px;font-weight:600}.status.good{color:#137b56}.status.fail{color:#ad3535}.frames{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px}.frames img{width:100%;aspect-ratio:3/2;object-fit:contain;background:#edf1f4;border:1px solid #dae2e7}.issue{min-height:42px;margin:9px 0;color:#42515b;font-size:12px}.artifact{font-size:12px}@media(max-width:950px){.grid{grid-template-columns:1fr}main{padding:14px}header{padding:16px}}'''
    nav = "".join(f'<a href="#{task_id}">{task_id}</a>' for task_id in TASK_IDS)
    document = (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>多帧视觉复核</title><style>' + stylesheet + '</style></head><body>'
        '<header><h1>动画工件 · 多帧视觉复核</h1><p>12 件工件 · 36 帧 · Flash 直接识图 / V4 Pro 仅文字复核</p><nav>'
        + nav + '<a href="report.md">完整评审文字</a></nav></header><main>'
        '<div class="warning">模型分数不是最终人工质量分。五件工件文件截断；V-01 的模型排序还漏掉了腿与身体分离。请同时查看动画和完整性状态。</div>'
        + "".join(sections) + '</main></body></html>'
    )
    (OUTPUT / "index.html").write_text(document, encoding="utf-8")


def main() -> None:
    if not os.getenv("DEEPSEEK_API_KEY"):
        raise SystemExit("DEEPSEEK_API_KEY required")
    keys = [(task_id, condition) for task_id in TASK_IDS for condition in CONDITIONS]
    records: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(vision_job, task_id, condition): (task_id, condition) for task_id, condition in keys}
        for future in concurrent.futures.as_completed(futures):
            task_id, condition = futures[future]
            try:
                record = future.result()
            except Exception as exc:
                record = {"task_id": task_id, "condition": condition, "vision": {"error": str(exc)}}
            records.append(record)
            print(f"[vision] {task_id} {condition}: {record.get('vision', {}).get('parsed', {}).get('total', record.get('vision', {}).get('error', 'invalid'))}", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(pro_job, record): record for record in records}
        records = []
        for future in concurrent.futures.as_completed(futures):
            record = future.result()
            records.append(record)
            print(f"[pro-text] {record['task_id']} {record['condition']}: {record.get('pro', {}).get('parsed', {}).get('total', record.get('pro', {}).get('error', 'invalid'))}", flush=True)
    records.sort(key=lambda r: (TASK_IDS.index(r["task_id"]), CONDITIONS.index(r["condition"])))
    write_report(records)
    print(f"Saved {len(records)} reviews to {OUTPUT}")


if __name__ == "__main__":
    main()
