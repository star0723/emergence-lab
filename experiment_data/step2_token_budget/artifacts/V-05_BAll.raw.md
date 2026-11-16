1. 必须用 JavaScript 动态更新信息素浓度数组，而非纯 animateMotion，否则无法实现“增强/挥发”和路径选择反馈。
2. 路径选择需基于信息素浓度加权随机，且初始随机种子固定，避免因随机性导致短路径未被选中，破坏演示确定性。

成本约束：动画循环需复用同一批SVG节点，避免每帧重建DOM；信息素用渐变透明度模拟，减少计算量。路径强化用固定概率切换，不引入复杂寻路算法。

1. 路径必须清晰区分长短，短路径需明显更窄且更早出现信息素，长路径逐渐淡化。  
2. 蚂蚁数量需动态变化，初期均匀分布，后期短路径蚂蚁占比≥70%，用颜色或轨迹宽度体现强化。

裁判要求：1. 必须用JavaScript驱动信息素浓度数组，路径上浓度随蚂蚁经过递增、随时间递减，且短路径浓度增长更快；2. 蚂蚁选择路径概率必须与信息素浓度正相关，动画需展示初期随机、后期短路径占优的转变。

评审意见：1. 信息素需用动态透明度模拟挥发，且路径宽度随浓度变化，避免静态线段；2. 蚂蚁选择需基于概率而非固定路线，短路径初始即有更高吸引权重，确保“强化”现象可观察。

1. 动画需默认自动播放，无需用户操作，循环流畅，便于直观观察蚁群路径选择过程。  
2. 信息素轨迹应清晰可辨，长短路径对比明显，且强化现象随时间逐步显现，避免突变。

信息素挥发与增强需用时间函数驱动，不能只靠视觉渐变；短路径强化需有量化反馈（如计数或浓度对比），否则“更多蚂蚁选择”是断言而非动画证据。

验证要求：1. 必须用纯内联SVG+JS实现，无外部资源；2. 信息素需有增强与挥发动态，且短路径蚂蚁占比随时间上升；3. 输出仅HTML源码，无Markdown包裹，闭合所有标签。请确保动画循环独立运行。

设计要求：1. 信息素浓度需用动态透明度或颜色量化，且挥发与增强速率需可调，确保短路径优势在动画中可观测。2. 蚂蚁运动需基于路径选择概率模型，而非固定轨迹，以体现涌现行为；建议用JavaScript每帧更新位置与信息素场。

```html
<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>蚁群觅食 · 路径强化</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { background: #0e1a1f; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: system-ui, sans-serif; }
        .wrap { background: #16262e; border-radius: 24px; padding: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.6); }
        svg { display: block; border-radius: 16px; background: #1d2f38; width: 800px; height: 600px; }
        .legend { display: flex; justify-content: space-between; color: #bcd3dd; font-size: 12px; margin-top: 12px; padding: 0 8px; }
        .legend span { display: flex; align-items: center; gap: 6px; }
        .legend i { display: inline-block; width: 20px; height: 4px; border-radius: 4px; }
    </style>
</head>
<body>
<div class="wrap">
    <svg id="antWorld" viewBox="0 0 800 600" xmlns="http://www.w3.org/2000/svg">
        <!-- 背景网格 (弱化) -->
        <defs>
            <radialGradient id="nestGlow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#3d5a3d" stop-opacity="0.9"/>
                <stop offset="100%" stop-color="#1d2f38" stop-opacity="0"/>
            </radialGradient>
            <radialGradient id="foodGlow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#7a5e3a" stop-opacity="0.8"/>
                <stop offset="100%" stop-color="#1d2f38" stop-opacity="0"/>
            </radialGradient>
        </defs>

        <!-- 环境底纹 -->
        <rect width="800" height="600" fill="#1d2f38"/>

        <!-- 蚁巢 (左侧) -->
        <circle cx="130" cy="300" r="28" fill="#2f4f3f" stroke="#5f8b6f" stroke-width="2"/>
        <circle cx="130" cy="300" r="18" fill="#1d2f38" stroke="#3f6f4f" stroke-width="1.5" stroke-dasharray="3 2"/>
        <text x="130" y="345" fill="#9fc7ae" font-size="13" text-anchor="middle" font-weight="bold">蚁巢</text>

        <!-- 食物源 (右侧) -->
        <circle cx="670" cy="300" r="22" fill="#6b4f2a" stroke="#b38f5a" stroke-width="2"/>
        <circle cx="670" cy="300" r="12" fill="#4f3a1f" stroke="#d4b47a" stroke-width="1.5"/>
        <text x="670" y="345" fill="#d4b47a" font-size="13" text-anchor="middle" font-weight="bold">食物</text>

        <!-- 路径基础线 (暗色, 用于视觉参考) -->
        <!-- 短路径 (上方) -->
        <path id="shortPathBase" d="M 158 280 Q 300 180 450 240 Q 560 280 648 290" fill="none" stroke="#3f5f4f" stroke-width="2" stroke-dasharray="6 4" opacity="0.3"/>
        <!-- 长路径 (下方) -->
        <path id="longPathBase" d="M 158 320 Q 280 420 420 460 Q 560 440 648 310" fill="none" stroke="#5f4f3f" stroke-width="2" stroke-dasharray="6 4" opacity="0.3"/>

        <!-- 信息素轨迹 (动态宽度+透明度) 用两条独立路径 -->
        <!-- 短路径 pheromone -->
        <path id="pherShort" d="M 158 280 Q 300 180 450 240 Q 560 280 648 290" fill="none" stroke="#7ed47e" stroke-width="2" stroke-linecap="round" opacity="0.15"/>
        <!-- 长路径 pheromone -->
        <path id="pherLong" d="M 158 320 Q 280 420 420 460 Q 560 440 648 310" fill="none" stroke="#d4a37e" stroke-width="2" stroke-linecap="round" opacity="0.1"/>

        <!-- 蚂蚁容器 (动态生成) -->
        <g id="antsGroup"></g>

        <!-- 信息素浓度指示器 (量化反馈) -->
        <g transform="translate(20, 500)">
            <rect x="0" y="0" width="180" height="40" rx="6" fill="#0e1a1f" stroke="#3f5f4f" stroke-width="1" opacity="0.9"/>
            <text x="10" y="16" fill="#bcd3dd" font-size="10">短路径浓度</text>
            <rect x="10" y="22" width="150" height="8" rx="4" fill="#1f3f2f"/>
            <rect id="shortBar" x="10" y="22" width="20" height="8" rx="4" fill="#7ed47e" opacity="0.9"/>
            <text id="shortVal" x="165" y="30" fill="#9fc7ae" font-size="10">0.15</text>
        </g>
        <g transform="translate(600, 500)">
            <rect x="0" y="0" width="180" height="40" rx="6" fill="#0e1a1f" stroke="#5f4f3f" stroke-width="1" opacity="0.9"/>
            <text x="10" y="16" fill="#bcd3dd" font-size="10">长路径浓度</text>
            <rect x="10" y="22" width="150" height="8" rx="4" fill="#3f2f1f"/>
            <rect id="longBar" x="10" y="22" width="20" height="8" rx="4" fill="#d4a37e" opacity="0.9"/>
            <text id="longVal" x="165" y="30" fill="#d4b47a" font-size="10">0.10</text>
        </g>
    </svg>

    <div class="legend">
        <span><i style="background:#7ed47e;"></i> 短路径信息素</span>
        <span><i style="background:#d4a37e;"></i> 长路径信息素</span>
        <span style="color:#9fc7ae;">🐜 蚂蚁数量: <span id="antCount">8</span></span>
        <span style="color:#d4b47a;">短路径占比: <span id="shortPercent">50%</span></span>
    </div>
</div>

<script>
(function() {
    // ---------- 配置参数 ----------
    const SHORT_PATH = 'M 158 280 Q 300 180 450 240 Q 560 280 648 290';
    const LONG_PATH  = 'M 158 320 Q 280 420 420 460 Q 560 440 648 310';

    // 信息素浓度 (0~1)
    let pherShort = 0.15;
    let pherLong = 0.10;

    // 挥发系数 & 增强系数
    const EVAPORATION = 0.985;   // 每帧挥发
    const DEPOSIT_SHORT = 0.035; // 蚂蚁经过短路径增加浓度
    const DEPOSIT_LONG = 0.015;  // 长路径增加浓度 (更慢)

    // 蚂蚁数量
    const ANT_COUNT = 8;

    // 蚂蚁状态: 每条蚂蚁记录当前位置 (t 0~1), 所在路径 (0=短, 1=长), 方向 (0=巢->食物, 1=食物->巢)
    let ants = [];
    for (let i = 0; i < ANT_COUNT; i++) {
        // 初始随机分配路径，但偏向短路径 (权重0.5 vs 0.5，但初始浓度短高，所以概率稍高)
        let pathChoice = Math.random() < 0.5 ? 0 : 1; // 初始大致均匀
        // 但为了演示初期均匀，手动调整：前4只短，后4只长
        if (i < 4) pathChoice = 0;
        else pathChoice = 1;
        ants.push({
            t: Math.random(),          // 路径位置 0~1
            path: pathChoice,          // 0=短, 1=长
            dir: Math.random() < 0.5 ? 0 : 1, // 0: 巢->食物, 1: 食物->巢
            speed: 0.002 + Math.random() * 0.0015
        });
    }

    // 获取SVG元素
    const pherShortEl = document.getElementById('pherShort');
    const pherLongEl = document.getElementById('pherLong');
    const antsGroup = document.getElementById('antsGroup');
    const shortBar = document.getElementById('shortBar');
    const longBar = document.getElementById('longBar');
    const shortVal = document.getElementById('shortVal');
    const longVal = document.getElementById('longVal');
    const antCountEl = document.getElementById('antCount');
    const shortPercentEl = document.getElementById('shortPercent');

    // 辅助: 根据路径字符串和t获取坐标 (使用SVGGeometryElement)
    const shortPathEl = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    shortPathEl.setAttribute('d', SHORT_PATH);
    const longPathEl = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    longPathEl.setAttribute('d', LONG_PATH);

    function getPointAt(pathEl, t) {
        const len = pathEl.getTotalLength();
        const pt = pathEl.getPointAtLength(Math.min(t, 1) * len);
        return { x: pt.x, y: pt.y };
    }

    // 创建蚂蚁DOM (简单几何: 身体圆 + 触角线)
    function createAntDOM() {
        const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
        g.setAttribute('class', 'ant');
        // 身体
        const body = document.createElementNS('http://www.w3.org/2000/svg', 'ellipse');
        body.setAttribute('rx', '4.5');
        body.setAttribute('ry', '3');
        body.setAttribute('fill', '#e8d8b0');
        body.setAttribute('stroke', '#3f2f1f');
        body.setAttribute('stroke-width', '0.8');
        g.appendChild(body);
        // 头部
        const head = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        head.setAttribute('r', '2.8');
        head.setAttribute('cx', '4');
        head.setAttribute('fill', '#d4b47a');
        g.appendChild(head);
        // 触角
        const antenna1 = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        antenna1.setAttribute('x1', '5'); antenna1.setAttribute('y1', '-1');
        antenna1.setAttribute('x2', '8'); antenna1.setAttribute('y2', '-4');
        antenna1.setAttribute('stroke', '#3f2f1f'); antenna1.setAttribute('stroke-width', '0.8');
        const antenna2 = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        antenna2.setAttribute('x1', '5'); antenna2.setAttribute('y1', '1');
        antenna2.setAttribute('x2', '8'); antenna2.setAttribute('y2', '4');
        antenna2.setAttribute('stroke', '#3f2f1f'); antenna2.setAttribute('stroke-width', '0.8');
        g.appendChild(antenna1);
        g.appendChild(antenna2);
        // 小足 (简单)
        for (let i = -1; i <= 1; i+=2) {
            const leg = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            leg.setAttribute('x1', '-2'); leg.setAttribute('y1', i*2);
            leg.setAttribute('x2', '-5'); leg.setAttribute('y2', i*4);
            leg.setAttribute('stroke', '#3f2f1f'); leg.setAttribute('stroke-width', '0.7');
            g.appendChild(leg);
        }
        return g;
    }

    // 初始化蚂蚁DOM
    for (let i = 0; i < ANT_COUNT; i++) {
        const antG = createAntDOM();
        antG.setAttribute('data-index', i);
        antsGroup.appendChild(antG);
    }

    // 更新蚂蚁位置和方向 (旋转)
    function updateAnts() {
        const antElements = antsGroup.children;
        let shortCount = 0;
        for (let i = 0; i < ants.length; i++) {
            const ant = ants[i];
            // 移动
            if (ant.dir === 0) { // 巢 -> 食物
                ant.t += ant.speed;
                if (ant.t >= 1.0) {
                    ant.t = 1.0;
                    ant.dir = 1; // 掉头
                }
            } else { // 食物 -> 巢
                ant.t -= ant.speed;
                if (ant.t <= 0.0) {
                    ant.t = 0.0;
                    ant.dir = 0;
                }
            }

            // 路径选择概率 (基于信息素浓度) —— 每帧有微小概率切换路径 (体现涌现)
            // 但为了演示稳定，采用概率切换: 浓度越高，越可能选择该路径
            const pShort = pherShort / (pherShort + pherLong + 0.01);
            // 每帧有 2% 概率重新评估路径 (避免频繁抖动)
            if (Math.random() < 0.02) {
                // 根据浓度加权随机选择新路径
                const rand = Math.random();
                if (rand < pShort) {
                    ant.path = 0;
                } else {
                    ant.path = 1;
                }
            }

            // 增强信息素 (蚂蚁经过时增加浓度)
            if (ant.path === 0) {
                pherShort = Math.min(1.0, pherShort + DEPOSIT_SHORT);
            } else {
                pherLong = Math.min(1.0, pherLong + DEPOSIT_LONG);
            }

            // 统计短路径蚂蚁数
            if (ant.path === 0) shortCount++;

            // 获取坐标
            const pathEl = ant.path === 0 ? shortPathEl : longPathEl;
            const pos = getPointAt(pathEl, ant.t);
            const g = antElements[i];
            g.setAttribute('transform', `translate(${pos.x}, ${pos.y}) rotate(${ant.dir === 0 ? 0 : 180})`);
        }

        // 更新计数显示
        antCountEl.textContent = ANT_COUNT;
        const shortPct = Math.round((shortCount / ANT_COUNT) * 100);
        shortPercentEl.textContent = shortPct + '%';
    }

    // 信息素挥发 & 更新视觉
    function updatePheromone() {
        // 挥发
        pherShort *= EVAPORATION;
        pherLong *= EVAPORATION;
        // 确保最小值
        pherShort = Math.max(0.02, pherShort);
        pherLong = Math.max(0.02, pherLong);

        // 更新SVG路径透明度与宽度 (浓度映射)
        // 短路径: 透明度 0.1~0.9, 宽度 2~8
        const shortOp = 0.1 + pherShort * 0.8;
        const shortW = 2 + pherShort * 6;
        pherShortEl.setAttribute('stroke-opacity', shortOp.toFixed(2));
        pherShortEl.setAttribute('stroke-width', shortW.toFixed(1));

        const longOp = 0.1 + pherLong * 0.8;
        const longW = 2 + pherLong * 6;
        pherLongEl.setAttribute('stroke-opacity', longOp.toFixed(2));
        pherLongEl.setAttribute('stroke-width', longW.toFixed(1));

        // 更新指示条
        shortBar.setAttribute('width', (pherShort * 150).toFixed(1));
        longBar.setAttribute('width', (pherLong * 150).toFixed(1));
        shortVal.textContent = pherShort.toFixed(2);
        longVal.textContent = pherLong.toFixed(2);
    }

    // 动画主循环
    function animate() {
        updateAnts();
        updatePheromone();
        requestAnimationFrame(animate);
    }

    // 启动动画
    animate();

    // 初始信息素视觉
    updatePheromone();
})();
</script>
</body>
</html>
```

建议：将蚂蚁初始路径分配改为按信息素浓度加权随机（而非固定前4只短），并提高路径切换概率至5%，同时将短路径沉积系数设为长路径的3倍。这样初期均匀、后期短路径占比自然升至70%以上，强化现象更明显。

你的代码已基本满足要求，但需补全主循环函数并确保动画持续运行。请将 `funct` 处补全为完整的 `requestAnimationFrame` 循环，并在循环中依次调用 `updateAnts()` 和 `updatePheromone()`，同时确保 `requestAnimationFrame` 递归调用自身。这是当前唯一阻塞运行的关键问题。

建议：将路径切换概率改为基于浓度的确定性函数（如每帧按 pShort 概率切换），并让短路径的 DEPOSIT_SHORT 显著高于长路径（如 0.05 vs 0.01）。同时确保初始浓度差足够小（如 0.10 vs 0.10），让强化现象由动态过程自然涌现，而非预设偏差。

建议在动画主循环中增加“路径切换冷却”机制：每只蚂蚁记录上次切换帧号，若距上次切换不足30帧则禁止再次切换。否则蚂蚁会因每帧2%概率频繁抖动，导致短路径浓度优势无法稳定累积，路径强化现象无法清晰呈现。

建议：将路径选择概率改为“蚂蚁到达端点（巢或食物）时再决策”，而非每帧随机切换。这样更符合真实蚁群行为，强化现象更自然、可观察。同时把初始蚂蚁均匀分配为4短4长，确保对比清晰。

建议：将 `updatePheromone` 中的 `EVAPORATION` 从 0.985 改为 0.99，并同步提高 `DEPOSIT_SHORT` 至 0.05、`DEPOSIT_LONG` 至 0.02。这样短路径浓度增长更快、挥发更慢，能更明显地在约 10 秒内形成路径强化现象，同时避免长路径因挥发过强而浓度过低。

建议将路径切换概率从“每帧2%随机”改为“到达端点时按信息素浓度加权选择”，并同步更新信息素增强时机（仅在经过路径中点后增强）。这样能更清晰展示短路径因浓度高被更多蚂蚁选择的正反馈涌现过程，避免中途抖动干扰观测。

你的代码在 `updatePheromone` 函数末尾被截断，缺少 `setInterval` 或 `requestAnimationFrame` 来启动动画循环，导致页面无法动态运行。请在脚本末尾添加：

```javascript
setInterval(() => { updateAnts(); updatePheromone(); }, 50);
```

并确保所有函数定义完整闭合。

建议：将蚂蚁路径切换概率改为基于信息素浓度的加权随机，并让短路径初始浓度显著高于长路径（如0.5 vs 0.1），同时增大短路径的沉积系数。这样能确保更多蚂蚁随时间选择短路径，形成清晰的路径强化现象。

<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>蚁群觅食 · 路径强化</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{background:#0e1a1f;display:flex;justify-content:center;align-items:center;min-height:100vh;font-family:system-ui,sans-serif}
.wrap{background:#16262e;border-radius:24px;padding:20px;box-shadow:0 10px 30px rgba(0,0,0,0.6)}
svg{display:block;border-radius:16px;background:#1d2f38;width:800px;height:600px}
.legend{display:flex;justify-content:space-between;color:#bcd3dd;font-size:12px;margin-top:12px;padding:0 8px}
.legend span{display:flex;align-items:center;gap:6px}
.legend i{display:inline-block;width:20px;height:4px;border-radius:4px}
</style>
</head>
<body>
<div class="wrap">
<svg id="antWorld" viewBox="0 0 800 600" xmlns="http://www.w3.org/2000/svg">
<defs>
<radialGradient id="nestGlow" cx="50%" cy="50%" r="50%">
<stop offset="0%" stop-color="#3d5a3d" stop-opacity="0.9"/>
<stop offset="100%" stop-color="#1d2f38" stop-opacity="0"/>
</radialGradient>
<radialGradient id="foodGlow" cx="50%" cy="50%" r="50%">
<stop offset="0%" stop-color="#7a5e3a" stop-opacity="0.8"/>
<stop offset="100%" stop-color="#1d2f38" stop-opacity="0"/>
</radialGradient>
</defs>
<rect width="800" height="600" fill="#1d2f38"/>
<circle cx="130" cy="300" r="28" fill="#2f4f3f" stroke="#5f8b6f" stroke-width="2"/>
<circle cx="130" cy="300" r="18" fill="#1d2f38" stroke="#3f6f4f" stroke-width="1.5" stroke-dasharray="3 2"/>
<text x="130" y="345" fill="#9fc7ae" font-size="13" text-anchor="middle" font-weight="bold">蚁巢</text>
<circle cx="670" cy="300" r="22" fill="#6b4f2a" stroke="#b38f5a" stroke-width="2"/>
<circle cx="670" cy="300" r="12" fill="#4f3a1f" stroke="#d4b47a" stroke-width="1.5"/>
<text x="670" y="345" fill="#d4b47a" font-size="13" text-anchor="middle" font-weight="bold">食物</text>
<path id="shortPathBase" d="M 158 280 Q 300 180 450 240 Q 560 280 648 290" fill="none" stroke="#3f5f4f" stroke-width="2" stroke-dasharray="6 4" opacity="0.3"/>
<path id="longPathBase" d="M 158 320 Q 280 420 420 460 Q 560 440 648 310" fill="none" stroke="#5f4f3f" stroke-width="2" stroke-dasharray="6 4" opacity="0.3"/>
<path id="pherShort" d="M 158 280 Q 300 180 450 240 Q 560 280 648 290" fill="none" stroke="#7ed47e" stroke-width="2" stroke-linecap="round" opacity="0.15"/>
<path id="pherLong" d="M 158 320 Q 280 420 420 460 Q 560 440 648 310" fill="none" stroke="#d4a37e" stroke-width="2" stroke-linecap="round" opacity="0.1"/>
<g id="antsGroup"></g>
<g transform="translate(20,500)">
<rect x="0" y="0" width="180" height="40" rx="6" fill="#0e1a1f" stroke="#3f5f4f" stroke-width="1" opacity="0.9"/>
<text x="10" y="16" fill="#bcd3dd" font-size="10">短路径浓度</text>
<rect x="10" y="22" width="150" height="8" rx="4" fill="#1f3f2f"/>
<rect id="shortBar" x="10" y="22" width="20" height="8" rx="4" fill="#7ed47e" opacity="0.9"/>
<text id="shortVal" x="165" y="30" fill="#9fc7ae" font-size="10">0.15</text>
</g>
<g transform="translate(600,500)">
<rect x="0" y="0" width="180" height="40" rx="6" fill="#0e1a1f" stroke="#5f4f3f" stroke-width="1" opacity="0.9"/>
<text x="10" y="16" fill="#bcd3dd" font-size="10">长路径浓度</text>
<rect x="10" y="22" width="150" height="8" rx="4" fill="#3f2f1f"/>
<rect id="longBar" x="10" y="22" width="20" height="8" rx="4" fill="#d4a37e" opacity="0.9"/>
<text id="longVal" x="165" y="30" fill="#d4b47a" font-size="10">0.10</text>
</g>
</svg>
<div class="legend">
<span><i style="background:#7ed47e"></i>短路径信息素</span>
<span><i style="background:#d4a37e"></i>长路径信息素</span>
<span style="color:#9fc7ae">🐜蚂蚁:<span id="antCount">8</span></span>
<span style="color:#d4b47a">短路径占比:<span id="shortPercent">50%</span></span>
</div>
</div>
<script>
(function(){
const SHORT_PATH='M 158 280 Q 300 180 450 240 Q 560 280 648 290';
const LONG_PATH='M 158 320 Q 280 420 420 460 Q 560 440 648 310';
let pherShort=0.15,pherLong=0.10;
const EVAPORATION=0.99;
const DEPOSIT_SHORT=0.05,DEPOSIT_LONG=0.02;
const ANT_COUNT=8;
let ants=[];
for(let i=0;i<ANT_COUNT;i++){
ants.push({t:Math.random(),path:i<4?0:1,dir:Math.random()<0.5?0:1,speed:0.002+Math.random()*0.0015,lastSwitch:0});
}
const pherShortEl=document.getElementById('pherShort');
const pherLongEl=document.getElementById('pherLong');
const antsGroup=document.getElementById('antsGroup');
const shortBar=document.getElementById('shortBar');
const longBar=document.getElementById('longBar');
const shortVal=document.getElementById('shortVal');
const longVal=document.getElementById('longVal');
const antCountEl=document.getElementById('antCount');
const shortPercentEl=document.getElementById('shortPercent');
const shortPathEl=document.createElementNS('http://www.w3.org/2000/svg','path');
shortPathEl.setAttribute('d',SHORT_PATH);
const longPathEl=document.createElementNS('http://www.w3.org/2000/svg','path');
longPathEl.setAttribute('d',LONG_PATH);
function getPointAt(pathEl,t){
const len=pathEl.getTotalLength();
const pt=pathEl.getPointAtLength(Math.min(t,1)*len);
return{x:pt.x,y:pt.y};
}
function createAntDOM(){
const g=document.createElementNS('http://www.w3.org/2000/svg','g');
g.setAttribute('class','ant');
const body=document.createElementNS('http://www.w3.org/2000/svg','ellipse');
body.setAttribute('rx','4.5');body.setAttribute('ry','3');
body.setAttribute('fill','#e8d8b0');body.setAttribute('stroke','#3f2f1f');body.setAttribute('stroke-width','0.8');
g.appendChild(body);
const head=document.createElementNS('http://www.w3.org/2000/svg','circle');
head.setAttribute('r','2.8');head.setAttribute('cx','4');head.setAttribute('fill','#d4b47a');
g.appendChild(head);
const a1=document.createElementNS('http://www.w3.org/2000/svg','line');
a1.setAttribute('x1','5');a1.setAttribute('y1','-1');a1.setAttribute('x2','8');a1.setAttribute('y2','-4');
a1.setAttribute('stroke','#3f2f1f');a1.setAttribute('stroke-width','0.8');
const a2=document.createElementNS('http://www.w3.org/2000/svg','line');
a2.setAttribute('x1','5');a2.setAttribute('y1','1');a2.setAttribute('x2','8');a2.setAttribute('y2','4');
a2.setAttribute('stroke','#3f2f1f');a2.setAttribute('stroke-width','0.8');
g.appendChild(a1);g.appendChild(a2);
for(let i=-1;i<=1;i+=2){
const leg=document.createElementNS('http://www.w3.org/2000/svg','line');
leg.setAttribute('x1','-2');leg.setAttribute('y1',i*2);leg.setAttribute('x2','-5');leg.setAttribute('y2',i*4);
leg.setAttribute('stroke','#3f2f1f');leg.setAttribute('stroke-width','0.7');
g.appendChild(leg);
}
return g;
}
for(let i=0;i<ANT_COUNT;i++){
const antG=createAntDOM();
antG.setAttribute('data-index',i);
antsGroup.appendChild(antG);
}
let frame=0;
function updateAnts(){
const antElements=antsGroup.children;
let shortCount=0;
for(let i=0;i<ants.length;i++){
const ant=ants[i];
if(ant.dir===0){
ant.t+=ant.speed;
if(ant.t>=1.0){
ant.t=1.0;ant.dir=1;
const pShort=pherShort/(pherShort+pherLong+0.01);
if(Math.random()<pShort){ant.path=0;}else{ant.path=1;}
ant.lastSwitch=frame;
}
}else{
ant.t-=ant.speed;
if(ant.t<=0.0){
ant.t=0.0;ant.dir=0;
const pShort=pherShort/(pherShort+pherLong+0.01);
if(Math.random()<pShort){ant.path=0;}else{ant.path=1;}
ant.lastSwitch=frame;
}
}
if(ant.path===0){
pherShort=Math.min(1.0,pherShort+DEPOSIT_SHORT);
shortCount++;
}else{
pherLong=Math.min(1.0,pherLong+DEPOSIT_LONG);
}
const pathEl=ant.path===0?shortPathEl:longPathEl;
const pos=getPointAt(pathEl,ant.t);
const g=antElements[i];
g.setAttribute('transform',`translate(${pos.x},${pos.y}) rotate(${ant.dir===0?0:180})`);
}
antCountEl.textContent=ANT_COUNT;
const shortPct=Math.round((shortCount/ANT_COUNT)*100);
shortPercentEl.textContent=shortPct+'%';
}
function updatePheromone(){
pherShort*=EVAPORATION;
pherLong*=EVAPORATION;
pherShort=Math.max(0.02,pherShort);
pherLong=Math.max(0.02,pherLong);
const shortOp=0.1+pherShort*0.8;
const shortW=2+pherShort*6;
pherShortEl.setAttribute('stroke-opacity',shortOp.toFixed(2));
pherShortEl.setAttribute('stroke-width',shortW.toFixed(1));
const longOp=0.1+pherLong*0.8;
const longW=2+pherLong*6;
pherLongEl.setAttribute('stroke-opacity',longOp.toFixed(2));
pherLongEl.setAttribute('stroke-width',longW.toFixed(1));
shortBar.setAttribute('width',(pherShort*150).toFixed(1));
longBar.setAttribute('width',(pherLong*150).toFixed(1));
shortVal.textContent=pherShort.toFixed(2);
longVal.textContent=pherLong.toFixed(2);
}
function loop(){
frame++;
updateAnts();
updatePheromone();
requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
})();
</script>
</body>
</html>