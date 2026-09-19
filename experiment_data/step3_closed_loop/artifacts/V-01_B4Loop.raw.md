1. 需求：生成初稿框架。验收：输出含标题、章节结构、核心论点的大纲，字数≥500字。
2. 需求：内容完整性。验收：覆盖全部指定主题，无遗漏项，逻辑连贯。
3. 需求：可编辑格式。验收：交付Markdown文件，可直接导入文档工具。

验收清单：
1. HTML 含 `<!DOCTYPE html>`、`<html>`、`<head>`、`<body>`。
2. SVG 含 `<svg>` 及 `viewBox`，所有图形元素有 `x/y` 或坐标。
3. 动画含 `<animate>`/CSS `@keyframes`，触发条件明确。
4. 标签全部闭合，无未配对标签，属性引号完整。
5. 无多余空标签或未定义命名空间。

**SVG结构**：`<svg>` 含 `<defs>`（渐变/滤镜），背景层、粒子层、核心图形层。  
**关键部件**：中心发光圆环 + 环绕粒子群 + 动态光晕。  
**动画机制**：粒子沿轨道旋转（`animateTransform`），圆环脉冲缩放（`animate`），光晕透明度循环变化。

{"pass":false,"instructions":"请实现 Agent 基于现有需求文档，整合所有子模块的初步设计，产出一版完整、连贯的初稿。要求：1) 明确系统总体架构与模块划分；2) 每个模块需包含职责说明、关键接口定义及与外部模块的依赖关系；3) 补充核心数据流与关键业务流程的初步描述；4) 标注所有未决问题与待确认项，便于后续迭代。请确保文档结构清晰、术语统一，可直接作为评审基线。"}

```html
<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>鹈鹕骑自行车 · 循环动画</title>
    <style>
        body {
            margin: 0;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            background: linear-gradient(145deg, #f7f3e9 0%, #e8f0e3 100%);
            font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
        }
        .bike-card {
            background: rgba(255, 255, 255, 0.7);
            backdrop-filter: blur(2px);
            border-radius: 48px 48px 32px 32px;
            padding: 20px 30px 30px 30px;
            box-shadow: 0 20px 35px rgba(0, 0, 0, 0.15), 0 5px 12px rgba(0, 0, 0, 0.1);
        }
        svg {
            display: block;
            width: 100%;
            max-width: 700px;
            height: auto;
            overflow: visible;
        }
    </style>
</head>
<body>
<div class="bike-card">
    <!-- 内联SVG：鹈鹕骑自行车 · 循环动画 -->
    <svg viewBox="0 0 600 420" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="鹈鹕骑自行车动画">
        <defs>
            <!-- 车轮渐变 -->
            <radialGradient id="wheelGrad" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#fdfdfd"/>
                <stop offset="70%" stop-color="#d9d9d9"/>
                <stop offset="100%" stop-color="#b0b0b0"/>
            </radialGradient>
            <!-- 鹈鹕身体渐变 -->
            <linearGradient id="pelicanBody" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#ffffff"/>
                <stop offset="100%" stop-color="#f0e6d2"/>
            </linearGradient>
            <!-- 喉囊渐变 -->
            <linearGradient id="pouchGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="#ffb37e"/>
                <stop offset="100%" stop-color="#e88d5a"/>
            </linearGradient>
            <!-- 背景光晕 -->
            <radialGradient id="bgGlow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#fff9e6" stop-opacity="0.8"/>
                <stop offset="100%" stop-color="#fff9e6" stop-opacity="0"/>
            </radialGradient>
        </defs>

        <!-- 背景柔光 -->
        <circle cx="300" cy="210" r="180" fill="url(#bgGlow)"/>

        <!-- 地面阴影 -->
        <ellipse cx="300" cy="380" rx="220" ry="18" fill="#00000020"/>

        <!-- 自行车后轮 (左侧) -->
        <g transform="translate(180, 300)">
            <circle cx="0" cy="0" r="60" fill="url(#wheelGrad)" stroke="#3a3a3a" stroke-width="6"/>
            <circle cx="0" cy="0" r="12" fill="#555" stroke="#222" stroke-width="3"/>
            <!-- 辐条组 (旋转) -->
            <g>
                <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="1.2s" repeatCount="indefinite"/>
                <line x1="0" y1="-58" x2="0" y2="58" stroke="#777" stroke-width="3"/>
                <line x1="-58" y1="0" x2="58" y2="0" stroke="#777" stroke-width="3"/>
                <line x1="-41" y1="-41" x2="41" y2="41" stroke="#777" stroke-width="3"/>
                <line x1="41" y1="-41" x2="-41" y2="41" stroke="#777" stroke-width="3"/>
            </g>
        </g>

        <!-- 自行车前轮 (右侧) -->
        <g transform="translate(420, 300)">
            <circle cx="0" cy="0" r="60" fill="url(#wheelGrad)" stroke="#3a3a3a" stroke-width="6"/>
            <circle cx="0" cy="0" r="12" fill="#555" stroke="#222" stroke-width="3"/>
            <g>
                <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="1.2s" repeatCount="indefinite"/>
                <line x1="0" y1="-58" x2="0" y2="58" stroke="#777" stroke-width="3"/>
                <line x1="-58" y1="0" x2="58" y2="0" stroke="#777" stroke-width="3"/>
                <line x1="-41" y1="-41" x2="41" y2="41" stroke="#777" stroke-width="3"/>
                <line x1="41" y1="-41" x2="-41" y2="41" stroke="#777" stroke-width="3"/>
            </g>
        </g>

        <!-- 自行车车架 (主三角) -->
        <g stroke="#2b4a6f" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" fill="none">
            <!-- 下管 -->
            <line x1="180" y1="300" x2="300" y2="210"/>
            <!-- 座管 -->
            <line x1="300" y1="210" x2="260" y2="300"/>
            <!-- 上管 -->
            <line x1="300" y1="210" x2="420" y2="300"/>
            <!-- 头管 -->
            <line x1="420" y1="300" x2="380" y2="220"/>
            <!-- 前叉 -->
            <line x1="420" y1="300" x2="420" y2="240"/>
            <!-- 后下叉 -->
            <line x1="180" y1="300" x2="260" y2="300"/>
            <!-- 后上叉 -->
            <line x1="180" y1="300" x2="300" y2="210"/>
        </g>

        <!-- 车把 -->
        <g stroke="#2b4a6f" stroke-width="7" stroke-linecap="round" fill="none">
            <line x1="380" y1="220" x2="360" y2="200"/>
            <line x1="360" y1="200" x2="400" y2="190"/>
            <line x1="400" y1="190" x2="410" y2="205"/>
        </g>

        <!-- 坐垫 -->
        <ellipse cx="295" cy="195" rx="28" ry="12" fill="#3d2b1f" stroke="#1f140e" stroke-width="2"/>

        <!-- 脚踏曲柄 (五通位置) -->
        <g transform="translate(260, 300)">
            <!-- 曲柄盘 (旋转) -->
            <g>
                <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="1.2s" repeatCount="indefinite"/>
                <circle cx="0" cy="0" r="26" fill="none" stroke="#555" stroke-width="5"/>
                <!-- 曲柄臂 + 脚踏 -->
                <line x1="0" y1="0" x2="0" y2="-26" stroke="#333" stroke-width="7" stroke-linecap="round"/>
                <rect x="-8" y="-34" width="16" height="8" rx="3" fill="#444"/>
                <line x1="0" y1="0" x2="0" y2="26" stroke="#333" stroke-width="7" stroke-linecap="round"/>
                <rect x="-8" y="26" width="16" height="8" rx="3" fill="#444"/>
            </g>
        </g>

        <!-- 链条示意 (简单) -->
        <path d="M 180 300 L 260 300 L 260 326 L 180 326 Z" fill="#888" opacity="0.2"/>

        <!-- ========== 鹈鹕 ========== -->
        <g transform="translate(300, 145)">
            <!-- 身体 (带起伏动画) -->
            <g>
                <animateTransform attributeName="transform" type="translate" values="0 0; 0 -5; 0 0; 0 5; 0 0" dur="1.2s" repeatCount="indefinite"/>
                <!-- 躯干 -->
                <ellipse cx="0" cy="20" rx="38" ry="28" fill="url(#pelicanBody)" stroke="#b89a7a" stroke-width="2.5"/>
                <!-- 尾羽 -->
                <path d="M -30 20 Q -50 10 -55 28 Q -40 32 -30 30" fill="#e8d9c5" stroke="#b89a7a" stroke-width="2"/>
                <!-- 翅膀 (动态起伏) -->
                <g>
                    <animateTransform attributeName="transform" type="rotate" values="-8 0 20; 8 0 20; -8 0 20" dur="1.2s" repeatCount="indefinite"/>
                    <path d="M -10 12 Q -35 -8 -45 5 Q -30 18 -5 22" fill="#f5eee0" stroke="#b89a7a" stroke-width="2.5"/>
                </g>
                <!-- 翅膀 (另一侧，略影) -->
                <path d="M 10 12 Q 30 -5 40 8 Q 25 18 8 22" fill="#e0d2be" stroke="#b89a7a" stroke-width="2" opacity="0.7"/>
            </g>

            <!-- 头部 + 长喙 + 喉囊 (独立于身体起伏，但随身体轻微移动) -->
            <g>
                <animateTransform attributeName="transform" type="translate" values="0 0; 0 -3; 0 0; 0 3; 0 0" dur="1.2s" repeatCount="indefinite"/>
                <!-- 头 -->
                <circle cx="28" cy="-8" r="18" fill="#fdfaf5" stroke="#b89a7a" stroke-width="2.5"/>
                <!-- 眼睛 -->
                <circle cx="34" cy="-12" r="4.5" fill="#1a1a1a"/>
                <circle cx="35.5" cy="-13" r="1.5" fill="white"/>
                <!-- 长喙 (上喙) -->
                <path d="M 44 -10 Q 70 -14 88 -8 Q 72 -4 46 -4" fill="#f5d9b0" stroke="#b89a7a" stroke-width="2"/>
                <!-- 喉囊 (下喙 + 囊) -->
                <path d="M 44 -4 Q 68 0 78 8 Q 68 18 50 14 Q 44 8 44 -4" fill="url(#pouchGrad)" stroke="#d68f5a" stroke-width="2"/>
                <!-- 喉囊褶皱 -->
                <path d="M 50 4 Q 60 8 72 10" fill="none" stroke="#c97e4a" stroke-width="1.5" opacity="0.6"/>
                <!-- 头顶小羽冠 -->
                <path d="M 22 -20 Q 28 -30 34 -24 Q 30 -18 26 -18" fill="#f0e2cc" stroke="#b89a7a" stroke-width="1.5"/>
            </g>
        </g>

        <!-- 动态小元素：车轮扬起的尘土 (循环) -->
        <g fill="#d4c9b0" opacity="0.5">
            <circle cx="150" cy="360" r="5">
                <animate attributeName="cy" values="360;340;360" dur="1.2s" repeatCount="indefinite"/>
                <animate attributeName="opacity" values="0.5;0;0.5" dur="1.2s" repeatCount="indefinite"/>
            </circle>
            <circle cx="460" cy="355" r="4">
                <animate attributeName="cy" values="355;335;355" dur="1.2s" repeatCount="indefinite"/>
                <animate attributeName="opacity" values="0.4;0;0.4" dur="1.2s" repeatCount="indefinite"/>
            </circle>
            <circle cx="170" cy="370" r="3">
                <animate attributeName="cy" values="370;350;370" dur="1.2s" repeatCount="indefinite"/>
                <animate attributeName="opacity" values="0.3;0;0.3" dur="1.2s" repeatCount="indefinite"/>
            </circle>
        </g>

        <!-- 装饰小草 (静态) -->
        <g stroke="#6b8e4e" stroke-width="2.5" stroke-linecap="round" fill="none">
            <path d="M 120 380 Q 125 365 130 380"/>
            <path d="M 480 380 Q 485 360 490 380"/>
            <path d="M 520 380 Q 525 368 530 380"/>
        </g>
    </svg>
</div>
</body>
</html>
```

{"pass":true,"instructions":""}

最关键问题：自行车链条未形成闭环。当前链条路径 `M 180 300 L 260 300 L 260 326 L 180 326 Z` 缺少与后轮、曲柄盘的连接，视觉上断裂。建议改为沿后轮与曲柄盘外缘的闭合路径，并添加旋转动画。

建议将鹈鹕身体与头部分组，统一应用同一套上下起伏动画，并让翅膀旋转与脚踏曲柄旋转同步。目前身体和头部各自独立动画，节奏不一致，导致整体动作割裂，削弱了骑行的连贯感。

检查完毕，发现以下具体缺陷：

1. **SVG 中 `animateTransform` 的 `values` 属性格式错误**（翅膀动画）：`values="-8 0 20; 8 0 20; -8 0 20"` 中，旋转动画的 `values` 应为单个角度值（如 `-8; 8; -8`），而非包含坐标的三元组，这会导致该动画无法正确执行。

2. **链条示意路径未闭合且无填充色**：`<path d="M 180 300 L 260 300 L 260 326 L 180 326 Z" fill="#888" opacity="0.2"/>` 虽以 `Z` 闭合，但 `fill` 颜色与 `opacity` 组合在浅色背景下几乎不可见，且缺少 `stroke` 定义，视觉上链条元素不完整。

3. **缺少 `xmlns:xlink` 命名空间声明**：虽然当前未使用 `xlink:href`，但若后续扩展或某些解析器严格校验时，SVG 内未声明该命名空间可能导致兼容性问题（属潜在缺陷，非当前致命错误）。