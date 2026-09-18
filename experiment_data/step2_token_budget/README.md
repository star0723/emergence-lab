# 第二步：相同 Token 预算对比

模型：`deepseek-ai/DeepSeek-V4-Flash`（`enable_thinking=false`）
目标预算：60,000 Token / 条件
条件：B0（单 Agent 顺序思考）/ B4（5 Agent）/ BAll（10 Agent）
上下文：私有记忆 + 显式消息，批判消息只发给生产者
评分：人工评分，不使用视觉模型

## 结论

| 条件 | 总 Token | 总调用 | 平均人工分 | 每 1k Token 质量 |
|---|---:|---:|---:|---:|
| B0 | 390,066 | 68 | 87.5 | 0.224 |
| B4 | 334,038 | 95 | 90.0 | 0.269 |
| BAll | 336,232 | 120 | 89.7 | 0.267 |

在实际 Token 接近的情况下，B4 / BAll 优于 B0；B4 与 BAll 基本持平，B4 略高。

## 文件

- `report.md`：第二步报告
- `results.json`：18 个条件的 Token、调用数、完整性、人工分
- `V-01.html` ~ `V-08.html`：左中右对比页
- `artifacts/`：18 个最终 HTML
- `calls/`：每个条件的完整调用记录
