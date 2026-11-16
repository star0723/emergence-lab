"""Local-only, human-authored scoring for the artifact pilot.

The experiment's quality score comes exclusively from submitted human ratings.
Model grades and generic technical scores are never loaded by this service.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


PLATFORM = Path(__file__).resolve().parents[1]
PROJECT = Path(__file__).resolve().parents[4]
RESULTS = PROJECT / "实验结果" / "当前实验"
SCORES = Path(os.getenv("HUMAN_SCORES_FILE", str(RESULTS / "human_scores.json")))
ARTIFACTS = RESULTS / "artifacts"
HTML = PLATFORM / "human_score.html"
JS = PLATFORM / "human_score.js"
PORT = int(os.getenv("HUMAN_SCORE_PORT", "8772"))
LOCK = threading.Lock()
CONDITIONS = ("B0", "B4Loop", "SO-Role")
TASK_IDS = ("V-01", "V-04", "V-05", "V-06")
RUBRICS = {
    "V-01": (
        ("structure", "鹈鹕结构", 30, "长喙、喉囊、身体、翅膀、眼睛"),
        ("correctness", "自行车结构", 25, "车轮、车架、车把、坐垫、脚踏及位置关系"),
        ("animation", "动画协调", 20, "车轮与曲柄旋转、脚随踏板、身体和翅膀起伏"),
        ("clarity", "整体观感", 25, "构图、比例、清晰度"),
    ),
    "V-04": (
        ("structure", "机械部件", 25, "气缸、活塞、曲轴、气门、火花塞"),
        ("correctness", "四冲程顺序", 30, "进气、压缩、做功、排气"),
        ("animation", "动画同步", 25, "曲轴、活塞、气门和点火的联动及循环"),
        ("clarity", "标注与清晰度", 20, "当前冲程及关键部件可辨"),
    ),
    "V-05": (
        ("structure", "蚂蚁与巢穴", 20, "巢穴、食物和至少五只可辨蚂蚁"),
        ("correctness", "双路径与信息素", 25, "长短路径、释放和挥发"),
        ("animation", "短路径强化", 30, "更多蚂蚁逐渐选择较短路径"),
        ("clarity", "整体可读性", 25, "运动、路径和循环易于辨认"),
    ),
    "V-06": (
        ("structure", "节点与链路", 20, "客户端、服务端、链路"),
        ("correctness", "握手顺序", 30, "SYN → SYN-ACK → ACK 及方向"),
        ("animation", "丢包与重传", 25, "丢包、超时、重传过程"),
        ("clarity", "状态与标注", 25, "序列号、状态、ESTABLISHED 可读"),
    ),
}
TASK_BANK = json.loads((PLATFORM / "artifact_tasks.json").read_text(encoding="utf-8"))["tasks"]
TITLES = {task["id"]: task["title"] for task in TASK_BANK}
PROBLEMS = {task["id"]: task["problem"] for task in TASK_BANK}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def blind_map(task_id: str) -> dict[str, str]:
    """Stable anonymous order, different for each task."""
    ordered = sorted(CONDITIONS, key=lambda condition: hashlib.sha256(f"human-review-v1|{task_id}|{condition}".encode()).hexdigest())
    return dict(zip("ABC", ordered))


def empty_state() -> dict[str, Any]:
    return {"schema_version": 1, "source": "user_human_only", "rubric_version": "artifact-pilot-v1", "ratings": {}, "updated_at": None}


def load_state() -> dict[str, Any]:
    return json.loads(SCORES.read_text(encoding="utf-8")) if SCORES.exists() else empty_state()


def save_state(state: dict[str, Any]) -> None:
    SCORES.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=SCORES.parent, prefix=".human_scores-", suffix=".json", delete=False) as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        temp_path = Path(handle.name)
    os.replace(temp_path, SCORES)


def validate_rating(payload: Any) -> tuple[str, str, dict[str, Any]]:
    if not isinstance(payload, dict):
        raise ValueError("请求必须是对象")
    task_id = payload.get("task_id")
    blind_id = payload.get("blind_id")
    if task_id not in TASK_IDS or not isinstance(blind_id, str) or blind_id not in "ABC":
        raise ValueError("未知任务或匿名工件")
    status = payload.get("status")
    if status not in {"draft", "submitted"}:
        raise ValueError("未知评分状态")
    undeliverable = payload.get("undeliverable")
    if not isinstance(undeliverable, bool):
        raise ValueError("无法交付状态必须是布尔值")
    notes = payload.get("notes", "")
    if not isinstance(notes, str) or len(notes) > 4000:
        raise ValueError("评语过长或类型错误")
    notes = notes.strip()
    raw_dimensions = payload.get("dimensions")
    if not isinstance(raw_dimensions, dict):
        raise ValueError("四项分数必须是对象")
    dimensions: dict[str, float | None] = {}
    for key, _, cap, _ in RUBRICS[task_id]:
        value = raw_dimensions.get(key)
        if value is None or value == "":
            dimensions[key] = None
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= cap:
            raise ValueError(f"{key} 分数须在 0–{cap} 之间")
        dimensions[key] = round(float(value), 1)
    if status == "submitted":
        if len(notes) < 5:
            raise ValueError("确认评分前请写至少五个字的具体评语")
        if not undeliverable and any(value is None for value in dimensions.values()):
            raise ValueError("确认评分前请填写全部四项分数")
    score = 0.0 if undeliverable and status == "submitted" else (
        round(sum(value for value in dimensions.values() if value is not None), 1)
        if status == "submitted" else None
    )
    return task_id, blind_id, {
        "status": status,
        "undeliverable": undeliverable,
        "dimensions": dimensions,
        "notes": notes,
        "score": score,
    }


def public_state(state: dict[str, Any]) -> dict[str, Any]:
    ratings = state.get("ratings", {})
    total = len(TASK_IDS) * 3
    submitted = sum(
        ratings.get(task_id, {}).get(blind_id, {}).get("status") == "submitted"
        for task_id in TASK_IDS for blind_id in "ABC"
    )
    tasks = [
        {
            "id": task_id,
            "title": TITLES[task_id],
            "problem": PROBLEMS[task_id],
            "rubric": [{"key": key, "label": label, "max": cap, "description": description} for key, label, cap, description in RUBRICS[task_id]],
            "blind_ids": list("ABC"),
        }
        for task_id in TASK_IDS
    ]
    result = {"tasks": tasks, "ratings": ratings, "submitted": submitted, "total": total, "revealed": submitted == total}
    if submitted == total:
        result["condition_map"] = {task_id: blind_map(task_id) for task_id in TASK_IDS}
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[{utc_now()}] {fmt % args}", flush=True)

    def send_bytes(self, status: int, data: bytes, content_type: str, disposition: str | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if disposition:
            self.send_header("Content-Disposition", disposition)
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status: int, value: Any) -> None:
        self.send_bytes(status, json.dumps(value, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/":
            self.send_bytes(200, HTML.read_bytes(), "text/html; charset=utf-8")
        elif path == "/human_score.js":
            self.send_bytes(200, JS.read_bytes(), "application/javascript; charset=utf-8")
        elif path == "/api/human-review":
            with LOCK:
                self.send_json(200, public_state(load_state()))
        elif path == "/api/human-review/export":
            with LOCK:
                state = load_state()
            exported = dict(state)
            exported["condition_map"] = {task_id: blind_map(task_id) for task_id in TASK_IDS}
            self.send_bytes(200, json.dumps(exported, ensure_ascii=False, indent=2).encode("utf-8"), "application/json; charset=utf-8", 'attachment; filename="human_scores.json"')
        else:
            match = re.fullmatch(r"/artifact/(V-01|V-04|V-05|V-06)/([ABC])", path)
            if not match:
                self.send_json(404, {"error": "未找到页面"})
                return
            task_id, blind_id = match.groups()
            artifact = ARTIFACTS / f"{task_id}_{blind_map(task_id)[blind_id]}.html"
            self.send_bytes(200, artifact.read_bytes(), "text/html; charset=utf-8")

    def do_POST(self) -> None:
        if self.path != "/api/human-review":
            self.send_json(404, {"error": "未找到接口"})
            return
        origin = self.headers.get("Origin")
        allowed_origin = f"http://127.0.0.1:{PORT}"
        if origin and origin != allowed_origin:
            self.send_json(403, {"error": "仅允许本地评分页提交"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 64_000:
            self.send_json(413, {"error": "评分内容长度无效"})
            return
        try:
            payload = json.loads(self.rfile.read(length))
            task_id, blind_id, rating = validate_rating(payload)
            condition = blind_map(task_id)[blind_id]
            artifact_hash = hashlib.sha256((ARTIFACTS / f"{task_id}_{condition}.html").read_bytes()).hexdigest()
            with LOCK:
                state = load_state()
                prior = state.setdefault("ratings", {}).setdefault(task_id, {}).get(blind_id, {})
                rating.update({
                    "artifact_sha256": artifact_hash,
                    "updated_at": utc_now(),
                    "revision": prior.get("revision", 0) + 1,
                })
                state["ratings"][task_id][blind_id] = rating
                state["updated_at"] = rating["updated_at"]
                save_state(state)
                result = public_state(state)
            self.send_json(200, {"rating": rating, "submitted": result["submitted"], "total": result["total"], "revealed": result["revealed"]})
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json(400, {"error": str(exc)})


def main() -> None:
    if not all((ARTIFACTS / f"{task_id}_{condition}.html").exists() for task_id in TASK_IDS for condition in CONDITIONS):
        raise SystemExit("评分工件不齐全")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Human-only score page: http://127.0.0.1:{PORT}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
