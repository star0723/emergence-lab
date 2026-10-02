"""Qwen3-VL visual scoring helper for HTML/SVG artifacts."""
from __future__ import annotations

import base64
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import server  # noqa: E402

API_URL = "https://api.siliconflow.cn/v1/chat/completions"
MODEL = os.getenv("QWEN_VL_MODEL", "Qwen/Qwen3-VL-32B-Instruct")


def api_key() -> str:
    return (os.getenv("SILICONFLOW_API_KEY") or os.getenv("SF_KEY")
            or os.getenv("OPENAI_API_KEY") or "")


def capture_frames(html_text: str) -> tuple[list[str], str]:
    chrome = server.find_chrome_binary()
    if not chrome:
        return [], "未找到 Chrome/Chromium 可执行文件"
    images: list[str] = []
    with tempfile.TemporaryDirectory(prefix="visual_judge_") as tmp:
        tmp_path = Path(tmp)
        html_path = tmp_path / "artifact.html"
        html_path.write_text(html_text, encoding="utf-8")
        for index, budget in enumerate((700, 2200)):
            png = tmp_path / f"frame_{index}.png"
            ok = False
            last_error = ""
            for mode in ("old", "new"):
                ok, last_error = server._run_chrome_capture(
                    chrome, html_path, png, budget,
                    log_console=(index == 1), headless_mode=mode,
                )
                if ok:
                    break
            if not ok:
                return images, f"Chrome 截图失败：{last_error[:300]}"
            images.append(base64.b64encode(png.read_bytes()).decode())
    return images, ""


def score_html(html_text: str, rubric: str) -> dict:
    images, error = capture_frames(html_text)
    if error:
        return {"available": False, "error": error, "total": None}
    key = api_key()
    if not key:
        return {"available": False, "error": "缺少 SILICONFLOW_API_KEY / SF_KEY / OPENAI_API_KEY", "total": None}
    prompt = (
        "你是严格的视觉评审员。下面两张图是同一个 HTML/SVG 动画在不同时间点的截图。"
        "请只根据实际看到的画面评分，不要因为 HTML 能运行就给高分。\n"
        f"本题评分标准：\n{rubric}\n"
        "如果只是几何图形堆叠、看不出要求的对象，请给低分。"
        '只返回 JSON：{"structure":0,"correctness":0,"animation":0,"clarity":0,'
        '"total":0,"summary":"一句话评语"}'
    )
    content: list[dict] = [{"type": "text", "text": prompt}]
    for index, image in enumerate(images):
        content.append({"type": "text", "text": f"第 {index + 1} 帧："})
        content.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + image}})
    payload = {"model": MODEL, "messages": [{"role": "user", "content": content}],
               "max_tokens": 700, "stream": False}
    headers = {"Content-Type": "application/json", "Authorization": "Bearer " + key}
    req = urllib.request.Request(API_URL, data=json.dumps(payload).encode(), headers=headers, method="POST")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    last_error = ""
    for attempt in range(3):
        try:
            with opener.open(req, timeout=240) as resp:
                data = json.loads(resp.read().decode())
            raw = str(data["choices"][0]["message"].get("content") or "").strip()
            parsed = server.safe_json(raw)
            if not parsed:
                match = __import__("re").search(r"\{[\s\S]*\}", raw)
                parsed = server.safe_json(match.group(0)) if match else {}
            if not parsed:
                raise RuntimeError("视觉模型未返回可解析 JSON：" + raw[:300])
            for name in ("structure", "correctness", "animation", "clarity"):
                try:
                    parsed[name] = max(0.0, float(parsed.get(name) or 0))
                except (TypeError, ValueError):
                    parsed[name] = 0.0
            parsed["total"] = round(parsed["structure"] + parsed["correctness"]
                                    + parsed["animation"] + parsed["clarity"], 1)
            parsed["available"] = True
            parsed["model"] = MODEL
            parsed["raw"] = raw[:1000]
            return parsed
        except urllib.error.HTTPError as exc:
            last_error = f"HTTP {exc.code}: {exc.read().decode('utf-8', errors='replace')[:300]}"
        except Exception as exc:  # noqa: BLE001
            last_error = f"{type(exc).__name__}: {exc}"
        time.sleep(5 * (attempt + 1))
    return {"available": False, "error": last_error, "total": None}
