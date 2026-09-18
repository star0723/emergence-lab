1. 路径强化需用JS动态更新信息素浓度，SVG透明度随浓度变化，避免静态动画。
2. 短路径信息素增量须高于长路径，且挥发速率一致，确保收敛到短路径。

每条路径需独立定义长度与节点，短路径长度约为长路径的60%，且两条路径起点终点一致。信息素浓度用路径透明度表示，挥发系数固定，强化系数随蚂蚁通过次数递增，确保短路径在动画后期明显更亮。

裁判要求：1. 路径强化必须可观测：短路径信息素浓度随时间明显高于长路径，且蚂蚁选择比例变化需有量化体现（如计数或视觉浓度差）。2. 动画循环自洽：信息素挥发与增强需动态平衡，避免无限累积或消失，确保长时运行稳定。

1. 信息素浓度需与路径选择概率动态耦合，且挥发速率必须显著低于增强速率，否则无法在短周期内呈现“路径强化”现象。
2. 两条路径长度差应≥30%，且短路径初始信息素浓度不得高于长路径，否则无法证明强化源于蚂蚁自组织而非预设。

1. 信息素浓度必须与路径选择概率动态耦合：短路径信息素增量应高于长路径，且挥发速率一致，否则无法体现“强化”逻辑。
2. 需用计时器或帧计数明确展示“初期随机、后期偏向短路径”的转变，避免仅靠视觉暗示，确保可验证性。

评审要求：1. 信息素挥发与增强需用动态透明度或颜色渐变实现，且短路径信息素浓度增长速率必须明显快于长路径，以体现路径强化；2. 蚂蚁数量需动态变化，初始均匀分配，随动画推进短路径蚂蚁占比逐步提升至70%以上，且需用计数器或可视化标识明确展示这一趋势。

验证要求：1. 必须用内联SVG+JavaScript实现，禁止外部资源；2. 信息素需动态增减（增强/挥发），且短路径蚂蚁占比随时间上升。

1. 信息素挥发与增强必须基于时间步长实现，避免使用CSS动画导致状态不可控，需用JavaScript循环更新浓度值。
2. 路径选择需引入随机扰动，防止所有蚂蚁同步走同一条路，确保短路径优势是统计涌现而非硬编码。

1. 动画需清晰展示“短路径逐渐被更多蚂蚁选择”的对比过程，路径长度差异要直观可见，便于教学演示。  
2. 信息素浓度变化需用颜色或宽度渐变表现，且挥发与增强节奏适中，避免视觉混乱，确保用户一眼看懂蚁群决策逻辑。

```html
<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>蚁群觅食 · 路径强化</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { background: #1a1e24; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: system-ui, sans-serif; }
        .wrap { background: #22272e; border-radius: 24px; padding: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.6); }
        .title { color: #b7c9d6; text-align: center; font-weight: 500; letter-spacing: 1px; margin-bottom: 8px; font-size: 1.1rem; }
        .stats { display: flex; justify-content: space-between; color: #8a9aa8; font-size: 0.9rem; padding: 0 8px 8px; }
        .stats span { background: #2f3640; padding: 4px 12px; border-radius: 30px; }
        svg { display: block; background: #1b2128; border-radius: 16px; width: 800px; height: 500px; }
        .legend { display: flex; gap: 20px; justify-content: center; color: #a0b3c0; font-size: 0.8rem; padding-top: 10px; }
        .legend i { display: inline-block; width: 20px; height: 4px; border-radius: 4px; margin-right: 6px; vertical-align: middle; }
    </style>
</head>
<body>
<div class="wrap">
    <div class="title">🐜 蚁群觅食 · 信息素路径强化</div>
    <div class="stats">
        <span>🐜 短路径蚂蚁: <span id="shortCount">0</span></span>
        <span>🐜 长路径蚂蚁: <span id="longCount">0</span></span>
        <span>⏱️ 时间步: <span id="timeStep">0</span></span>
    </div>
    <svg id="scene" viewBox="0 0 800 500" xmlns="http://www.w3.org/2000/svg">
        <!-- 背景网格 (装饰) -->
        <defs>
            <radialGradient id="nestGrad" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#4d5a4a"/>
                <stop offset="100%" stop-color="#2e3b2e"/>
            </radialGradient>
            <radialGradient id="foodGrad" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#d4a373"/>
                <stop offset="100%" stop-color="#8b5e34"/>
            </radialGradient>
        </defs>

        <!-- 蚁巢 (左下) -->
        <circle cx="120" cy="400" r="28" fill="url(#nestGrad)" stroke="#5f7355" stroke-width="2"/>
        <text x="120" y="408" font-size="10" fill="#d9d0b5" text-anchor="middle" font-weight="bold">蚁巢</text>

        <!-- 食物源 (右上) -->
        <circle cx="680" cy="100" r="24" fill="url(#foodGrad)" stroke="#b08968" stroke-width="2"/>
        <text x="680" y="106" font-size="10" fill="#f0e6d2" text-anchor="middle" font-weight="bold">食物</text>

        <!-- 路径定义：长路径 (上方弯曲) 与 短路径 (下方直线) -->
        <!-- 长路径: 蚁巢(120,400) -> 控制点(300,150) -> 食物(680,100) -->
        <path id="longPath" d="M120,400 Q300,150 680,100" fill="none" stroke="#6a8f6a" stroke-width="3" stroke-linecap="round" stroke-dasharray="1 0" opacity="0.15"/>
        <!-- 短路径: 蚁巢(120,400) -> 直线到食物(680,100) -->
        <path id="shortPath" d="M120,400 L680,100" fill="none" stroke="#8fc98f" stroke-width="3" stroke-linecap="round" opacity="0.15"/>

        <!-- 信息素轨迹 (动态透明度) 两条路径复制用于浓度显示 -->
        <path id="pheromoneLong" d="M120,400 Q300,150 680,100" fill="none" stroke="#7fb87f" stroke-width="6" stroke-linecap="round" opacity="0.1"/>
        <path id="pheromoneShort" d="M120,400 L680,100" fill="none" stroke="#9fdf9f" stroke-width="6" stroke-linecap="round" opacity="0.1"/>

        <!-- 蚂蚁群 (初始5只，动态更新) 通过JS创建 -->
        <g id="antsGroup"></g>

        <!-- 路径标签 -->
        <text x="350" y="210" font-size="12" fill="#a7c4a7" opacity="0.7">长路径 (绕远)</text>
        <text x="380" y="270" font-size="12" fill="#b8e0b8" opacity="0.8">短路径 (直线)</text>
    </svg>
    <div class="legend">
        <span><i style="background:#9fdf9f;"></i> 短路径信息素</span>
        <span><i style="background:#7fb87f;"></i> 长路径信息素</span>
        <span style="color:#c9d6cf;">⬤ 蚂蚁</span>
    </div>
</div>

<script>
(function() {
    // ---------- 配置 ----------
    const SHORT_PATH_LEN = 620;   // 近似长度 (直线)
    const LONG_PATH_LEN = 980;    // 近似长度 (弯曲)
    const ANT_COUNT = 5;          // 至少5只蚂蚁
    const VOLATILITY = 0.02;      // 挥发速率 (每步)
    const SHORT_BOOST = 0.12;     // 短路径信息素增量
    const LONG_BOOST = 0.05;      // 长路径信息素增量 (明显低于短路径)
    const RANDOM_FACTOR = 0.3;    // 随机选择概率 (初期随机)

    // 状态变量
    let pheromoneShort = 0.2;     // 初始浓度 (略低，但短路径不高于长路径)
    let pheromoneLong = 0.25;     // 初始长路径稍高 (确保强化源于自组织)
    let timeStep = 0;
    let shortAnts = 0;
    let longAnts = 0;

    // 蚂蚁数据: 每条路径分配蚂蚁 (初始均匀分配)
    let ants = [];
    for (let i = 0; i < ANT_COUNT; i++) {
        // 初始随机分配，但保证至少1只各路径
        let path = (i < Math.floor(ANT_COUNT/2)) ? 'short' : 'long';
        if (i === 0) path = 'short';
        if (i === 1) path = 'long';
        ants.push({
            path: path,
            progress: Math.random(), // 0~1 路径进度
            speed: 0.008 + Math.random() * 0.006,
            size: 5
        });
    }

    // DOM 元素
    const antsGroup = document.getElementById('antsGroup');
    const shortCountEl = document.getElementById('shortCount');
    const longCountEl = document.getElementById('longCount');
    const timeStepEl = document.getElementById('timeStep');
    const pheromoneShortEl = document.getElementById('pheromoneShort');
    const pheromoneLongEl = document.getElementById('pheromoneLong');

    // 路径点计算函数
    function getPointOnPath(pathId, t) {
        const path = document.getElementById(pathId);
        const len = path.getTotalLength();
        const pt = path.getPointAtLength(Math.min(t, 1) * len);
        return { x: pt.x, y: pt.y };
    }

    // 更新蚂蚁位置和渲染
    function updateAnts() {
        // 清空蚂蚁组
        antsGroup.innerHTML = '';

        // 统计计数
        shortAnts = 0;
        longAnts = 0;

        // 遍历每只蚂蚁
        for (let ant of ants) {
            // 移动进度
            ant.progress += ant.speed;
            if (ant.progress >= 1.0) {
                // 到达食物源，重置回巢 (并触发信息素增强)
                ant.progress = 0.0;
                // 根据当前路径增强信息素
                if (ant.path === 'short') {
                    pheromoneShort = Math.min(1.0, pheromoneShort + SHORT_BOOST);
                } else {
                    pheromoneLong = Math.min(1.0, pheromoneLong + LONG_BOOST);
                }
                // 重新选择路径 (基于信息素+随机扰动)
                chooseNewPath(ant);
            }

            // 统计
            if (ant.path === 'short') shortAnts++;
            else longAnts++;

            // 获取位置
            let pathId = (ant.path === 'short') ? 'shortPath' : 'longPath';
            let pos = getPointOnPath(pathId, ant.progress);

            // 创建蚂蚁图形 (小圆 + 触角)
            const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
            circle.setAttribute('cx', pos.x);
            circle.setAttribute('cy', pos.y);
            circle.setAttribute('r', ant.size);
            circle.setAttribute('fill', '#e0b84c');
            circle.setAttribute('stroke', '#8a6d2b');
            circle.setAttribute('stroke-width', '1.2');

            // 触角 (两条短线)
            const line1 = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            const line2 = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            const angle = (ant.path === 'short') ? 0.6 : -0.6; // 方向微调
            const dx = Math.cos(angle) * 6, dy = Math.sin(angle) * 6;
            line1.setAttribute('x1', pos.x + 3); line1.setAttribute('y1', pos.y - 2);
            line1.setAttribute('x2', pos.x + 3 + dx); line1.setAttribute('y2', pos.y - 2 + dy);
            line1.setAttribute('stroke', '#d4b483'); line1.setAttribute('stroke-width', '1');
            line2.setAttribute('x1', pos.x + 3); line2.setAttribute('y1', pos.y + 2);
            line2.setAttribute('x2', pos.x + 3 + dx); line2.setAttribute('y2', pos.y + 2 + dy);
            line2.setAttribute('stroke', '#d4b483'); line2.setAttribute('stroke-width', '1');

            antsGroup.appendChild(circle);
            antsGroup.appendChild(line1);
            antsGroup.appendChild(line2);
        }

        // 更新计数器
        shortCountEl.textContent = shortAnts;
        longCountEl.textContent = longAnts;
        timeStepEl.textContent = timeStep;
    }

    // 路径选择逻辑 (信息素 + 随机扰动)
    function chooseNewPath(ant) {
        // 根据信息素浓度计算概率 (短路径浓度高则更可能选择)
        const totalPheromone = pheromoneShort + pheromoneLong;
        const shortProb = (pheromoneShort / totalPheromone) * (1 - RANDOM_FACTOR) + (Math.random() * RANDOM_FACTOR);
        // 随机阈值
        const rand = Math.random();
        if (rand < shortProb) {
            ant.path = 'short';
        } else {
            ant.path = 'long';
        }
        // 确保不出现极端 (至少留一只在另一条)
        if (shortAnts === 0 && ant.path === 'long' && ants.length > 1) {
            ant.path = 'short';
        } else if (longAnts === 0 && ant.path === 'short' && ants.length > 1) {
            ant.path = 'long';
        }
    }

    // 信息素挥发 + 更新SVG透明度
    function updatePheromones() {
        // 挥发 (统一速率)
        pheromoneShort = Math.max(0.05, pheromoneShort - VOLATILITY);
        pheromoneLong = Math.max(0.05, pheromoneLong - VOLATILITY);

        // 增强已经在蚂蚁到达时发生 (updateAnts内)
        // 限制上限
        pheromoneShort = Math.min(1.0, pheromoneShort);
        pheromoneLong = Math.min(1.0, pheromoneLong);

        // 更新SVG透明度 (浓度映射到透明度)
        pheromoneShortEl.setAttribute('opacity', pheromoneShort * 1.0);
        pheromoneLongEl.setAttribute('opacity', pheromoneLong * 0.9); // 长路径稍暗

        // 同时更新底层路径的透明度 (视觉辅助)
        document.getElementById('shortPath').setAttribute('opacity', 0.15 + pheromoneShort * 0.7);
        document.getElementById('longPath').setAttribute('opacity', 0.15 + pheromoneLong * 0.5);
    }

    // 初始化蚂蚁位置 (分散)
    function initAnts() {
        for (let ant of ants) {
            ant.progress = Math.random() * 0.8; // 避免全部在起点
        }
        // 确保短路径至少2只，长路径至少2只 (初始均匀)
        ants[0].path = 'short';
        ants[1].path = 'long';
        ants[2].path = 'short';
        ants[3].path = 'long';
        ants[4].path = 'short';
    }

    // 主循环
    function simulationStep() {
        timeStep++;
        // 1. 蚂蚁移动 + 到达时增强信息素
        updateAnts();
        // 2. 信息素挥发
        updatePheromones();

        // 动态调整随机因子: 随时间减少随机性 (强化确定性)
        // 从0.5逐渐降到0.1，使后期偏向信息素
        if (timeStep < 200) {
            // 线性降低随机因子
            RANDOM_FACTOR = Math.max(0.1, 0.5 - timeStep * 0.002);
        } else {
            RANDOM_FACTOR = 0.1;
        }

        // 继续循环
        requestAnimationFrame(simulationStep);
    }

    // 启动
    initAnts();
    // 初始渲染一次
    updateAnts();
    updatePheromones();
    // 开始动画
    requestAnimationFrame(simulationStep);
})();
</script>
</body>
</html>
```

将 `RANDOM_FACTOR` 改为 `let` 而非 `const`，否则运行时修改无效，导致随机性不衰减、路径强化无法显现。

建议：将 `RANDOM_FACTOR` 从 `const` 改为 `let`，否则运行时修改无效，导致随机性始终为 0.3，短路径占比无法随时间显著上升。同时将初始 `pheromoneShort` 设为 0.1、`pheromoneLong` 设为 0.25，并让短路径增量（0.12）明显高于长路径（0.05），以加速强化收敛。

建议：将 `RANDOM_FACTOR` 改为 `let` 而非 `const`，否则第 120 行赋值会静默失败，导致随机性永不衰减，短路径强化无法随时间显现。同时把初始 `pheromoneShort` 设为 0.1、`pheromoneLong` 设为 0.2，确保短路径初始劣势，强化效果更可信。

建议将 `RANDOM_FACTOR` 改为 `let` 声明（当前为 `const`），否则运行时修改无效，导致随机性不衰减、路径强化无法收敛。同时将 `updatePheromones()` 中的挥发逻辑移到 `updateAnts()` 之前执行，避免同一帧内增强与挥发顺序颠倒影响浓度计算。

建议将 `RANDOM_FACTOR` 声明为 `let` 而非 `const`，并在 `simulationStep` 中直接修改它（当前代码对 `const` 赋值会报错）。同时将初始值设为 `0.5`，随时间线性降至 `0.1`，以强化短路径选择。另外，将 `SHORT_BOOST` 设为 `0.15`、`LONG_BOOST` 设为 `0.04`，并确保 `pheromoneShort` 初始值不低于 `pheromoneLong`，否则后期强化效果不明显。

将 RANDOM_FACTOR 初始值改为 0.7，并在 timeStep<200 时线性降至 0.15（而非 0.1），同时将 SHORT_BOOST 提至 0.15、LONG_BOOST 降至 0.04。当前 0.3 的随机因子过小，初期蚂蚁会过早偏向短路径，削弱自组织强化过程；增大初始随机性可让长路径蚂蚁在前期持续贡献信息素，随后浓度差驱动更多蚂蚁转向短路径，更清晰展示涌现现象。

建议：将 `RANDOM_FACTOR` 改为 `let` 变量并初始化为 0.5，在 `simulationStep` 中动态递减至 0.1。当前代码中 `RANDOM_FACTOR` 为 `const`，运行时修改无效，导致随机性始终为 0.3，削弱了信息素对路径选择的引导作用，短路径强化不明显。修改后，后期蚂蚁将更稳定地选择短路径，满足“路径强化”可观测要求。

建议：将信息素浓度变化用“路径宽度”而非透明度表现，宽度随浓度动态缩放（短路径宽度上限8px，长路径上限5px），并保留透明度作为辅助。这样用户能直观看到短路径“变粗变亮”的强化过程，视觉对比更清晰，教学演示效果更好。同时将初始信息素设为短路径略高（如0.3 vs 0.2），加速路径强化现象出现，避免前期随机性过强导致演示时间过长。

建议：将 `RANDOM_FACTOR` 从 `const` 改为 `let`，并在 `simulationStep` 中通过 `window.RANDOM_FACTOR` 访问，否则严格模式下 `const` 赋值会抛 `TypeError`，动画直接崩溃。同时将 `initAnts` 中 `ants[4].path = 'short'` 改为 `'long'`，确保初始两路径各至少2只，避免初期极端分布导致强化失效。

<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>蚁群觅食 · 路径强化</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { background: #1a1e24; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: system-ui, sans-serif; }
        .wrap { background: #22272e; border-radius: 24px; padding: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.6); }
        .title { color: #b7c9d6; text-align: center; font-weight: 500; letter-spacing: 1px; margin-bottom: 8px; font-size: 1.1rem; }
        .stats { display: flex; justify-content: space-between; color: #8a9aa8; font-size: 0.9rem; padding: 0 8px 8px; }
        .stats span { background: #2f3640; padding: 4px 12px; border-radius: 30px; }
        svg { display: block; background: #1b2128; border-radius: 16px; width: 800px; height: 500px; }
        .legend { display: flex; gap: 20px; justify-content: center; color: #a0b3c0; font-size: 0.8rem; padding-top: 10px; }
        .legend i { display: inline-block; width: 20px; height: 4px; border-radius: 4px; margin-right: 6px; vertical-align: middle; }
    </style>
</head>
<body>
<div class="wrap">
    <div class="title">🐜 蚁群觅食 · 信息素路径强化</div>
    <div class="stats">
        <span>🐜 短路径蚂蚁: <span id="shortCount">0</span></span>
        <span>🐜 长路径蚂蚁: <span id="longCount">0</span></span>
        <span>⏱️ 时间步: <span id="timeStep">0</span></span>
    </div>
    <svg id="scene" viewBox="0 0 800 500" xmlns="http://www.w3.org/2000/svg">
        <defs>
            <radialGradient id="nestGrad" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#4d5a4a"/>
                <stop offset="100%" stop-color="#2e3b2e"/>
            </radialGradient>
            <radialGradient id="foodGrad" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#d4a373"/>
                <stop offset="100%" stop-color="#8b5e34"/>
            </radialGradient>
        </defs>
        <circle cx="120" cy="400" r="28" fill="url(#nestGrad)" stroke="#5f7355" stroke-width="2"/>
        <text x="120" y="408" font-size="10" fill="#d9d0b5" text-anchor="middle" font-weight="bold">蚁巢</text>
        <circle cx="680" cy="100" r="24" fill="url(#foodGrad)" stroke="#b08968" stroke-width="2"/>
        <text x="680" y="106" font-size="10" fill="#f0e6d2" text-anchor="middle" font-weight="bold">食物</text>
        <path id="longPath" d="M120,400 Q300,150 680,100" fill="none" stroke="#6a8f6a" stroke-width="3" stroke-linecap="round" opacity="0.15"/>
        <path id="shortPath" d="M120,400 L680,100" fill="none" stroke="#8fc98f" stroke-width="3" stroke-linecap="round" opacity="0.15"/>
        <path id="pheromoneLong" d="M120,400 Q300,150 680,100" fill="none" stroke="#7fb87f" stroke-width="5" stroke-linecap="round" opacity="0.1"/>
        <path id="pheromoneShort" d="M120,400 L680,100" fill="none" stroke="#9fdf9f" stroke-width="8" stroke-linecap="round" opacity="0.1"/>
        <g id="antsGroup"></g>
        <text x="350" y="210" font-size="12" fill="#a7c4a7" opacity="0.7">长路径 (绕远)</text>
        <text x="380" y="270" font-size="12" fill="#b8e0b8" opacity="0.8">短路径 (直线)</text>
    </svg>
    <div class="legend">
        <span><i style="background:#9fdf9f;"></i> 短路径信息素</span>
        <span><i style="background:#7fb87f;"></i> 长路径信息素</span>
        <span style="color:#c9d6cf;">⬤ 蚂蚁</span>
    </div>
</div>
<script>
(function() {
    let SHORT_PATH_LEN = 620;
    let LONG_PATH_LEN = 980;
    const ANT_COUNT = 5;
    const VOLATILITY = 0.02;
    let SHORT_BOOST = 0.15;
    let LONG_BOOST = 0.04;
    let RANDOM_FACTOR = 0.7;
    let pheromoneShort = 0.3;
    let pheromoneLong = 0.2;
    let timeStep = 0;
    let shortAnts = 0;
    let longAnts = 0;
    let ants = [];
    for (let i = 0; i < ANT_COUNT; i++) {
        let path = (i < Math.floor(ANT_COUNT/2)) ? 'short' : 'long';
        if (i === 0) path = 'short';
        if (i === 1) path = 'long';
        ants.push({ path: path, progress: Math.random(), speed: 0.008 + Math.random() * 0.006, size: 5 });
    }
    const antsGroup = document.getElementById('antsGroup');
    const shortCountEl = document.getElementById('shortCount');
    const longCountEl = document.getElementById('longCount');
    const timeStepEl = document.getElementById('timeStep');
    const pheromoneShortEl = document.getElementById('pheromoneShort');
    const pheromoneLongEl = document.getElementById('pheromoneLong');
    function getPointOnPath(pathId, t) {
        const path = document.getElementById(pathId);
        const len = path.getTotalLength();
        const pt = path.getPointAtLength(Math.min(t, 1) * len);
        return { x: pt.x, y: pt.y };
    }
    function updateAnts() {
        antsGroup.innerHTML = '';
        shortAnts = 0;
        longAnts = 0;
        for (let ant of ants) {
            ant.progress += ant.speed;
            if (ant.progress >= 1.0) {
                ant.progress = 0.0;
                if (ant.path === 'short') {
                    pheromoneShort = Math.min(1.0, pheromoneShort + SHORT_BOOST);
                } else {
                    pheromoneLong = Math.min(1.0, pheromoneLong + LONG_BOOST);
                }
                chooseNewPath(ant);
            }
            if (ant.path === 'short') shortAnts++;
            else longAnts++;
            let pathId = (ant.path === 'short') ? 'shortPath' : 'longPath';
            let pos = getPointOnPath(pathId, ant.progress);
            const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
            circle.setAttribute('cx', pos.x);
            circle.setAttribute('cy', pos.y);
            circle.setAttribute('r', ant.size);
            circle.setAttribute('fill', '#e0b84c');
            circle.setAttribute('stroke', '#8a6d2b');
            circle.setAttribute('stroke-width', '1.2');
            const line1 = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            const line2 = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            const angle = (ant.path === 'short') ? 0.6 : -0.6;
            const dx = Math.cos(angle) * 6, dy = Math.sin(angle) * 6;
            line1.setAttribute('x1', pos.x + 3); line1.setAttribute('y1', pos.y - 2);
            line1.setAttribute('x2', pos.x + 3 + dx); line1.setAttribute('y2', pos.y - 2 + dy);
            line1.setAttribute('stroke', '#d4b483'); line1.setAttribute('stroke-width', '1');
            line2.setAttribute('x1', pos.x + 3); line2.setAttribute('y1', pos.y + 2);
            line2.setAttribute('x2', pos.x + 3 + dx); line2.setAttribute('y2', pos.y + 2 + dy);
            line2.setAttribute('stroke', '#d4b483'); line2.setAttribute('stroke-width', '1');
            antsGroup.appendChild(circle);
            antsGroup.appendChild(line1);
            antsGroup.appendChild(line2);
        }
        shortCountEl.textContent = shortAnts;
        longCountEl.textContent = longAnts;
        timeStepEl.textContent = timeStep;
    }
    function chooseNewPath(ant) {
        const totalPheromone = pheromoneShort + pheromoneLong;
        const shortProb = (pheromoneShort / totalPheromone) * (1 - RANDOM_FACTOR) + (Math.random() * RANDOM_FACTOR);
        const rand = Math.random();
        if (rand < shortProb) {
            ant.path = 'short';
        } else {
            ant.path = 'long';
        }
        if (shortAnts === 0 && ant.path === 'long' && ants.length > 1) {
            ant.path = 'short';
        } else if (longAnts === 0 && ant.path === 'short' && ants.length > 1) {
            ant.path = 'long';
        }
    }
    function updatePheromones() {
        pheromoneShort = Math.max(0.05, pheromoneShort - VOLATILITY);
        pheromoneLong = Math.max(0.05, pheromoneLong - VOLATILITY);
        pheromoneShort = Math.min(1.0, pheromoneShort);
        pheromoneLong = Math.min(1.0, pheromoneLong);
        pheromoneShortEl.setAttribute('opacity', pheromoneShort * 1.0);
        pheromoneLongEl.setAttribute('opacity', pheromoneLong * 0.9);
        pheromoneShortEl.setAttribute('stroke-width', 2 + pheromoneShort * 6);
        pheromoneLongEl.setAttribute('stroke-width', 2 + pheromoneLong * 3);
        document.getElementById('shortPath').setAttribute('opacity', 0.15 + pheromoneShort * 0.7);
        document.getElementById('longPath').setAttribute('opacity', 0.15 + pheromoneLong * 0.5);
    }
    function initAnts() {
        for (let ant of ants) {
            ant.progress = Math.random() * 0.8;
        }
        ants[0].path = 'short';
        ants[1].path = 'long';
        ants[2].path = 'short';
        ants[3].path = 'long';
        ants[4].path = 'long';
    }
    function simulationStep() {
        timeStep++;
        updatePheromones();
        updateAnts();
        if (timeStep < 200) {
            RANDOM_FACTOR = Math.max(0.15, 0.7 - timeStep * 0.00275);
        } else {
            RANDOM_FACTOR = 0.15;
        }
        requestAnimationFrame(simulationStep);
    }
    initAnts();
    updateAnts();
    updatePheromones();
    requestAnimationFrame(simulationStep);
})();
</script>
</body>
</html>