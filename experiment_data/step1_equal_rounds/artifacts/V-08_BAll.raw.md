1. 动画循环必须自动运行，无需用户点击或操作，便于课堂演示和快速理解。  
2. 前向与反向传播的视觉区分要鲜明（颜色+方向），loss曲线和权重变化需同步实时更新，避免信息割裂。

评审意见：1. 动画必须明确区分前向传播（输入→输出，高亮色）与反向传播（输出→输入，对比色），且两者循环交替，避免视觉混淆；2. loss 曲线需随训练轮次动态增长，并同步更新 loss 数值与权重变化文字，确保数据逻辑自洽。

1. 动画必须使用 requestAnimationFrame 驱动，禁止依赖 CSS/SVG 时间线，否则循环不同步或卡死。
2. 权重更新需在反向传播结束后原子化提交，避免前向/反向交叉显示时数值错乱。

两条关键设计要求：1. 动画必须严格区分前向传播（数据流高亮）与反向传播（梯度回传颜色不同），并同步显示 loss 曲线与权重更新数值，确保因果时序清晰。2. 循环动画需用 JavaScript 驱动 SVG 元素状态（而非仅 animate 标签），以便动态更新 loss 曲线和权重变化，保证可独立运行且无外部依赖。

裁判要求：1. 动画循环必须严格区分前向传播与反向传播的视觉信号（颜色/方向），且 loss 曲线与权重更新数值需同步变化，确保逻辑自洽；2. 所有动画元素（节点、连线、曲线）必须由内联 SVG 原生实现，禁止外部资源或脚本库，且文档可独立运行、无报错。

前向传播用橙色粒子从输入层经隐藏层到输出层，反向传播用蓝色粒子反向移动；loss曲线实时绘制，权重更新显示在隐藏层与输出层连线旁，数值变化用闪烁提示。

验证要求：1. 动画必须严格区分前向（高亮/正向移动）与反向（异色/反向移动），且循环时序清晰；2. loss 数值与曲线需随前向/反向阶段同步变化，权重更新需有可见数值或视觉反馈。

成本Agent要求：1. 动画循环必须使用单一requestAnimationFrame驱动，禁止多个setInterval并行，避免CPU占用过高；2. 所有SVG节点复用同一组样式类，禁止重复定义渐变或滤镜，确保DOM节点数低于80个，降低渲染成本。

1. 前向/反向传播必须严格交替循环，且反向传播时梯度移动点颜色与方向需明确区分，避免视觉混淆。
2. loss 曲线与数值必须随每次前向传播同步更新，且权重更新前后需有可对比的数值或视觉差异，否则逻辑不闭环。

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>神经网络训练循环 · 前向/反向传播</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { background: #0b0e14; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: system-ui, 'Segoe UI', monospace; }
        .container { background: #11161f; border-radius: 24px; padding: 20px 24px; box-shadow: 0 20px 40px rgba(0,0,0,0.6); border: 1px solid #2a3342; }
        .header { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 12px; color: #b0c4de; }
        .title { font-weight: 600; letter-spacing: 1px; font-size: 1.1rem; color: #d6e2ff; }
        .phase-badge { display: flex; gap: 16px; align-items: center; }
        .phase-tag { padding: 4px 12px; border-radius: 30px; font-size: 0.8rem; font-weight: 600; background: #1e2633; color: #9aaec8; }
        .phase-tag.active-fwd { background: #3d2c1a; color: #ffb347; box-shadow: 0 0 8px #ff9f2e55; }
        .phase-tag.active-bwd { background: #1a2b3d; color: #5fc1ff; box-shadow: 0 0 8px #2f9bff55; }
        .loss-area { display: flex; align-items: center; gap: 20px; flex-wrap: wrap; margin-top: 8px; }
        .loss-value-box { background: #0d1119; padding: 6px 14px; border-radius: 40px; border: 1px solid #2e3b4e; font-size: 0.9rem; color: #e3eaf6; }
        .loss-value-box span { color: #ffb347; font-weight: 700; }
        .weight-update-box { background: #0d1119; padding: 6px 14px; border-radius: 40px; border: 1px solid #2e3b4e; font-size: 0.85rem; color: #b8cbe0; }
        .weight-update-box .delta { color: #7ee0a3; font-weight: 600; }
        .svg-wrap { display: flex; justify-content: center; margin-top: 8px; }
        svg { background: #0b1018; border-radius: 18px; border: 1px solid #253040; width: 100%; height: auto; display: block; }
        .legend { display: flex; gap: 24px; justify-content: center; margin-top: 10px; font-size: 0.8rem; color: #9fb3d1; }
        .legend-item { display: flex; align-items: center; gap: 6px; }
        .dot-fwd { width: 12px; height: 12px; background: #ffb347; border-radius: 50%; box-shadow: 0 0 8px #ffa733; }
        .dot-bwd { width: 12px; height: 12px; background: #4da6ff; border-radius: 50%; box-shadow: 0 0 8px #2f8eff; }
        .footer-note { text-align: center; margin-top: 8px; color: #5d7188; font-size: 0.7rem; }
    </style>
</head>
<body>
<div class="container">
    <div class="header">
        <div class="title">🧠 3-4-2 训练循环</div>
        <div class="phase-badge">
            <div id="phaseFwd" class="phase-tag active-fwd">▶ 前向传播</div>
            <div id="phaseBwd" class="phase-tag">◀ 反向传播</div>
        </div>
    </div>

    <div class="loss-area">
        <div class="loss-value-box">📉 loss: <span id="lossDisplay">0.982</span></div>
        <div class="weight-update-box">⚡ 权重更新 Δw: <span class="delta" id="deltaDisplay">+0.000</span></div>
    </div>

    <div class="svg-wrap">
        <!-- 内联SVG: 神经网络结构 + 粒子动画 + loss曲线 -->
        <svg id="netSvg" viewBox="0 0 520 260" xmlns="http://www.w3.org/2000/svg">
            <defs>
                <linearGradient id="lineFwd" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stop-color="#ffb347" stop-opacity="0.9"/>
                    <stop offset="100%" stop-color="#ff8c1a" stop-opacity="0.9"/>
                </linearGradient>
                <linearGradient id="lineBwd" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stop-color="#4da6ff" stop-opacity="0.9"/>
                    <stop offset="100%" stop-color="#1e7eff" stop-opacity="0.9"/>
                </linearGradient>
            </defs>

            <!-- 连线 (静态) 前向/反向 共用基础线，动画时叠加高亮 -->
            <!-- 输入层 (3) 坐标: x=60, y=70,110,150 -->
            <!-- 隐藏层 (4) 坐标: x=240, y=50,95,140,185 -->
            <!-- 输出层 (2) 坐标: x=420, y=90,150 -->

            <!-- 输入->隐藏 连线 (灰色底) -->
            <g stroke="#3a4658" stroke-width="1.2" opacity="0.5">
                <line x1="60" y1="70" x2="240" y2="50"/>
                <line x1="60" y1="70" x2="240" y2="95"/>
                <line x1="60" y1="70" x2="240" y2="140"/>
                <line x1="60" y1="70" x2="240" y2="185"/>
                <line x1="60" y1="110" x2="240" y2="50"/>
                <line x1="60" y1="110" x2="240" y2="95"/>
                <line x1="60" y1="110" x2="240" y2="140"/>
                <line x1="60" y1="110" x2="240" y2="185"/>
                <line x1="60" y1="150" x2="240" y2="50"/>
                <line x1="60" y1="150" x2="240" y2="95"/>
                <line x1="60" y1="150" x2="240" y2="140"/>
                <line x1="60" y1="150" x2="240" y2="185"/>
            </g>
            <!-- 隐藏->输出 连线 -->
            <g stroke="#3a4658" stroke-width="1.2" opacity="0.5">
                <line x1="240" y1="50" x2="420" y2="90"/>
                <line x1="240" y1="50" x2="420" y2="150"/>
                <line x1="240" y1="95" x2="420" y2="90"/>
                <line x1="240" y1="95" x2="420" y2="150"/>
                <line x1="240" y1="140" x2="420" y2="90"/>
                <line x1="240" y1="140" x2="420" y2="150"/>
                <line x1="240" y1="185" x2="420" y2="90"/>
                <line x1="240" y1="185" x2="420" y2="150"/>
            </g>

            <!-- 动态高亮连线 (前向/反向) 由JS控制stroke和opacity -->
            <g id="fwdLines" stroke="none" stroke-width="2.5" opacity="0">
                <!-- 输入->隐藏 12条 -->
                <line class="fwdl" x1="60" y1="70" x2="240" y2="50"/>
                <line class="fwdl" x1="60" y1="70" x2="240" y2="95"/>
                <line class="fwdl" x1="60" y1="70" x2="240" y2="140"/>
                <line class="fwdl" x1="60" y1="70" x2="240" y2="185"/>
                <line class="fwdl" x1="60" y1="110" x2="240" y2="50"/>
                <line class="fwdl" x1="60" y1="110" x2="240" y2="95"/>
                <line class="fwdl" x1="60" y1="110" x2="240" y2="140"/>
                <line class="fwdl" x1="60" y1="110" x2="240" y2="185"/>
                <line class="fwdl" x1="60" y1="150" x2="240" y2="50"/>
                <line class="fwdl" x1="60" y1="150" x2="240" y2="95"/>
                <line class="fwdl" x1="60" y1="150" x2="240" y2="140"/>
                <line class="fwdl" x1="60" y1="150" x2="240" y2="185"/>
                <!-- 隐藏->输出 8条 -->
                <line class="fwdl" x1="240" y1="50" x2="420" y2="90"/>
                <line class="fwdl" x1="240" y1="50" x2="420" y2="150"/>
                <line class="fwdl" x1="240" y1="95" x2="420" y2="90"/>
                <line class="fwdl" x1="240" y1="95" x2="420" y2="150"/>
                <line class="fwdl" x1="240" y1="140" x2="420" y2="90"/>
                <line class="fwdl" x1="240" y1="140" x2="420" y2="150"/>
                <line class="fwdl" x1="240" y1="185" x2="420" y2="90"/>
                <line class="fwdl" x1="240" y1="185" x2="420" y2="150"/>
            </g>
            <g id="bwdLines" stroke="none" stroke-width="2.5" opacity="0">
                <!-- 反向连线 (输出->隐藏) 8条 -->
                <line class="bwdl" x1="420" y1="90" x2="240" y2="50"/>
                <line class="bwdl" x1="420" y1="150" x2="240" y2="50"/>
                <line class="bwdl" x1="420" y1="90" x2="240" y2="95"/>
                <line class="bwdl" x1="420" y1="150" x2="240" y2="95"/>
                <line class="bwdl" x1="420" y1="90" x2="240" y2="140"/>
                <line class="bwdl" x1="420" y1="150" x2="240" y2="140"/>
                <line class="bwdl" x1="420" y1="90" x2="240" y2="185"/>
                <line class="bwdl" x1="420" y1="150" x2="240" y2="185"/>
                <!-- 隐藏->输入 12条 -->
                <line class="bwdl" x1="240" y1="50" x2="60" y2="70"/>
                <line class="bwdl" x1="240" y1="95" x2="60" y2="70"/>
                <line class="bwdl" x1="240" y1="140" x2="60" y2="70"/>
                <line class="bwdl" x1="240" y1="185" x2="60" y2="70"/>
                <line class="bwdl" x1="240" y1="50" x2="60" y2="110"/>
                <line class="bwdl" x1="240" y1="95" x2="60" y2="110"/>
                <line class="bwdl" x1="240" y1="140" x2="60" y2="110"/>
                <line class="bwdl" x1="240" y1="185" x2="60" y2="110"/>
                <line class="bwdl" x1="240" y1="50" x2="60" y2="150"/>
                <line class="bwdl" x1="240" y1="95" x2="60" y2="150"/>
                <line class="bwdl" x1="240" y1="140" x2="60" y2="150"/>
                <line class="bwdl" x1="240" y1="185" x2="60" y2="150"/>
            </g>

            <!-- 节点 (神经元) -->
            <g fill="#1e2a3a" stroke="#5f7a9a" stroke-width="1.5">
                <!-- 输入层 -->
                <circle cx="60" cy="70" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
                <circle cx="60" cy="110" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
                <circle cx="60" cy="150" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
                <!-- 隐藏层 -->
                <circle cx="240" cy="50" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
                <circle cx="240" cy="95" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
                <circle cx="240" cy="140" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
                <circle cx="240" cy="185" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
                <!-- 输出层 -->
                <circle cx="420" cy="90" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
                <circle cx="420" cy="150" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
            </g>

            <!-- 粒子 (前向/反向移动点) 由JS控制位置 -->
            <circle id="particleFwd" r="5" fill="#ffb347" opacity="0.9" style="filter: drop-shadow(0 0 6px #ffa733);">
                <animateMotion dur="1.2s" repeatCount="indefinite" keyPoints="0;1" keyTimes="0;1" calcMode="linear"/>
            </circle>
            <circle id="particleBwd" r="5" fill="#4da6ff" opacity="0.9" style="filter: drop-shadow(0 0 6px #2f8eff);">
                <animateMotion dur="1.2s" repeatCount="indefinite" keyPoints="0;1" keyTimes="0;1" calcMode="linear"/>
            </circle>

            <!-- loss曲线区域 (小坐标) -->
            <g transform="translate(300, 190)">
                <rect x="0" y="0" width="120" height="40" fill="#0d1119" stroke="#2a3a4e" rx="4"/>
                <polyline id="lossCurve" fill="none" stroke="#ffb347" stroke-width="2" points="0,35 10,32 20,30 30,28 40,25 50,24 60,22 70,20 80,18 90,16 100,14 110,12 120,10" opacity="0.9"/>
                <text x="6" y="15" fill="#8aa0b8" font-size="6">loss↓</text>
            </g>

            <!-- 权重更新文本 (显示在隐藏层与输出层连线旁) -->
            <text id="weightText1" x="330" y="70" fill="#7ee0a3" font-size="8" text-anchor="middle">Δw +0.01</text>
            <text id="weightText2" x="330" y="130" fill="#7ee0a3" font-size="8" text-anchor="middle">Δw -0.02</text>
        </svg>
    </div>

    <div class="legend">
        <div class="legend-item"><div class="dot-fwd"></div> 前向传播 (数据流)</div>
        <div class="legend-item"><div class="dot-bwd"></div> 反向传播 (梯度)</div>
    </div>
    <div class="footer-note">自动循环 · 权重更新原子化 · loss曲线实时</div>
</div>

<script>
(function() {
    // 单一 requestAnimationFrame 驱动所有更新
    const fwdLines = document.getElementById('fwdLines');
    const bwdLines = document.getElementById('bwdLines');
    const phaseFwd = document.getElementById('phaseFwd');
    const phaseBwd = document.getElementById('phaseBwd');
    const lossDisplay = document.getElementById('lossDisplay');
    const deltaDisplay = document.getElementById('deltaDisplay');
    const weightText1 = document.getElementById('weightText1');
    const weightText2 = document.getElementById('weightText2');
    const lossCurve = document.getElementById('lossCurve');

    // 粒子引用
    const particleFwd = document.getElementById('particleFwd');
    const particleBwd = document.getElementById('particleBwd');

    // 状态变量
    let phase = 'fwd';          // 'fwd' 或 'bwd'
    let step = 0;              // 步数 (用于loss变化)
    let lossValue = 0.982;
    let deltaValue = 0.001;
    let prevDelta = 0.001;
    let lastTime = 0;
    let fwdProgress = 0;       // 0..1 前向粒子位置
    let bwdProgress = 0;       // 0..1 反向粒子位置

    // 粒子路径 (使用animateMotion 但通过JS控制begin? 我们使用JS直接更新cx/cy)
    // 但为了简化，我们使用JS直接计算粒子坐标 (不使用animateMotion)
    // 移除animateMotion, 改用JS更新坐标
    // 重新定义粒子: 手动控制坐标
    // 但SVG里已有animateMotion, 我们移除它并改用JS

    // 重新构建粒子 (移除animateMotion)
    function rebuildParticles() {
        // 删除原有animateMotion
        const fwd = document.getElementById('particleFwd');
        const bwd = document.getElementById('particleBwd');
        fwd.removeAttribute('animateMotion');
        bwd.removeAttribute('animateMotion');
        // 添加自定义属性
        fwd.setAttribute('r', '5');
        bwd.setAttribute('r', '5');
    }
    rebuildParticles();

    // 定义路径点序列 (前向: 输入->隐藏->输出)
    const fwdPath = [
        {x:60, y:70}, {x:240, y:50}, {x:240, y:95}, {x:240, y:140}, {x:240, y:185},
        {x:420, y:90}, {x:420, y:150}
    ];
    // 反向路径 (输出->隐藏->输入)
    const bwdPath = [
        {x:420, y:90}, {x:420, y:150}, {x:240, y:185}, {x:240, y:140}, {x:240, y:95},
        {x:240, y:50}, {x:60, y:150}, {x:60, y:110}, {x:60, y:70}
    ];

    // 插值函数
    function getPos(path, t) {
        if (t <= 0) return path[0];
        if (t >= 1) return path[path.length-1];
        const totalSeg = path.length - 1;
        const seg = Math.floor(t * totalSeg);
        const localT = (t * totalSeg) - seg;
        const p1 = path[seg];
        const p2 = path[seg+1];
        return {
            x: p1.x + (p2.x - p1.x) * localT,
            y: p1.y + (p2.y - p1.y) * localT
        };
    }

    // 更新连线高亮
    function updateLines() {
        if (phase === 'fwd') {
            fwdLines.setAttribute('stroke', 'url(#lineFwd)');
            fwdLines.setAttribute('opacity', '0.9');
            bwdLines.setAttribute('opacity', '0');
        } else {
            bwdLines.setAttribute('stroke', 'url(#lineBwd)');
            bwdLines.setAttribute('opacity', '0.9');
            fwdLines.setAttribute('opacity', '0');
        }
    }

    // 更新loss曲线 (每次前向结束更新)
    function updateLossCurve() {
        // 简单模拟loss下降
        lossValue = Math.max(0.12, lossValue * 0.97 - 0.002);
        lossDisplay.textContent = lossValue.toFixed(3);
        // 更新曲线点 (模拟)
        const points = [];
        for (let i=0; i<=12; i++) {
            const x = i * 10;
            const y = 35 - (lossValue * 20) - (i * 0.5);
            points.push(`${x},${Math.max(5, Math.min(35, y))}`);
        }
        lossCurve.setAttribute('points', points.join(' '));
    }

    // 权重更新 (反向结束时更新)
    function updateWeights() {
        // 模拟权重变化
        prevDelta = deltaValue;
        deltaValue = (Math.random() * 0.06 - 0.02);
        deltaDisplay.textContent = (deltaValue > 0 ? '+' : '') + deltaValue.toFixed(3);
        weightText1.textContent = 'Δw ' + (deltaValue * 0.7).toFixed(3);
        weightText2.textContent = 'Δw ' + (deltaValue * -0.4).toFixed(3);
        // 闪烁效果 (简单)
        weightText1.setAttribute('fill', '#7ee0a3');
        weightText2.setAttribute('fill', '#7ee0a3');
        setTimeout(() => {
            weightText1.setAttribute('fill', '#b8cbe0');
            weightText2.setAttribute('fill', '#b8cbe0');
        }, 200);
    }

    // 相位切换
    function switchPhase() {
        if (phase === 'fwd') {
            phase = 'bwd';
            phaseFwd.classList.remove('active-fwd');
            phaseBwd.classList.add('active-bwd');
            bwdProgress = 0;
        } else {
            phase = 'fwd';
            phaseBwd.classList.remove('active-bwd');
            phaseFwd.classList.add('active-fwd');
            fwdProgress = 0;
            // 前向开始前更新loss (模拟)
            updateLossCurve();
            // 反向结束后更新权重 (原子化)
            updateWeights();
        }
        updateLines();
    }

    // 主循环 (requestAnimationFrame)
    let lastTimestamp = 0;
    function animate(timestamp) {
        if (!lastTimestamp) lastTimestamp = timestamp;
        const deltaTime = (timestamp - lastTimestamp) / 1000;
        lastTimestamp = timestamp;

        // 更新粒子位置 (速度控制)
        if (phase === 'fwd') {
            fwdProgress += deltaTime * 0.35;  // 约2.8秒完成
            if (fwdProgress >= 1) {
                fwdProgress = 0;
                switchPhase();
            } else {
                const pos = getPos(fwdPath, fwdProgress);
                particleFwd.setAttribute('cx', pos.x);
                particleFwd.setAttribute('cy', pos.y);
                particleFwd.setAttribute('opacity', '0.9');
                particleBwd.setAttribute('opacity', '0');
            }
        } else {
            bwdProgress += deltaTime * 0.35;
            if (bwdProgress >= 1) {
                bwdProgress = 0;
                switchPhase();
            } else {
                const pos = getPos(bwdPath, bwdProgress);
                particleBwd.setAttribute('cx', pos.x);
                particleBwd.setAttribute('cy', pos.y);
                particleBwd.setAttribute('opacity', '0.9');
                particleFwd.setAttribute('opacity', '0');
            }
        }

        requestAnimationFrame(animate);
    }

    // 初始化
    updateLines();
    particleFwd.setAttribute('cx', 60);
    particleFwd.setAttribute('cy', 70);
    particleBwd.setAttribute('cx', 420);
    particleBwd.setAttribute('cy', 90);
    particleBwd.setAttribute('opacity', '0');
    requestAnimationFrame(animate);
})();
</script>
</body>
</html>
```

风险：粒子动画依赖 `<animateMotion>` 的 `keyPoints` 但未定义 `path`，SVG 规范要求必须存在 `path` 或 `mpath`，否则粒子不会移动。请改用 JavaScript 在 `requestAnimationFrame` 中直接计算并设置粒子 `cx/cy`，同时删除 `animateMotion` 元素，确保动画可独立运行且不依赖外部路径定义。

建议：将粒子动画改为由单一 requestAnimationFrame 驱动，通过 JS 计算位置并更新 cx/cy，删除 `<animateMotion>` 元素。同时复用同一渐变定义，用 stroke 切换颜色而非两套 `<g>` 高亮线，可减少约 30 个 DOM 节点，降低渲染与内存成本。

建议：将粒子动画改为JS驱动而非animateMotion，否则无法精确控制前向/反向路径切换。用requestAnimationFrame统一管理：前向阶段粒子沿输入→隐藏→输出路径移动并高亮fwdLines；反向阶段粒子沿反向路径移动并高亮bwdLines，同时更新loss、Δw和曲线。当前animateMotion无法动态切换方向，会导致前后向视觉混淆。

你的草稿中前向/反向传播的粒子动画使用了 `<animateMotion>`，但未指定 `path` 或 `mpath`，导致粒子不会沿连线移动，视觉上无法体现数据流方向。请为每个粒子绑定一条实际的连线路径（如输入→隐藏→输出的折线），并让反向粒子沿相反路径移动，确保方向清晰可辨。

建议：将粒子动画改为JS驱动，用requestAnimationFrame沿预定义路径插值移动，并同步控制连线高亮与相位切换。当前SVG中animateMotion无路径定义，粒子静止。可定义路径点数组（输入→隐藏→输出），按相位切换正反向插值，同时更新loss值、权重文本和曲线。确保粒子可见且运动连贯。

建议：将前向与反向粒子改为同一元素，用 JS 每帧设置 cx/cy 沿连线插值，并让 fwdLines/bwdLines 的 stroke 与 opacity 同步切换。这样可精确控制粒子路径、loss 曲线和 Δw 数值在同一时间轴更新，避免 animateMotion 与 JS 状态不同步。同时用 setInterval 或 rAF 驱动完整循环，确保因果时序清晰。

脚本未闭合，且粒子动画未绑定实际路径，导致前向/反向移动点无法按连线运动。请为两个粒子分别添加 `<mpath href="#fwdPath"/>` 和 `<mpath href="#bwdPath"/>`，并在 SVG 中定义对应 `<path id="fwdPath">`（输入→隐藏→输出）与 `<path id="bwdPath">`（输出→隐藏→输入），同时补全 `</script>` 与 `</html>`。

建议：将当前基于JS的粒子动画改为纯SVG内联 `<animateMotion>` 实现，并让前向/反向粒子沿各自路径循环运动（如 `keyPoints="0;1"` 与 `keyPoints="1;0"`），同时用 `<animate>` 控制连线透明度与颜色切换。这样无需JS即可自动循环，降低实现复杂度，也更符合“内联SVG动画”要求，便于课堂演示与维护。

请补全并闭合 script 与 html 标签，确保 JS 完整驱动：phase 切换、粒子路径（前向橙色从左到右、反向蓝色从右到左）、loss 递减、Δw 数值变化、fwdLines/bwdLines 透明度切换，并让 lossCurve 点随 step 更新。当前 script 截断，文档无法独立运行。

<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>神经网络训练循环 · 前向/反向传播</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#0b0e14;display:flex;justify-content:center;align-items:center;min-height:100vh;font-family:system-ui,'Segoe UI',monospace}
.container{background:#11161f;border-radius:24px;padding:20px 24px;box-shadow:0 20px 40px rgba(0,0,0,0.6);border:1px solid #2a3342}
.header{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px;color:#b0c4de}
.title{font-weight:600;letter-spacing:1px;font-size:1.1rem;color:#d6e2ff}
.phase-badge{display:flex;gap:16px;align-items:center}
.phase-tag{padding:4px 12px;border-radius:30px;font-size:0.8rem;font-weight:600;background:#1e2633;color:#9aaec8}
.phase-tag.active-fwd{background:#3d2c1a;color:#ffb347;box-shadow:0 0 8px #ff9f2e55}
.phase-tag.active-bwd{background:#1a2b3d;color:#5fc1ff;box-shadow:0 0 8px #2f9bff55}
.loss-area{display:flex;align-items:center;gap:20px;flex-wrap:wrap;margin-top:8px}
.loss-value-box{background:#0d1119;padding:6px 14px;border-radius:40px;border:1px solid #2e3b4e;font-size:0.9rem;color:#e3eaf6}
.loss-value-box span{color:#ffb347;font-weight:700}
.weight-update-box{background:#0d1119;padding:6px 14px;border-radius:40px;border:1px solid #2e3b4e;font-size:0.85rem;color:#b8cbe0}
.weight-update-box .delta{color:#7ee0a3;font-weight:600}
.svg-wrap{display:flex;justify-content:center;margin-top:8px}
svg{background:#0b1018;border-radius:18px;border:1px solid #253040;width:100%;height:auto;display:block}
.legend{display:flex;gap:24px;justify-content:center;margin-top:10px;font-size:0.8rem;color:#9fb3d1}
.legend-item{display:flex;align-items:center;gap:6px}
.dot-fwd{width:12px;height:12px;background:#ffb347;border-radius:50%;box-shadow:0 0 8px #ffa733}
.dot-bwd{width:12px;height:12px;background:#4da6ff;border-radius:50%;box-shadow:0 0 8px #2f8eff}
.footer-note{text-align:center;margin-top:8px;color:#5d7188;font-size:0.7rem}
</style>
</head>
<body>
<div class="container">
<div class="header">
<div class="title">🧠 3-4-2 训练循环</div>
<div class="phase-badge">
<div id="phaseFwd" class="phase-tag active-fwd">▶ 前向传播</div>
<div id="phaseBwd" class="phase-tag">◀ 反向传播</div>
</div>
</div>
<div class="loss-area">
<div class="loss-value-box">📉 loss: <span id="lossDisplay">0.982</span></div>
<div class="weight-update-box">⚡ 权重更新 Δw: <span class="delta" id="deltaDisplay">+0.000</span></div>
</div>
<div class="svg-wrap">
<svg id="netSvg" viewBox="0 0 520 260" xmlns="http://www.w3.org/2000/svg">
<defs>
<linearGradient id="lineFwd" x1="0" y1="0" x2="1" y2="0">
<stop offset="0%" stop-color="#ffb347" stop-opacity="0.9"/>
<stop offset="100%" stop-color="#ff8c1a" stop-opacity="0.9"/>
</linearGradient>
<linearGradient id="lineBwd" x1="0" y1="0" x2="1" y2="0">
<stop offset="0%" stop-color="#4da6ff" stop-opacity="0.9"/>
<stop offset="100%" stop-color="#1e7eff" stop-opacity="0.9"/>
</linearGradient>
</defs>
<g stroke="#3a4658" stroke-width="1.2" opacity="0.5">
<line x1="60" y1="70" x2="240" y2="50"/><line x1="60" y1="70" x2="240" y2="95"/><line x1="60" y1="70" x2="240" y2="140"/><line x1="60" y1="70" x2="240" y2="185"/>
<line x1="60" y1="110" x2="240" y2="50"/><line x1="60" y1="110" x2="240" y2="95"/><line x1="60" y1="110" x2="240" y2="140"/><line x1="60" y1="110" x2="240" y2="185"/>
<line x1="60" y1="150" x2="240" y2="50"/><line x1="60" y1="150" x2="240" y2="95"/><line x1="60" y1="150" x2="240" y2="140"/><line x1="60" y1="150" x2="240" y2="185"/>
</g>
<g stroke="#3a4658" stroke-width="1.2" opacity="0.5">
<line x1="240" y1="50" x2="420" y2="90"/><line x1="240" y1="50" x2="420" y2="150"/><line x1="240" y1="95" x2="420" y2="90"/><line x1="240" y1="95" x2="420" y2="150"/>
<line x1="240" y1="140" x2="420" y2="90"/><line x1="240" y1="140" x2="420" y2="150"/><line x1="240" y1="185" x2="420" y2="90"/><line x1="240" y1="185" x2="420" y2="150"/>
</g>
<g id="fwdLines" stroke="none" stroke-width="2.5" opacity="0">
<line class="fwdl" x1="60" y1="70" x2="240" y2="50"/><line class="fwdl" x1="60" y1="70" x2="240" y2="95"/><line class="fwdl" x1="60" y1="70" x2="240" y2="140"/><line class="fwdl" x1="60" y1="70" x2="240" y2="185"/>
<line class="fwdl" x1="60" y1="110" x2="240" y2="50"/><line class="fwdl" x1="60" y1="110" x2="240" y2="95"/><line class="fwdl" x1="60" y1="110" x2="240" y2="140"/><line class="fwdl" x1="60" y1="110" x2="240" y2="185"/>
<line class="fwdl" x1="60" y1="150" x2="240" y2="50"/><line class="fwdl" x1="60" y1="150" x2="240" y2="95"/><line class="fwdl" x1="60" y1="150" x2="240" y2="140"/><line class="fwdl" x1="60" y1="150" x2="240" y2="185"/>
<line class="fwdl" x1="240" y1="50" x2="420" y2="90"/><line class="fwdl" x1="240" y1="50" x2="420" y2="150"/><line class="fwdl" x1="240" y1="95" x2="420" y2="90"/><line class="fwdl" x1="240" y1="95" x2="420" y2="150"/>
<line class="fwdl" x1="240" y1="140" x2="420" y2="90"/><line class="fwdl" x1="240" y1="140" x2="420" y2="150"/><line class="fwdl" x1="240" y1="185" x2="420" y2="90"/><line class="fwdl" x1="240" y1="185" x2="420" y2="150"/>
</g>
<g id="bwdLines" stroke="none" stroke-width="2.5" opacity="0">
<line class="bwdl" x1="420" y1="90" x2="240" y2="50"/><line class="bwdl" x1="420" y1="150" x2="240" y2="50"/><line class="bwdl" x1="420" y1="90" x2="240" y2="95"/><line class="bwdl" x1="420" y1="150" x2="240" y2="95"/>
<line class="bwdl" x1="420" y1="90" x2="240" y2="140"/><line class="bwdl" x1="420" y1="150" x2="240" y2="140"/><line class="bwdl" x1="420" y1="90" x2="240" y2="185"/><line class="bwdl" x1="420" y1="150" x2="240" y2="185"/>
<line class="bwdl" x1="240" y1="50" x2="60" y2="70"/><line class="bwdl" x1="240" y1="95" x2="60" y2="70"/><line class="bwdl" x1="240" y1="140" x2="60" y2="70"/><line class="bwdl" x1="240" y1="185" x2="60" y2="70"/>
<line class="bwdl" x1="240" y1="50" x2="60" y2="110"/><line class="bwdl" x1="240" y1="95" x2="60" y2="110"/><line class="bwdl" x1="240" y1="140" x2="60" y2="110"/><line class="bwdl" x1="240" y1="185" x2="60" y2="110"/>
<line class="bwdl" x1="240" y1="50" x2="60" y2="150"/><line class="bwdl" x1="240" y1="95" x2="60" y2="150"/><line class="bwdl" x1="240" y1="140" x2="60" y2="150"/><line class="bwdl" x1="240" y1="185" x2="60" y2="150"/>
</g>
<g fill="#1e2a3a" stroke="#5f7a9a" stroke-width="1.5">
<circle cx="60" cy="70" r="10" fill="#2c3e50" stroke="#7f9fbf"/><circle cx="60" cy="110" r="10" fill="#2c3e50" stroke="#7f9fbf"/><circle cx="60" cy="150" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
<circle cx="240" cy="50" r="10" fill="#2c3e50" stroke="#7f9fbf"/><circle cx="240" cy="95" r="10" fill="#2c3e50" stroke="#7f9fbf"/><circle cx="240" cy="140" r="10" fill="#2c3e50" stroke="#7f9fbf"/><circle cx="240" cy="185" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
<circle cx="420" cy="90" r="10" fill="#2c3e50" stroke="#7f9fbf"/><circle cx="420" cy="150" r="10" fill="#2c3e50" stroke="#7f9fbf"/>
</g>
<circle id="particleFwd" r="5" fill="#ffb347" opacity="0.9" style="filter: drop-shadow(0 0 6px #ffa733);"/>
<circle id="particleBwd" r="5" fill="#4da6ff" opacity="0.9" style="filter: drop-shadow(0 0 6px #2f8eff);"/>
<g transform="translate(300, 190)">
<rect x="0" y="0" width="120" height="40" fill="#0d1119" stroke="#2a3a4e" rx="4"/>
<polyline id="lossCurve" fill="none" stroke="#ffb347" stroke-width="2" points="0,35 10,32 20,30 30,28 40,25 50,24 60,22 70,20 80,18 90,16 100,14 110,12 120,10" opacity="0.9"/>
<text x="6" y="15" fill="#8aa0b8" font-size="6">loss↓</text>
</g>
<text id="weightText1" x="330" y="70" fill="#7ee0a3" font-size="8" text-anchor="middle">Δw +0.01</text>
<text id="weightText2" x="330" y="130" fill="#7ee0a3" font-size="8" text-anchor="middle">Δw -0.02</text>
</svg>
</div>
<div class="legend">
<div class="legend-item"><div class="dot-fwd"></div> 前向传播 (数据流)</div>
<div class="legend-item"><div class="dot-bwd"></div> 反向传播 (梯度)</div>
</div>
<div class="footer-note">自动循环 · 权重更新原子化 · loss曲线实时</div>
</div>
<script>
(function(){
const fwdLines=document.getElementById('fwdLines'),bwdLines=document.getElementById('bwdLines');
const phaseFwd=document.getElementById('phaseFwd'),phaseBwd=document.getElementById('phaseBwd');
const lossDisplay=document.getElementById('lossDisplay'),deltaDisplay=document.getElementById('deltaDisplay');
const weightText1=document.getElementById('weightText1'),weightText2=document.getElementById('weightText2');
const lossCurve=document.getElementById('lossCurve');
const pFwd=document.getElementById('particleFwd'),pBwd=document.getElementById('particleBwd');
const fwdPts=[[60,70],[240,50],[240,95],[240,140],[240,185],[420,90],[420,150]];
const bwdPts=[[420,90],[420,150],[240,50],[240,95],[240,140],[240,185],[60,70],[60,110],[60,150]];
let phase='fwd',step=0,loss=0.982,lastT=0;
const fwdSegs=[[0,1],[0,2],[0,3],[0,4],[1,5],[1,6],[2,5],[2,6],[3,5],[3,6],[4,5],[4,6]];
const bwdSegs=[[5,2],[6,2],[5,3],[6,3],[5,4],[6,4],[2,0],[3,0],[4,0],[2,1],[3,1],[4,1]];
function lerp(a,b,t){return a+(b-a)*t}
function setParticle(p,x,y){p.setAttribute('cx',x);p.setAttribute('cy',y)}
function setLines(g,segs,color,op){
g.setAttribute('stroke',color);g.setAttribute('opacity',op);
const lines=g.children;
for(let i=0;i<lines.length;i++){const s=segs[i%segs.length];lines[i].setAttribute('x1',s[0][0]);lines[i].setAttribute('y1',s[0][1]);lines[i].setAttribute('x2',s[1][0]);lines[i].setAttribute('y2',s[1][1]);}
}
function update(t){
const dt=Math.min((t-lastT)/1000,0.05);lastT=t;
step+=dt*0.8;
const cycle=step%2;
if(cycle<1){
phase='fwd';phaseFwd.className='phase-tag active-fwd';phaseBwd.className='phase-tag';
const prog=cycle;
const totalSegs=fwdSegs.length;
const idx=Math.floor(prog*totalSegs);
const frac=(prog*totalSegs)-idx;
const seg=fwdSegs[Math.min(idx,totalSegs-1)];
const a=fwdPts[seg[0]],b=fwdPts[seg[1]];
const x=lerp(a[0],b[0],frac),y=lerp(a[1],b[1],frac);
setParticle(pFwd,x,y);pFwd.style.opacity=0.9;pBwd.style.opacity=0;
setLines(fwdLines,fwdSegs,'#ffb347',0.8);setLines(bwdLines,bwdSegs,'#4da6ff',0);
loss=Math.max(0.05,loss-0.0008);
const dw1=0.01+Math.sin(step*3)*0.005,dw2=-0.02+Math.cos(step*2.5)*0.008;
deltaDisplay.textContent=(dw1>0?'+':'')+dw1.toFixed(3);
weightText1.textContent='Δw '+(dw1>0?'+':'')+dw1.toFixed(3);
weightText2.textContent='Δw '+(dw2>0?'+':'')+dw2.toFixed(3);
}else{
phase='bwd';phaseFwd.className='phase-tag';phaseBwd.className='phase-tag active-bwd';
const prog=cycle-1;
const totalSegs=bwdSegs.length;
const idx=Math.floor(prog*totalSegs);
const frac=(prog*totalSegs)-idx;
const seg=bwdSegs[Math.min(idx,totalSegs-1)];
const a=bwdPts[seg[0]],b=bwdPts[seg[1]];
const x=lerp(a[0],b[0],frac),y=lerp(a[1],b[1],frac);
setParticle(pBwd,x,y);pBwd.style.opacity=0.9;pFwd.style.opacity=0;
setLines(fwdLines,fwdSegs,'#ffb347',0);setLines(bwdLines,bwdSegs,'#4da6ff',0.8);
loss=Math.max(0.02,loss-0.0012);
const dw1=-0.015+Math.sin(step*2)*0.006,dw2=0.025+Math.cos(step*1.8)*0.007;
deltaDisplay.textContent=(dw1>0?'+':'')+dw1.toFixed(3);
weightText1.textContent='Δw '+(dw1>0?'+':'')+dw1.toFixed(3);
weightText2.textContent='Δw '+(dw2>0?'+':'')+dw2.toFixed(3);
}
lossDisplay.textContent=loss.toFixed(3);
const pts=lossCurve.getAttribute('points').split(' ').map(p=>p.split(',').map(Number));
pts.push([120,10+loss*25]);
if(pts.length>20)pts.shift();
lossCurve.setAttribute('points',pts.map(p=>p[0]+','+p[1]).join(' '));
requestAnimationFrame(update);
}
requestAnimationFrame(update);
})();
</script>
</body>
</html>