# 第一步：相同轮数（20 次生成调用）对比

模型：`deepseek-ai/DeepSeek-V4-Flash`（`enable_thinking=false`）
条件：B0（单 Agent 20 轮）/ B4（5 Agent × 4 轮）/ BAll（10 Agent × 2 轮）
上下文：私有记忆 + 显式消息，批判消息只发给生产者
评分：人工按结构、任务正确性、动画、可读性打分，不使用视觉模型

## 结论

- 相同 20 次成功生成调用下，BAll 最省 Token，B4 次之，B0 最费。
- B0 总 Token：736,366；平均人工分 87.5
- B4 总 Token：502,084；平均人工分 91.0
- BAll 总 Token：362,773；平均人工分 89.5
- 每 1k Token 质量：BAll 0.25 > B4 0.18 > B0 0.12

## 文件

- `report.md`：完整第 1 步报告
- `results.json`：18 个条件的 Token、完整性、技术分、人工分
- `V-01.html` ~ `V-08.html`：左中右对比页
- `artifacts/`：18 个最终 HTML
- `calls/`：每个条件的 20 条完整调用记录
