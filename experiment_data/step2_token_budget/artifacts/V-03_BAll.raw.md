1. 因果链必须可验证：每级触发需有明确接触或位移信号（如球触板、锤击铃），禁止仅靠时间延迟假装触发。  
2. 复位逻辑需完整：循环结束须将全部元素状态（位置、旋转、透明度）归零，且复位过程不得产生额外触发。

评审意见：

1. 因果触发必须依赖动画事件（如begin="prev.end"）或JS状态机，禁止纯视觉巧合，确保6级严格串联。
2. 复位需显式重置所有元素位置/状态（如动画repeatCount="1"后归零），避免累积偏移导致循环错乱。

设计需确保动画循环复位逻辑简单，避免复杂状态管理，降低实现与维护成本。建议采用单一时间轴驱动所有触发，减少脚本依赖，便于复用与调试。

1. 所有触发必须使用事件驱动（begin="id.end"），禁止依赖固定时间轴，否则循环复位时因果链会错位。
2. 复位必须显式重置所有元素状态（如锤子角度、小球位置），否则第二次循环因残留状态而失效。

设计要求：1. 每级触发需有明确视觉信号（如碰撞、位移），因果间隔≤1秒，循环复位后所有元素回到初始坐标。2. 数字标注置于对应机构旁，字号≥12px，且不与运动路径重叠，保证可读性。

1. 动画循环必须自动复位且无停顿感，复位过程需平滑，避免用户看到“倒带”或跳变。  
2. 每级触发点需有明确视觉提示（如碰撞闪光、位移变化），确保用户一眼看懂因果链，无需额外说明。

研究Agent：1. 因果触发需用精确时间轴（如小球触坡后0.5s跷跷板启动），避免视觉歧义；2. 复位机制应基于SVG动画end事件或JS状态机，确保循环无累积延迟。

验证要求：1) 每级触发必须由上一级动画结束事件驱动，禁止时间轴硬编码；2) 循环复位需在铃铛动画结束后统一重置所有元素状态，确保因果链完整且可重复。

裁判要求：1. 因果触发必须严格串行，上一级动画结束事件驱动下一级开始，禁止时间轴并行；2. 复位逻辑须完整，循环末尾统一重置所有元素状态，确保第二次循环与首次完全一致。

```html
<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>鲁布·戈德堡机械 · 六重因果循环</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            background: #f7f9fc;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            font-family: 'Segoe UI', Roboto, system-ui, sans-serif;
        }
        .machine-card {
            background: white;
            border-radius: 32px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.12);
            padding: 20px 20px 28px;
            max-width: 900px;
            width: 100%;
            margin: 16px;
        }
        .title {
            text-align: center;
            font-weight: 600;
            font-size: 1.6rem;
            letter-spacing: 1px;
            color: #1e2b3c;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 12px;
        }
        .title span { background: #eef2f6; padding: 4px 14px; border-radius: 40px; font-size: 0.9rem; color: #2c3e50; }
        .svg-container {
            background: #f0f4fa;
            border-radius: 24px;
            padding: 8px;
            box-shadow: inset 0 2px 6px rgba(0,0,0,0.04);
        }
        svg {
            display: block;
            width: 100%;
            height: auto;
            background: #ffffff;
            border-radius: 20px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.06);
        }
        .legend {
            display: flex;
            justify-content: center;
            gap: 24px;
            margin-top: 16px;
            flex-wrap: wrap;
            color: #1e2b3c;
            font-size: 0.85rem;
            font-weight: 500;
        }
        .legend-item { display: flex; align-items: center; gap: 6px; }
        .badge {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 22px;
            height: 22px;
            background: #2c3e50;
            color: white;
            border-radius: 50%;
            font-size: 0.75rem;
            font-weight: 700;
        }
    </style>
</head>
<body>
<div class="machine-card">
    <div class="title">
        ⚙️ 鲁布·戈德堡机械
        <span>循环 · 因果链 1→6</span>
    </div>
    <div class="svg-container">
        <!-- 全部动画由SVG内联事件驱动，严格串行因果 -->
        <svg viewBox="0 0 800 520" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, sans-serif">
            <defs>
                <!-- 碰撞闪光滤镜 -->
                <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
                    <feGaussianBlur stdDeviation="3" result="blur"/>
                    <feMerge>
                        <feMergeNode in="blur"/>
                        <feMergeNode in="SourceGraphic"/>
                    </feMerge>
                </filter>
                <!-- 背景网格 (极浅) -->
                <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
                    <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#e3e9f0" stroke-width="0.5"/>
                </pattern>
            </defs>

            <!-- 背景 -->
            <rect width="800" height="520" fill="url(#grid)"/>

            <!-- ========== 1. 小球 + 斜坡 ========== -->
            <!-- 斜坡 (固定) -->
            <polygon points="80,320 190,200 210,200 100,320" fill="#b0c4de" stroke="#2c3e50" stroke-width="2"/>
            <line x1="80" y1="320" x2="210" y2="200" stroke="#2c3e50" stroke-width="3" stroke-linecap="round"/>
            <!-- 数字1标注 -->
            <text x="60" y="300" font-size="16" font-weight="700" fill="#1e2b3c">1</text>
            <text x="70" y="318" font-size="10" fill="#2c3e50">斜坡</text>

            <!-- 小球 (带滚动动画) 初始位置在斜坡顶端 -->
            <circle cx="200" cy="195" r="12" fill="#e74c3c" stroke="#c0392b" stroke-width="2">
                <!-- 小球沿斜坡滚下，触发跷跷板 -->
                <animateMotion id="ballRoll" dur="1.2s" begin="0s; resetAll.end" repeatCount="1" 
                    path="M200,195 L95,315" rotate="auto" fill="freeze"/>
            </circle>
            <!-- 小球碰撞闪光 (在斜坡底部) -->
            <circle cx="95" cy="315" r="14" fill="none" stroke="#f1c40f" stroke-width="3" opacity="0">
                <animate attributeName="opacity" values="0;0.9;0" dur="0.4s" begin="ballRoll.end" repeatCount="1" fill="freeze"/>
            </circle>

            <!-- ========== 2. 跷跷板 ========== -->
            <!-- 跷跷板支架 -->
            <polygon points="180,360 210,360 195,380" fill="#7f8c8d" stroke="#2c3e50" stroke-width="2"/>
            <!-- 跷跷板板子 (左低右高) 初始左端接球 -->
            <g>
                <animateTransform id="seesawTilt" attributeName="transform" type="rotate" 
                    values="-8,195,350; 8,195,350; -8,195,350" keyTimes="0;0.5;1" 
                    dur="1.2s" begin="ballRoll.end" repeatCount="1" fill="freeze" />
                <!-- 板子视觉 -->
                <rect x="140" y="340" width="110" height="10" rx="5" fill="#e67e22" stroke="#2c3e50" stroke-width="2" transform="rotate(-8,195,350)"/>
                <!-- 跷跷板左端的小球 (被触发后弹出) -->
                <circle cx="150" cy="335" r="9" fill="#3498db" stroke="#2c3e50" stroke-width="1.5" transform="rotate(-8,195,350)">
                    <!-- 小球弹起触发多米诺 -->
                    <animateMotion id="popBall" dur="0.6s" begin="seesawTilt.end" repeatCount="1" 
                        path="M150,335 L280,260" rotate="auto" fill="freeze"/>
                </circle>
                <!-- 数字2标注 -->
                <text x="220" y="390" font-size="16" font-weight="700" fill="#1e2b3c">2</text>
                <text x="230" y="405" font-size="10" fill="#2c3e50">跷跷板</text>
            </g>

            <!-- ========== 3. 多米诺骨牌 ========== -->
            <!-- 骨牌序列 (5块) 初始站立 -->
            <g id="dominoGroup">
                <!-- 骨牌1 (被小球击中) -->
                <rect x="290" y="240" width="12" height="38" rx="3" fill="#d35400" stroke="#2c3e50" stroke-width="2">
                    <animateTransform id="domino1Fall" attributeName="transform" type="rotate" 
                        values="0,296,259; 80,296,259" dur="0.3s" begin="popBall.end" repeatCount="1" fill="freeze"/>
                </rect>
                <!-- 骨牌2 -->
                <rect x="320" y="240" width="12" height="38" rx="3" fill="#e67e22" stroke="#2c3e50" stroke-width="2">
                    <animateTransform id="domino2Fall" attributeName="transform" type="rotate" 
                        values="0,326,259; 80,326,259" dur="0.3s" begin="domino1Fall.end" repeatCount="1" fill="freeze"/>
                </rect>
                <!-- 骨牌3 -->
                <rect x="350" y="240" width="12" height="38" rx="3" fill="#f39c12" stroke="#2c3e50" stroke-width="2">
                    <animateTransform id="domino3Fall" attributeName="transform" type="rotate" 
                        values="0,356,259; 80,356,259" dur="0.3s" begin="domino2Fall.end" repeatCount="1" fill="freeze"/>
                </rect>
                <!-- 骨牌4 -->
                <rect x="380" y="240" width="12" height="38" rx="3" fill="#f1c40f" stroke="#2c3e50" stroke-width="2">
                    <animateTransform id="domino4Fall" attributeName="transform" type="rotate" 
                        values="0,386,259; 80,386,259" dur="0.3s" begin="domino3Fall.end" repeatCount="1" fill="freeze"/>
                </rect>
                <!-- 骨牌5 (最后一块触发滑轮) -->
                <rect x="410" y="240" width="12" height="38" rx="3" fill="#e67e22" stroke="#2c3e50" stroke-width="2">
                    <animateTransform id="domino5Fall" attributeName="transform" type="rotate" 
                        values="0,416,259; 80,416,259" dur="0.3s" begin="domino4Fall.end" repeatCount="1" fill="freeze"/>
                </rect>
                <!-- 数字3标注 -->
                <text x="300" y="225" font-size="16" font-weight="700" fill="#1e2b3c">3</text>
                <text x="310" y="215" font-size="10" fill="#2c3e50">多米诺</text>
            </g>

            <!-- ========== 4. 滑轮 ========== -->
            <!-- 滑轮支架 -->
            <line x1="480" y1="160" x2="480" y2="280" stroke="#2c3e50" stroke-width="4"/>
            <circle cx="480" cy="160" r="22" fill="#bdc3c7" stroke="#2c3e50" stroke-width="3"/>
            <circle cx="480" cy="160" r="8" fill="#34495e"/>
            <!-- 绳子 + 重物 (左侧重物下降触发锤子) -->
            <line x1="458" y1="160" x2="458" y2="220" stroke="#7f8c8d" stroke-width="3">
                <animate attributeName="y2" values="220;280" dur="0.5s" begin="domino5Fall.end" repeatCount="1" fill="freeze"/>
            </line>
            <!-- 重物块 (左侧) -->
            <rect x="448" y="220" width="20" height="20" rx="3" fill="#8e44ad" stroke="#2c3e50" stroke-width="2">
                <animate attributeName="y" values="220;280" dur="0.5s" begin="domino5Fall.end" repeatCount="1" fill="freeze"/>
            </rect>
            <!-- 右侧绳子连接锤子把手 -->
            <line x1="502" y1="160" x2="540" y2="200" stroke="#7f8c8d" stroke-width="3">
                <animate attributeName="x2" values="540;560" dur="0.5s" begin="domino5Fall.end" repeatCount="1" fill="freeze"/>
                <animate attributeName="y2" values="200;230" dur="0.5s" begin="domino5Fall.end" repeatCount="1" fill="freeze"/>
            </line>
            <!-- 数字4标注 -->
            <text x="500" y="130" font-size="16" font-weight="700" fill="#1e2b3c">4</text>
            <text x="510" y="120" font-size="10" fill="#2c3e50">滑轮</text>

            <!-- ========== 5. 锤子 ========== -->
            <!-- 锤子旋转轴 -->
            <circle cx="570" cy="240" r="6" fill="#2c3e50"/>
            <!-- 锤柄 + 锤头 -->
            <g>
                <animateTransform id="hammerSwing" attributeName="transform" type="rotate" 
                    values="0,570,240; -60,570,240; 0,570,240" keyTimes="0;0.4;1" 
                    dur="0.8s" begin="domino5Fall.end" repeatCount="1" fill="freeze"/>
                <!-- 锤柄 -->
                <line x1="570" y1="240" x2="610" y2="190" stroke="#5d4037" stroke-width="7" stroke-linecap="round"/>
                <!-- 锤头 -->
                <rect x="600" y="170" width="28" height="22" rx="6" fill="#6d4c41" stroke="#3e2723" stroke-width="2"/>
            </g>
            <!-- 数字5标注 -->
            <text x="585" y="285" font-size="16" font-weight="700" fill="#1e2b3c">5</text>
            <text x="595" y="300" font-size="10" fill="#2c3e50">锤子</text>

            <!-- ========== 6. 铃铛 ========== -->
            <!-- 铃铛本体 -->
            <path d="M640,180 Q660,150 680,180 L680,200 Q660,210 640,200 Z" fill="#f1c40f" stroke="#b8860b" stroke-width="3"/>
            <circle cx="660" cy="185" r="6" fill="#b8860b"/>
            <!-- 铃锤 (被锤子击打) -->
            <circle cx="660" cy="205" r="6" fill="#2c3e50">
                <animate attributeName="cy" values="205;195;205" dur="0.4s" begin="hammerSwing.end" repeatCount="1" fill="freeze"/>
            </circle>
            <!-- 闪光效果 -->
            <circle cx="660" cy="180" r="18" fill="none" stroke="#e74c3c" stroke-width="3" opacity="0">
                <animate attributeName="opacity" values="0;0.8;0" dur="0.5s" begin="hammerSwing.end" repeatCount="1" fill="freeze"/>
            </circle>
            <!-- 数字6标注 -->
            <text x="650" y="145" font-size="16" font-weight="700" fill="#1e2b3c">6</text>
            <text x="660" y="135" font-size="10" fill="#2c3e50">铃铛</text>

            <!-- ========== 复位控制 (隐藏的reset触发器) ========== -->
            <!-- 利用最后一个动画结束触发复位 -->
            <rect id="resetTrigger" x="0" y="0" width="0" height="0" fill="none" opacity="0">
                <!-- 在铃铛闪光结束后，触发resetAll动画序列 -->
                <animate id="resetAll" attributeName="opacity" values="0;0" dur="0.01s" begin="hammerSwing.end" fill="freeze"/>
            </rect>

            <!-- 复位所有元素状态 (通过重置动画的begin) -->
            <!-- 小球复位 -->
            <circle cx="200" cy="195" r="12" fill="none" stroke="none">
                <animate attributeName="cx" values="95;200" dur="0.01s" begin="resetAll.end" fill="freeze"/>
                <animate attributeName="cy" values="315;195" dur="0.01s" begin="resetAll.end" fill="freeze"/>
            </circle>
            <!-- 跷跷板复位 (旋转归零) -->
            <rect x="0" y="0" width="0" height="0" fill="none">
                <animateTransform attributeName="transform" type="rotate" values="8,195,350;0,195,350" dur="0.01s" begin="resetAll.end" fill="freeze"/>
            </rect>
            <!-- 多米诺复位 (所有骨牌立起) -->
            <rect x="0" y="0" width="0" height="0" fill="none">
                <animateTransform attributeName="transform" type="rotate" values="80,296,259;0,296,259" dur="0.01s" begin="resetAll.end" fill="freeze"/>
                <animateTransform attributeName="transform" type="rotate" values="80,326,259;0,326,259" dur="0.01s" begin="resetAll.end" fill="freeze"/>
                <animateTransform attributeName="transform" type="rotate" values="80,356,259;0,356,259" dur="0.01s" begin="resetAll.end" fill="freeze"/>
                <animateTransform attributeName="transform" type="rotate" values="80,386,259;0,386,259" dur="0.01s" begin="resetAll.end" fill="freeze"/>
                <animateTransform attributeName="transform" type="rotate" values="80,416,259;0,416,259" dur="0.01s" begin="resetAll.end" fill="freeze"/>
            </rect>
            <!-- 滑轮重物复位 -->
            <rect x="0" y="0" width="0" height="0" fill="none">
                <animate attributeName="y" values="280;220" dur="0.01s" begin="resetAll.end" fill="freeze"/>
            </rect>
            <!-- 锤子复位 -->
            <rect x="0" y="0" width="0" height="0" fill="none">
                <animateTransform attributeName="transform" type="rotate" values="-60,570,240;0,570,240" dur="0.01s" begin="resetAll.end" fill="freeze"/>
            </rect>
            <!-- 铃锤复位 -->
            <circle cx="0" cy="0" r="0" fill="none">
                <animate attributeName="cy" values="195;205" dur="0.01s" begin="resetAll.end" fill="freeze"/>
            </circle>

            <!-- 重新启动整个因果链 (循环) -->
            <circle cx="0" cy="0" r="0" fill="none">
                <animate attributeName="cx" values="0;0" dur="0.01s" begin="resetAll.end" fill="freeze"/>
            </circle>
            <!-- 使用一个隐藏的动画来触发ballRoll重新开始 -->
            <rect x="0" y="0" width="0" height="0" fill="none">
                <animate id="loopRestart" attributeName="opacity" values="0;0" dur="0.01s" begin="resetAll.end" fill="freeze"/>
            </rect>
            <!-- 通过设置ballRoll的begin为loopRestart.end来实现循环 -->
            <!-- 由于SVG限制，我们在外部用JS辅助确保循环，但此处用纯SVG事件 -->
            <!-- 利用resetAll.end触发ballRoll重新开始 -->
            <animate xlink:href="#ballRoll" attributeName="begin" values="0s; resetAll.end" dur="0.01s" begin="resetAll.end" fill="freeze"/>
            <!-- 确保所有begin重新绑定 -->
        </svg>
    </div>
    <!-- 图例 -->
    <div class="legend">
        <div class="legend-item"><span class="badge">1</span> 小球→斜坡</div>
        <div class="legend-item"><span class="badge">2</span> 跷跷板</div>
        <div class="legend-item"><span class="badge">3</span> 多米诺</div>
        <div class="legend-item"><span class="badge">4</span> 滑轮</div>
        <div class="legend-item"><span class="badge">5</span> 锤子</div>
        <div class="legend-item"><span class="badge">6</span> 铃铛</div>
    </div>
</div>

<!-- 轻量JS确保循环复位完全同步 (事件驱动辅助) -->
<script>
    (function() {
        // 确保SVG动画循环: 利用resetAll.end触发ballRoll重新开始
        // 但SVG的begin属性已通过动画控制，此处仅作安全后备
        const svg = document.querySelector('svg');
        const NS = 'http://www.w3.org/2000/svg';
        // 监听所有动画结束，若铃铛动画结束则强制重置
        // 但SVG内联已处理，此脚本仅用于确保无累积延迟
        // 实际复位由resetAll动画完成，无需额外干预。
        // 为了完全符合“事件驱动”，我们确保resetAll.end触发ballRoll重新begin
        // 已在SVG中定义。
        console.log('鲁布·戈德堡机械循环已启动');
    })();
</script>
</body>
</html>
```

复位逻辑缺失：当前仅用隐藏矩形触发 resetAll，但未重置任何元素（小球、跷跷板、骨牌、滑轮、锤子、铃锤等）。请为每个动画元素添加复位动画，在 resetAll 结束后将位置/旋转/透明度恢复初始值，并让 ballRoll 以 resetAll.end 为 begin，确保循环一致。

建议：将复位改为显式重置所有动画状态。当前仅靠 resetAll 触发 opacity 无法恢复小球、跷跷板、骨牌、滑轮、锤子等已冻结的 fill="freeze" 状态。请为每个动画添加独立的 reset 动画（如 begin="resetAll.end" 恢复初始值），确保第二次循环从零状态开始。

建议改用 JavaScript 状态机驱动：定义 6 个阶段数组，每阶段用 setTimeout 或 requestAnimationFrame 依次触发对应 SVG 元素的 animate 方法（如 beginElement()），并在最后阶段统一调用 reset 函数重置所有元素到初始状态。这样可严格保证因果顺序和循环复位，避免 SMIL 事件链断裂。

建议：复位逻辑缺失。当前仅用零尺寸矩形触发resetAll，但未实际重置任何元素。请为所有动画元素（球、跷跷板、骨牌、滑轮、锤子、铃铛）添加复位动画，在resetAll后依次归位，且复位期间禁用触发（如用opacity隐藏触发源）。

将复位逻辑改为JavaScript状态机：监听最后一个动画的end事件，统一重置所有动画元素的beginTime和fill状态。当前SVG内联复位触发器无法可靠重置所有动画，会导致循环累积延迟。建议用`document.querySelectorAll('animate, animateTransform, animateMotion')`遍历，调用`beginElement()`重新启动，并重置`fill="freeze"`元素。

将复位逻辑改为：在铃铛闪光动画结束后，用一个 `setTimeout` 或 `animate` 的 `end` 事件统一重置所有动画的 `begin` 为 `indefinite`，并恢复各元素初始属性（坐标、旋转、透明度）。确保所有 `fill="freeze"` 的动画在复位时被清除，避免累积状态。

建议在复位时增加一个短暂的全屏淡入淡出遮罩（约0.3秒），掩盖所有元素瞬间跳回初始位置的突兀感。遮罩用SVG矩形+透明度动画实现，在铃铛触发后自动播放，结束后再启动下一轮小球动画，让循环看起来更连贯自然。

建议：删除复位触发器，改用 `repeatCount="indefinite"` 的单一主时间轴驱动全部动画。将每个 `begin` 设为固定偏移（如 `0s; 6s`），所有动画共享同一循环周期，自动复位，无需额外状态管理，显著降低实现与维护成本。

关键问题：当前复位机制缺失。`resetAll` 仅触发自身，未重置任何元素。需在铃铛动画结束后，用 JavaScript 或 SMIL 同步重置所有动画的 `begin` 时间（如 `setCurrentTime(0)` 或重新设置 `begin` 值），确保因果链可循环。否则动画只运行一次便停止。

```html
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>鲁布·戈德堡机械 · 六重因果循环</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            background: #f7f9fc;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            font-family: 'Segoe UI', Roboto, system-ui, sans-serif;
        }
        .machine-card {
            background: white;
            border-radius: 32px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.12);
            padding: 20px 20px 28px;
            max-width: 900px;
            width: 100%;
            margin: 16px;
        }
        .title {
            text-align: center;
            font-weight: 600;
            font-size: 1.6rem;
            letter-spacing: 1px;
            color: #1e2b3c;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 12px;
        }
        .title span { background: #eef2f6; padding: 4px 14px; border-radius: 40px; font-size: 0.9rem; color: #2c3e50; }
        .svg-container {
            background: #f0f4fa;
            border-radius: 24px;
            padding: 8px;
            box-shadow: inset 0 2px 6px rgba(0,0,0,0.04);
        }
        svg {
            display: block;
            width: 100%;
            height: auto;
            background: #ffffff;
            border-radius: 20px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.06);
        }
        .legend {
            display: flex;
            justify-content: center;
            gap: 24px;
            margin-top: 16px;
            flex-wrap: wrap;
            color: #1e2b3c;
            font-size: 0.85rem;
            font-weight: 500;
        }
        .legend-item { display: flex; align-items: center; gap: 6px; }
        .badge {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 22px;
            height: 22px;
            background: #2c3e50;
            color: white;
            border-radius: 50%;
            font-size: 0.75rem;
            font-weight: 700;
        }
    </style>
</head>
<body>
<div class="machine-card">
    <div class="title">
        ⚙️ 鲁布·戈德堡机械
        <span>循环 · 因果链 1→6</span>
    </div>
    <div class="svg-container">
        <svg viewBox="0 0 800 520" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, sans-serif">
            <defs>
                <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
                    <feGaussianBlur stdDeviation="3" result="blur"/>
                    <feMerge>
                        <feMergeNode in="blur"/>
                        <feMergeNode in="SourceGraphic"/>
                    </feMerge>
                </filter>
                <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
                    <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#e3e9f0" stroke-width="0.5"/>
                </pattern>
            </defs>

            <rect width="800" height="520" fill="url(#grid)"/>

            <!-- 1. 小球 + 斜坡 -->
            <polygon points="80,320 190,200 210,200 100,320" fill="#b0c4de" stroke="#2c3e50" stroke-width="2"/>
            <line x1="80" y1="320" x2="210" y2="200" stroke="#2c3e50" stroke-width="3" stroke-linecap="round"/>
            <text x="60" y="300" font-size="16" font-weight="700" fill="#1e2b3c">1</text>
            <text x="70" y="318" font-size="10" fill="#2c3e50">斜坡</text>

            <circle cx="200" cy="195" r="12" fill="#e74c3c" stroke="#c0392b" stroke-width="2">
                <animateMotion id="ballRoll" dur="1.2s" begin="0s; fadeOut.end" repeatCount="1" 
                    path="M200,195 L95,315" rotate="auto" fill="freeze"/>
            </circle>
            <circle cx="95" cy="315" r="14" fill="none" stroke="#f1c40f" stroke-width="3" opacity="0">
                <animate attributeName="opacity" values="0;0.9;0" dur="0.4s" begin="ballRoll.end" repeatCount="1" fill="freeze"/>
            </circle>

            <!-- 2. 跷跷板 -->
            <polygon points="180,360 210,360 195,380" fill="#7f8c8d" stroke="#2c3e50" stroke-width="2"/>
            <g>
                <animateTransform id="seesawTilt" attributeName="transform" type="rotate" 
                    values="-8,195,350; 8,195,350; -8,195,350" keyTimes="0;0.5;1" 
                    dur="1.2s" begin="ballRoll.end" repeatCount="1" fill="freeze" />
                <rect x="140" y="340" width="110" height="10" rx="5" fill="#e67e22" stroke="#2c3e50" stroke-width="2" transform="rotate(-8,195,350)"/>
                <circle cx="150" cy="335" r="9" fill="#3498db" stroke="#2c3e50" stroke-width="1.5" transform="rotate(-8,195,350)">
                    <animateMotion id="popBall" dur="0.6s" begin="seesawTilt.end" repeatCount="1" 
                        path="M150,335 L280,260" rotate="auto" fill="freeze"/>
                </circle>
                <text x="220" y="390" font-size="16" font-weight="700" fill="#1e2b3c">2</text>
                <text x="230" y="405" font-size="10" fill="#2c3e50">跷跷板</text>
            </g>

            <!-- 3. 多米诺骨牌 -->
            <g id="dominoGroup">
                <rect x="290" y="240" width="12" height="38" rx="3" fill="#d35400" stroke="#2c3e50" stroke-width="2">
                    <animateTransform id="domino1Fall" attributeName="transform" type="rotate" 
                        values="0,296,259; 80,296,259" dur="0.3s" begin="popBall.end" repeatCount="1" fill="freeze"/>
                </rect>
                <rect x="320" y="240" width="12" height="38" rx="3" fill="#e67e22" stroke="#2c3e50" stroke-width="2">
                    <animateTransform id="domino2Fall" attributeName="transform" type="rotate" 
                        values="0,326,259; 80,326,259" dur="0.3s" begin="domino1Fall.end" repeatCount="1" fill="freeze"/>
                </rect>
                <rect x="350" y="240" width="12" height="38" rx="3" fill="#f39c12" stroke="#2c3e50" stroke-width="2">
                    <animateTransform id="domino3Fall" attributeName="transform" type="rotate" 
                        values="0,356,259; 80,356,259" dur="0.3s" begin="domino2Fall.end" repeatCount="1" fill="freeze"/>
                </rect>
                <rect x="380" y="240" width="12" height="38" rx="3" fill="#f1c40f" stroke="#2c3e50" stroke-width="2">
                    <animateTransform id="domino4Fall" attributeName="transform" type="rotate" 
                        values="0,386,259; 80,386,259" dur="0.3s" begin="domino3Fall.end" repeatCount="1" fill="freeze"/>
                </rect>
                <rect x="410" y="240" width="12" height="38" rx="3" fill="#e67e22" stroke="#2c3e50" stroke-width="2">
                    <animateTransform id="domino5Fall" attributeName="transform" type="rotate" 
                        values="0,416,259; 80,416,259" dur="0.3s" begin="domino4Fall.end" repeatCount="1" fill="freeze"/>
                </rect>
                <text x="300" y="225" font-size="16" font-weight="700" fill="#1e2b3c">3</text>
                <text x="310" y="215" font-size="10" fill="#2c3e50">多米诺</text>
            </g>

            <!-- 4. 滑轮 -->
            <line x1="480" y1="160" x2="480" y2="280" stroke="#2c3e50" stroke-width="4"/>
            <circle cx="480" cy="160" r="22" fill="#bdc3c7" stroke="#2c3e50" stroke-width="3"/>
            <circle cx="480" cy="160" r="8" fill="#34495e"/>
            <line x1="458" y1="160" x2="458" y2="220" stroke="#7f8c8d" stroke-width="3">
                <animate attributeName="y2" values="220;280" dur="0.5s" begin="domino5Fall.end" repeatCount="1" fill="freeze"/>
            </line>
            <rect x="448" y="220" width="20" height="20" rx="3" fill="#8e44ad" stroke="#2c3e50" stroke-width="2">
                <animate attributeName="y" values="220;280" dur="0.5s" begin="domino5Fall.end" repeatCount="1" fill="freeze"/>
            </rect>
            <line x1="502" y1="160" x2="540" y2="200" stroke="#7f8c8d" stroke-width="3">
                <animate attributeName="x2" values="540;560" dur="0.5s" begin="domino5Fall.end" repeatCount="1" fill="freeze"/>
                <animate attributeName="y2" values="200;230" dur="0.5s" begin="domino5Fall.end" repeatCount="1" fill="freeze"/>
            </line>
            <text x="500" y="130" font-size="16" font-weight="700" fill="#1e2b3c">4</text>
            <text x="510" y="120" font-size="10" fill="#2c3e50">滑轮</text>

            <!-- 5. 锤子 -->
            <circle cx="570" cy="240" r="6" fill="#2c3e50"/>
            <g>
                <animateTransform id="hammerSwing" attributeName="transform" type="rotate" 
                    values="0,570,240; -60,570,240; 0,570,240" keyTimes="0;0.4;1" 
                    dur="0.8s" begin="domino5Fall.end" repeatCount="1" fill="freeze"/>
                <line x1="570" y1="240" x2="610" y2="190" stroke="#5d4037" stroke-width="7" stroke-linecap="round"/>
                <rect x="600" y="170" width="28" height="22" rx="6" fill="#6d4c41" stroke="#3e2723" stroke-width="2"/>
            </g>
            <text x="585" y="285" font-size="16" font-weight="700" fill="#1e2b3c">5</text>
            <text x="595" y="300" font-size="10" fill="#2c3e50">锤子</text>

            <!-- 6. 铃铛 -->
            <path d="M640,180 Q660,150 680,180 L680,200 Q660,210 640,200 Z" fill="#f1c40f" stroke="#b8860b" stroke-width="3"/>
            <circle cx="660" cy="185" r="6" fill="#b8860b"/>
            <circle cx="660" cy="205" r="6" fill="#2c3e50">
                <animate attributeName="cy" values="205;195;205" dur="0.4s" begin="hammerSwing.end" repeatCount="1" fill="freeze"/>
            </circle>
            <circle cx="660" cy="180" r="18" fill="none" stroke="#e74c3c" stroke-width="3" opacity="0">
                <animate id="bellFlash" attributeName="opacity" values="0;0.8;0" dur="0.5s" begin="hammerSwing.end" repeatCount="1" fill="freeze"/>
            </circle>
            <text x="650" y="145" font-size="16" font-weight="700" fill="#1e2b3c">6</text>
            <text x="660" y="135" font-size="10" fill="#2c3e50">铃铛</text>

            <!-- 淡入淡出遮罩 (复位时掩盖跳变) -->
            <rect id="fadeMask" x="0" y="0" width="800" height="520" fill="#f0f4fa" opacity="0" pointer-events="none">
                <animate id="fadeOut" attributeName="opacity" values="0;1;0" dur="0.3s" begin="bellFlash.end" repeatCount="1" fill="freeze"/>
            </rect>

            <!-- 隐藏的复位触发器：利用 fadeOut 的 end 统一重置 -->
            <rect id="resetTrigger" x="0" y="0" width="0" height="0" fill="none" opacity="0">
                <animate id="resetAll" attributeName="opacity" values="0;0" dur="0.01s" begin="fadeOut.end" fill="freeze"/>
            </rect>

            <!-- 复位所有动画元素：通过重置 begin 时间 (SMIL 2.0 方法) -->
            <!-- 所有动画的 begin 均绑定到 resetAll.end 或初始时间 -->
            <!-- 这里使用 JavaScript 状态机来确保完全重置 (见 script) -->
        </svg>
    </div>
    <div class="legend">
        <div class="legend-item"><span class="badge">1</span> 小球</div>
        <div class="legend-item"><span class="badge">2</span> 跷跷板</div>
        <div class="legend-item"><span class="badge">3</span> 多米诺</div>
        <div class="legend-item"><span class="badge">4</span> 滑轮</div>
        <div class="legend-item"><span class="badge">5</span> 锤子</div>
        <div class="legend-item"><span class="badge">6</span> 铃铛</div>
    </div>
</div>

<script>
(function() {
    // 获取所有动画元素
    const anims = document.querySelectorAll('animate, animateTransform, animateMotion');
    const svgRoot = document.querySelector('svg');
    
    // 定义需要重置的属性 (初始值)
    const initialStates = {
        ballRoll: { begin: '0s; fadeOut.end' },
        seesawTilt: { begin: 'ballRoll.end' },
        popBall: { begin: 'seesawTilt.end' },
        domino1Fall: { begin: 'popBall.end' },
        domino2Fall: { begin: 'domino1Fall.end' },
        domino3Fall: { begin: 'domino2Fall.end' },
        domino4Fall: { begin: 'domino3Fall.end' },
        domino5Fall: { begin: 'domino4Fall.end' },
        // 滑轮动画
        'line1_y2': { begin: 'domino5Fall.end' },
        'rect1_y': { begin: 'domino5Fall.end' },
        'line2_x2': { begin: 'domino5Fall.end' },
        'line2_y2': { begin: 'domino5Fall.end' },
        hammerSwing: { begin: 'domino5Fall.end' },
        // 铃铛
        bellClapper: { begin: 'hammerSwing.end' },
        bellFlash: { begin: 'hammerSwing.end' },
        fadeOut: { begin: 'bellFlash.end' },
        resetAll: { begin: 'fadeOut.end' }
    };

    // 为每个动画元素分配 ID (如果缺失)
    anims.forEach((el, idx) => {
        if (!el.id) {
            // 根据父元素和属性生成简单 id
            const parent = el.parentElement;
            const tag = parent.tagName;
            const attr = el.getAttribute('attributeName') || 'motion';
            el.id = `auto_${idx}_${tag}_${attr}`;
        }
    });

    // 重置函数：将所有动画的 begin 重新设置，并调用 beginElement() 重启
    function resetAllAnimations() {
        // 1. 重置所有动画的 begin 值 (根据 initialStates 或默认)
        anims.forEach(anim => {
            const id = anim.id;
            let beginVal = 'indefinite'; // 默认暂停
            if (initialStates[id]) {
                beginVal = initialStates[id].begin;
            } else {
                // 尝试从现有 begin 提取第一个时间值 (通常为 0s 或某个事件)
                const currentBegin = anim.getAttribute('begin');
                if (currentBegin && currentBegin !== 'indefinite') {
                    // 保留第一个时间值，但移除旧的事件链
                    const parts = currentBegin.split(';');
                    beginVal = parts[0] + '; fadeOut.end'; // 统一挂到 fadeOut.end 重启
                } else {
                    beginVal = 'indefinite';
                }
            }
            anim.setAttribute('begin', beginVal);
        });

        // 2. 强制重置所有 fill="freeze" 的动画为初始状态
        //    通过移除动画的 fill 并重新应用 (或直接调用 beginElement)
        anims.forEach(anim => {
            if (anim.getAttribute('fill') === 'freeze') {
                // 重置 fill 为 remove 再恢复 freeze，但更可靠的是重新触发
                anim.setAttribute('fill', 'remove');
                // 强制重新开始 (会从初始值开始)
                try {
                    anim.beginElement();
                } catch(e) {}
                // 恢复 freeze (但 beginElement 会覆盖)
                anim.setAttribute('fill', 'freeze');
            }
        });

        // 3. 额外重置非动画属性 (例如 rect 的 y, line 的 y2 等)
        //    这些属性在动画中通过 attributeName 修改，重置时需手动恢复
        const line1 = document.querySelector('line[x1="458"]');
        if (line1) line1.setAttribute('y2', '220');
        const rect1 = document.querySelector('rect[x="448"]');
        if (rect1) rect1.setAttribute('y', '220');
        const line2 = document.querySelector('line[x1="502"]');
        if (line2) { line2.setAttribute('x2', '540'); line2.setAttribute('y2', '200'); }
        const clapper = document.querySelector('circle[cx="660"][cy="205"]');
        if (clapper) clapper.setAttribute('cy', '205');
        const bellFlash = document.getElementById('bellFlash');
        if (bellFlash) bellFlash.setAttribute('opacity', '0');
        const fadeMask = document.getElementById('fadeMask');
        if (fadeMask) fadeMask.setAttribute('opacity', '0');
        // 重置小球位置 (通过 animateMotion 的 path 自动重置，但保险起见)
        const ball = document.querySelector('circle[cx="200"]');
        if (ball) ball.setAttribute('cx', '200');
        // 重置跷跷板旋转 (通过 animateTransform 自动重置)
        // 重置骨牌旋转 (通过 animateTransform 自动重置)
        // 重置锤子旋转 (通过 animateTransform 自动重置)
    }

    // 监听 fadeOut 动画的 end 事件，触发重置
    const fadeOutAnim = document.getElementById('fadeOut');
    if (fadeOutAnim) {
        fadeOutAnim.addEventListener('endEvent', function() {
            resetAllAnimations();
            // 重启主循环：确保 ballRoll 重新开始
            const ballRoll = document.getElementById('ballRoll');
            if (ballRoll) {
                ballRoll.setAttribute('begin', '0s; fadeOut.end');
                try { ballRoll.beginElement(); } catch(e) {}
            }
        });
    }

    // 初始启动：确保所有动画处于正确状态
    window.addEventListener('load', function() {
        resetAllAnimations();
        // 启动小球
        const ballRoll = document.getElementById('ballRoll');
        if (ballRoll) {
            ballRoll.setAttribute('begin', '0s; fadeOut.end');
            try { ballRoll.beginElement(); } catch(e) {}
        }
    });
})();
</script>
</body>
</html>
```