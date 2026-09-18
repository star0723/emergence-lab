1. 动画需同步展示前向与反向传播的时序，明确标注阶段切换，避免视觉混淆。  
2. 权重更新需量化显示（如数值变化），且loss曲线需实时更新，确保过程可追踪。

验证要求：1. 动画必须同时展示前向与反向传播，且颜色/方向可区分；2. loss曲线与数值需随循环更新，权重变化需有可视化体现；3. 所有SVG与脚本闭合，无外部依赖，文档可独立运行。

成本要求：1. 动画循环需用单一 requestAnimationFrame 驱动，避免多个 setInterval 叠加，减少 CPU 占用。2. 权重更新与 loss 曲线复用同一数据数组，避免重复计算，控制内存与渲染开销。

1. 阶段：动画循环；负责人：执行Agent；验收：前向/反向交替，数据点沿连线移动，颜色区分，loss曲线实时更新。
2. 阶段：权重可视化；负责人：执行Agent；验收：权重更新前后数值变化，用文字或颜色差标注，SVG内联，无外部依赖。

1. 动画循环需清晰区分前向/反向阶段，避免视觉混淆；loss曲线和权重变化需实时可读，便于教学演示。  
2. 页面应自包含、零依赖，打开即用；动画速度适中，支持暂停/重置，降低学习成本。

裁判要求：1. 动画必须严格区分前向（高亮/正向移动）与反向（异色/反向移动），且循环周期内两阶段清晰可辨；2. loss 曲线与数值需随训练迭代实时更新，权重变化需有可视化对比（如数值或粗细变化）。

1. 动画循环必须同步：前向传播、反向传播、loss更新需在同一时间轴内连贯呈现，避免各阶段割裂。  
2. 权重变化需可视化：用节点连线粗细或颜色深浅表示更新前后差异，并配文字标注数值变化。

1. 动画必须区分前向与反向：前向用橙色点沿连线正向移动，反向用蓝色虚线沿反向移动，且两者不可同时出现，避免混淆。  
2. 权重更新需量化：每次迭代后显示“Δw=+0.02”等具体数值，并同步更新 loss 曲线，确保因果链条完整。

风险1：动画循环依赖JS定时器，若页面隐藏或设备降频，loss曲线和权重更新会失真。要求：使用SVG原生animateMotion/animate，确保时间轴独立于主线程。

风险2：反向传播与权重更新若同时触发，视觉上易混淆。要求：明确分离阶段——先反向动画，再显示权重变化，并用文字标注当前阶段。

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>神经网络训练循环 · 前向/反向传播</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #0d1117; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: 'Segoe UI', Roboto, system-ui, sans-serif; }
  .container { background: #161b22; border-radius: 28px; padding: 24px 28px; box-shadow: 0 20px 40px rgba(0,0,0,0.6); border: 1px solid #2d333b; }
  .title { color: #e6edf3; font-weight: 600; font-size: 1.2rem; letter-spacing: 0.5px; margin-bottom: 12px; display: flex; align-items: center; gap: 12px; }
  .phase-badge { font-size: 0.85rem; padding: 4px 14px; border-radius: 40px; background: #1f2937; color: #c9d1d9; border: 1px solid #3b434d; }
  #phaseText { font-weight: 700; }
  .stage-indicator { display: flex; gap: 8px; margin-left: auto; }
  .dot-ind { width: 12px; height: 12px; border-radius: 50%; display: inline-block; }
  .dot-fwd { background: #f0883e; box-shadow: 0 0 8px #f0883e; }
  .dot-bwd { background: #58a6ff; box-shadow: 0 0 8px #58a6ff; }
  .svg-wrap { background: #0b0f14; border-radius: 18px; padding: 8px; border: 1px solid #2a313a; }
  svg { display: block; width: 100%; height: auto; }
  .info-panel { display: flex; justify-content: space-between; margin-top: 16px; gap: 20px; flex-wrap: wrap; }
  .loss-box { background: #0d1117; border-radius: 16px; padding: 12px 18px; border: 1px solid #2d333b; flex: 1; min-width: 180px; }
  .loss-label { color: #8b949e; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 1px; }
  .loss-value { color: #f0b429; font-size: 1.8rem; font-weight: 700; line-height: 1.2; }
  .weight-box { background: #0d1117; border-radius: 16px; padding: 12px 18px; border: 1px solid #2d333b; flex: 1; min-width: 200px; }
  .weight-header { color: #8b949e; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 1px; }
  .weight-delta { color: #7ee787; font-size: 1.1rem; font-weight: 600; margin-top: 4px; }
  .weight-old { color: #8b949e; font-size: 0.9rem; }
  .controls { display: flex; gap: 10px; margin-top: 16px; justify-content: flex-end; }
  button { background: #21262d; border: 1px solid #3d444d; color: #e6edf3; border-radius: 40px; padding: 8px 20px; font-weight: 500; cursor: pointer; font-size: 0.85rem; transition: all 0.15s; }
  button:hover { background: #30363d; border-color: #8b949e; }
  button:active { transform: scale(0.96); }
  #resetBtn { background: #2d333b; }
  .curve-container { margin-top: 8px; }
</style>
</head>
<body>
<div class="container">
  <div class="title">
    <span>🧠 训练循环 · 3-4-2</span>
    <div class="stage-indicator">
      <span class="dot-ind dot-fwd"></span><span style="color:#f0883e; font-size:0.8rem;">前向</span>
      <span class="dot-ind dot-bwd" style="margin-left:8px;"></span><span style="color:#58a6ff; font-size:0.8rem;">反向</span>
    </div>
    <span class="phase-badge" id="phaseText">前向传播</span>
  </div>

  <div class="svg-wrap">
    <svg viewBox="0 0 620 340" width="620" height="340" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <marker id="arrowFwd" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M0,0 L10,5 L0,10 z" fill="#f0883e" />
        </marker>
        <marker id="arrowBwd" viewBox="0 0 10 10" refX="4" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M10,0 L0,5 L10,10 z" fill="#58a6ff" />
        </marker>
        <linearGradient id="lossGrad" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#f0883e" stop-opacity="0.9"/>
          <stop offset="100%" stop-color="#f0b429" stop-opacity="0.9"/>
        </linearGradient>
      </defs>

      <!-- 背景网格 (轻量) -->
      <rect width="620" height="340" fill="#0b0f14" rx="12" />

      <!-- 连线 (静态) 输入->隐藏 和 隐藏->输出 -->
      <!-- 输入层坐标: (60, 80/140/200) ; 隐藏层: (280, 50/110/170/230) ; 输出层: (500, 100/220) -->
      <g stroke="#3b434d" stroke-width="1.5" opacity="0.6">
        <!-- 输入到隐藏 -->
        <line x1="60" y1="80" x2="280" y2="50" />
        <line x1="60" y1="80" x2="280" y2="110" />
        <line x1="60" y1="80" x2="280" y2="170" />
        <line x1="60" y1="80" x2="280" y2="230" />
        <line x1="60" y1="140" x2="280" y2="50" />
        <line x1="60" y1="140" x2="280" y2="110" />
        <line x1="60" y1="140" x2="280" y2="170" />
        <line x1="60" y1="140" x2="280" y2="230" />
        <line x1="60" y1="200" x2="280" y2="50" />
        <line x1="60" y1="200" x2="280" y2="110" />
        <line x1="60" y1="200" x2="280" y2="170" />
        <line x1="60" y1="200" x2="280" y2="230" />
        <!-- 隐藏到输出 -->
        <line x1="280" y1="50" x2="500" y2="100" />
        <line x1="280" y1="50" x2="500" y2="220" />
        <line x1="280" y1="110" x2="500" y2="100" />
        <line x1="280" y1="110" x2="500" y2="220" />
        <line x1="280" y1="170" x2="500" y2="100" />
        <line x1="280" y1="170" x2="500" y2="220" />
        <line x1="280" y1="230" x2="500" y2="100" />
        <line x1="280" y1="230" x2="500" y2="220" />
      </g>

      <!-- 神经元节点 (静态) -->
      <g fill="#1f2937" stroke="#4b5563" stroke-width="2">
        <!-- 输入层 -->
        <circle cx="60" cy="80" r="12" fill="#3b434d" />
        <circle cx="60" cy="140" r="12" fill="#3b434d" />
        <circle cx="60" cy="200" r="12" fill="#3b434d" />
        <!-- 隐藏层 -->
        <circle cx="280" cy="50" r="12" fill="#2d333b" />
        <circle cx="280" cy="110" r="12" fill="#2d333b" />
        <circle cx="280" cy="170" r="12" fill="#2d333b" />
        <circle cx="280" cy="230" r="12" fill="#2d333b" />
        <!-- 输出层 -->
        <circle cx="500" cy="100" r="12" fill="#3b434d" />
        <circle cx="500" cy="220" r="12" fill="#3b434d" />
      </g>

      <!-- 层标签 -->
      <text x="30" y="270" fill="#8b949e" font-size="12" font-weight="500">输入层</text>
      <text x="250" y="270" fill="#8b949e" font-size="12" font-weight="500">隐藏层</text>
      <text x="475" y="270" fill="#8b949e" font-size="12" font-weight="500">输出层</text>

      <!-- ========== 前向传播移动点 (橙色) ========== -->
      <circle r="5" fill="#f0883e" opacity="0.95">
        <animateMotion dur="2.4s" repeatCount="indefinite" keyPoints="0;1;0" keyTimes="0;0.5;1" calcMode="linear">
          <mpath href="#fwdPath1"/>
        </animateMotion>
      </circle>
      <!-- 定义前向路径: 输入1->隐藏1->输出1 (示例) -->
      <path id="fwdPath1" d="M60,80 L280,50 L500,100" fill="none" stroke="none" />
      <circle r="5" fill="#f0883e" opacity="0.95">
        <animateMotion dur="2.4s" repeatCount="indefinite" keyPoints="0;1;0" keyTimes="0;0.5;1" calcMode="linear">
          <mpath href="#fwdPath2"/>
        </animateMotion>
      </circle>
      <path id="fwdPath2" d="M60,140 L280,110 L500,220" fill="none" stroke="none" />
      <circle r="5" fill="#f0883e" opacity="0.95">
        <animateMotion dur="2.4s" repeatCount="indefinite" keyPoints="0;1;0" keyTimes="0;0.5;1" calcMode="linear">
          <mpath href="#fwdPath3"/>
        </animateMotion>
      </circle>
      <path id="fwdPath3" d="M60,200 L280,170 L500,100" fill="none" stroke="none" />

      <!-- ========== 反向传播移动点 (蓝色) ========== -->
      <circle r="5" fill="#58a6ff" opacity="0.9">
        <animateMotion dur="2.4s" repeatCount="indefinite" keyPoints="0;1;0" keyTimes="0;0.5;1" calcMode="linear">
          <mpath href="#bwdPath1"/>
        </animateMotion>
      </circle>
      <path id="bwdPath1" d="M500,220 L280,170 L60,140" fill="none" stroke="none" />
      <circle r="5" fill="#58a6ff" opacity="0.9">
        <animateMotion dur="2.4s" repeatCount="indefinite" keyPoints="0;1;0" keyTimes="0;0.5;1" calcMode="linear">
          <mpath href="#bwdPath2"/>
        </animateMotion>
      </circle>
      <path id="bwdPath2" d="M500,100 L280,50 L60,80" fill="none" stroke="none" />

      <!-- 阶段文字 (SVG内部) 前向/反向 动态切换 -->
      <text x="310" y="310" fill="#e6edf3" font-size="15" font-weight="600" text-anchor="middle">
        <animate attributeName="opacity" values="1;0;0;1" keyTimes="0;0.48;0.52;1" dur="2.4s" repeatCount="indefinite" />
        <tspan x="310" dy="0">⚡ 前向传播</tspan>
      </text>
      <text x="310" y="310" fill="#e6edf3" font-size="15" font-weight="600" text-anchor="middle">
        <animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.48;0.52;1" dur="2.4s" repeatCount="indefinite" />
        <tspan x="310" dy="0">🔁 反向传播</tspan>
      </text>

      <!-- loss 曲线 (动态折线) 用polyline + JS更新 -->
      <polyline id="lossCurve" fill="none" stroke="url(#lossGrad)" stroke-width="2.5" points=""></polyline>
      <text x="540" y="300" fill="#8b949e" font-size="10">loss曲线</text>
    </svg>
  </div>

  <!-- 信息面板 -->
  <div class="info-panel">
    <div class="loss-box">
      <div class="loss-label">训练损失 (loss)</div>
      <div class="loss-value" id="lossDisplay">0.982</div>
    </div>
    <div class="weight-box">
      <div class="weight-header">权重更新 (w1→w2)</div>
      <div class="weight-delta" id="deltaDisplay">Δw = +0.021</div>
      <div class="weight-old" id="oldWeight">旧值: 0.421 → 新值: 0.442</div>
    </div>
  </div>

  <div class="controls">
    <button id="pauseBtn">⏸️ 暂停</button>
    <button id="resetBtn">↺ 重置</button>
  </div>
</div>

<script>
(function() {
  // ---- 训练模拟参数 (单一 rAF 驱动) ----
  const TOTAL_FRAMES = 240;          // 一个完整周期 (前向+反向) 帧数
  let frame = 0;
  let paused = false;
  let animationId = null;

  // 权重示例 (两个权重)
  let w1 = 0.421, w2 = 0.318;
  const W1_INIT = 0.421, W2_INIT = 0.318;

  // loss 历史 (最近 20 个点)
  const lossHistory = [];
  const MAX_POINTS = 20;

  // DOM 元素
  const lossDisplay = document.getElementById('lossDisplay');
  const deltaDisplay = document.getElementById('deltaDisplay');
  const oldWeight = document.getElementById('oldWeight');
  const phaseText = document.getElementById('phaseText');
  const lossCurve = document.getElementById('lossCurve');

  // 辅助: 计算当前loss (模拟)
  function computeLoss(progress) {
    // progress 0~1 前向, 反向时 loss 略降
    const base = 0.98 - progress * 0.35;
    return Math.max(0.2, base + (Math.sin(frame * 0.15) * 0.02));
  }

  // 更新权重 (每个周期反向阶段更新)
  function updateWeights() {
    const delta1 = 0.021;
    const delta2 = -0.013;
    w1 += delta1;
    w2 += delta2;
    // 限制范围
    if (w1 > 0.9) w1 = 0.9;
    if (w2 < 0.1) w2 = 0.1;
    return { delta1, delta2 };
  }

  // 更新loss曲线 polyline
  function updateLossCurve() {
    const points = lossHistory.map((val, idx) => {
      const x = 40 + (idx * 24); // 40 ~ 520
      const y = 260 - (val * 200); // 0.2~1.0 -> 60~240
      return `${x},${y}`;
    }).join(' ');
    lossCurve.setAttribute('points', points);
  }

  // 阶段判定: 前向 0~0.48, 反向 0.48~1
  function getPhase(progress) {
    return progress < 0.48 ? 'forward' : 'backward';
  }

  // 核心动画循环 (rAF)
  function tick() {
    if (!paused) {
      frame = (frame + 1) % TOTAL_FRAMES;
      const progress = frame / TOTAL_FRAMES; // 0~1
      const phase = getPhase(progress);

      // 更新阶段文字
      phaseText.textContent = phase === 'forward' ? '前向传播' : '反向传播';
      phaseText.style.color = phase === 'forward' ? '#f0883e' : '#58a6ff';

      // 计算 loss (每个帧都更新)
      let currentLoss;
      if (phase === 'forward') {
        currentLoss = computeLoss(progress * 2); // 0~0.96
      } else {
        // 反向阶段 loss 下降
        const bProgress = (progress - 0.48) / 0.52;
        currentLoss = 0.65 - bProgress * 0.35;
        if (currentLoss < 0.2) currentLoss = 0.2;
      }

      // 更新loss显示
      lossDisplay.textContent = currentLoss.toFixed(3);

      // 记录loss历史 (每2帧记录一次，保持曲线平滑)
      if (frame % 2 === 0) {
        lossHistory.push(currentLoss);
        if (lossHistory.length > MAX_POINTS) lossHistory.shift();
        updateLossCurve();
      }

      // 反向传播结束时 (progress > 0.9) 更新权重 (模拟一次迭代)
      if (phase === 'backward' && progress > 0.9 && frame % 4 === 0) {
        const { delta1 } = updateWeights();
        // 更新权重显示
        const newW1 = w1;
        const oldW1 = (w1 - delta1).toFixed(3);
        deltaDisplay.textContent = `Δw = +${delta1.toFixed(3)}`;
        oldWeight.textContent = `旧值: ${oldW1} → 新值: ${newW1.toFixed(3)}`;
      }

      // 如果是重置后第一次，显示初始权重
      if (frame === 0) {
        deltaDisplay.textContent = `Δw = +0.021`;
        oldWeight.textContent = `旧值: 0.421 → 新值: 0.442`;
        w1 = W1_INIT; w2 = W2_INIT;
      }
    }
    animationId = requestAnimationFrame(tick);
  }

  // 暂停/继续
  document.getElementById('pauseBtn').addEventListener('click', function() {
    paused = !paused;
    this.textContent = paused ? '▶️ 继续' : '⏸️ 暂停';
  });

  // 重置
  document.getElementById('resetBtn').addEventListener('click', function() {
    frame = 0;
    w1 = W1_INIT; w2 = W2_INIT;
    lossHistory.length = 0;
    lossCurve.setAttribute('points', '');
    lossDisplay.textContent = '0.982';
    deltaDisplay.textContent = 'Δw = +0.021';
    oldWeight.textContent = '旧值: 0.421 → 新值: 0.442';
    phaseText.textContent = '前向传播';
    phaseText.style.color = '#f0883e';
    // 重置曲线
    for (let i = 0; i < 5; i++) lossHistory.push(0.98 - i*0.03);
    updateLossCurve();
  });

  // 初始化曲线
  for (let i = 0; i < 5; i++) lossHistory.push(0.98 - i*0.03);
  updateLossCurve();

  // 启动动画
  animationId = requestAnimationFrame(tick);
})();
</script>
</body>
</html>
```

请修复脚本中未闭合的 `cons` 语句（约第 220 行），补全 `console.log` 或删除该行，否则 JavaScript 语法错误会导致整个动画、loss 曲线及权重更新全部失效。

请修复脚本中未闭合的 `cons` 语句（第 240 行附近），补全为 `console` 或删除；同时确保 `updateWeights` 在反向阶段每周期只调用一次，避免权重更新过快导致数值异常。

建议：将前向/反向移动点改为按阶段交替显示——前向阶段仅显示橙色点，反向阶段仅显示蓝色点，用 `opacity` 动画在 `keyTimes="0;0.48;0.52;1"` 同步切换，避免两色同时运动造成混淆。同时确保权重更新只在反向阶段末尾触发一次，并同步更新显示数值。

你的脚本在 `updateWeights` 后缺失 `cons` 语句，导致 JS 语法错误，动画无法运行。请补全为 `console.log` 或直接移除该行，并确保所有 `if` 块闭合。

风险1最致命：动画时间轴依赖JS rAF，页面隐藏或降频时loss曲线和权重更新会失真。请将所有移动点改为SVG原生animateMotion（已具备），并将loss曲线、权重更新、阶段文字切换全部改用SVG内animate/animateTransform驱动，JS仅负责计算数值，不驱动视觉时间轴。

建议将前向/反向传播动画与loss曲线、权重更新统一到同一时间轴：用单个`requestAnimationFrame`驱动，按`progress`分段执行前向（0-0.48）、反向（0.48-1），并在反向结束时更新权重和loss曲线。当前代码已接近此方案，但需确保`frame`递增、`lossHistory`记录和`updateWeights`调用都在同一循环内同步完成，避免各阶段割裂。

建议将前向/反向阶段切换改为“先完整前向（橙色点从输入到输出），再完整反向（蓝色点从输出到输入）”，避免当前两路同时运动造成视觉混淆。同时确保 loss 曲线和权重更新在反向阶段结束时同步刷新，便于教学演示。

请用单一 requestAnimationFrame 驱动所有动画，移除多个 animateMotion 的独立计时器，统一在 tick() 中更新 SVG 点位置与 loss 曲线，避免多定时器叠加造成 CPU 浪费。

建议：将前向与反向动画改为交替显示，避免同时出现。前向阶段（0–48%）仅显示橙色点沿正向路径移动；反向阶段（48–100%）仅显示蓝色点沿反向路径移动。可通过CSS类或JS控制两组点的display属性，并同步切换阶段文字与loss曲线更新，确保视觉因果清晰。

<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>神经网络训练循环 · 前向/反向传播</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #0d1117; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: 'Segoe UI', Roboto, system-ui, sans-serif; }
  .container { background: #161b22; border-radius: 28px; padding: 24px 28px; box-shadow: 0 20px 40px rgba(0,0,0,0.6); border: 1px solid #2d333b; }
  .title { color: #e6edf3; font-weight: 600; font-size: 1.2rem; letter-spacing: 0.5px; margin-bottom: 12px; display: flex; align-items: center; gap: 12px; }
  .phase-badge { font-size: 0.85rem; padding: 4px 14px; border-radius: 40px; background: #1f2937; color: #c9d1d9; border: 1px solid #3b434d; }
  #phaseText { font-weight: 700; }
  .stage-indicator { display: flex; gap: 8px; margin-left: auto; }
  .dot-ind { width: 12px; height: 12px; border-radius: 50%; display: inline-block; }
  .dot-fwd { background: #f0883e; box-shadow: 0 0 8px #f0883e; }
  .dot-bwd { background: #58a6ff; box-shadow: 0 0 8px #58a6ff; }
  .svg-wrap { background: #0b0f14; border-radius: 18px; padding: 8px; border: 1px solid #2a313a; }
  svg { display: block; width: 100%; height: auto; }
  .info-panel { display: flex; justify-content: space-between; margin-top: 16px; gap: 20px; flex-wrap: wrap; }
  .loss-box { background: #0d1117; border-radius: 16px; padding: 12px 18px; border: 1px solid #2d333b; flex: 1; min-width: 180px; }
  .loss-label { color: #8b949e; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 1px; }
  .loss-value { color: #f0b429; font-size: 1.8rem; font-weight: 700; line-height: 1.2; }
  .weight-box { background: #0d1117; border-radius: 16px; padding: 12px 18px; border: 1px solid #2d333b; flex: 1; min-width: 200px; }
  .weight-header { color: #8b949e; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 1px; }
  .weight-delta { color: #7ee787; font-size: 1.1rem; font-weight: 600; margin-top: 4px; }
  .weight-old { color: #8b949e; font-size: 0.9rem; }
  .controls { display: flex; gap: 10px; margin-top: 16px; justify-content: flex-end; }
  button { background: #21262d; border: 1px solid #3d444d; color: #e6edf3; border-radius: 40px; padding: 8px 20px; font-weight: 500; cursor: pointer; font-size: 0.85rem; transition: all 0.15s; }
  button:hover { background: #30363d; border-color: #8b949e; }
  button:active { transform: scale(0.96); }
  #resetBtn { background: #2d333b; }
</style>
</head>
<body>
<div class="container">
  <div class="title">
    <span>🧠 训练循环 · 3-4-2</span>
    <div class="stage-indicator">
      <span class="dot-ind dot-fwd"></span><span style="color:#f0883e; font-size:0.8rem;">前向</span>
      <span class="dot-ind dot-bwd" style="margin-left:8px;"></span><span style="color:#58a6ff; font-size:0.8rem;">反向</span>
    </div>
    <span class="phase-badge" id="phaseText">前向传播</span>
  </div>

  <div class="svg-wrap">
    <svg viewBox="0 0 620 340" width="620" height="340" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="lossGrad" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#f0883e" stop-opacity="0.9"/>
          <stop offset="100%" stop-color="#f0b429" stop-opacity="0.9"/>
        </linearGradient>
      </defs>

      <rect width="620" height="340" fill="#0b0f14" rx="12" />

      <g stroke="#3b434d" stroke-width="1.5" opacity="0.6">
        <line x1="60" y1="80" x2="280" y2="50" />
        <line x1="60" y1="80" x2="280" y2="110" />
        <line x1="60" y1="80" x2="280" y2="170" />
        <line x1="60" y1="80" x2="280" y2="230" />
        <line x1="60" y1="140" x2="280" y2="50" />
        <line x1="60" y1="140" x2="280" y2="110" />
        <line x1="60" y1="140" x2="280" y2="170" />
        <line x1="60" y1="140" x2="280" y2="230" />
        <line x1="60" y1="200" x2="280" y2="50" />
        <line x1="60" y1="200" x2="280" y2="110" />
        <line x1="60" y1="200" x2="280" y2="170" />
        <line x1="60" y1="200" x2="280" y2="230" />
        <line x1="280" y1="50" x2="500" y2="100" />
        <line x1="280" y1="50" x2="500" y2="220" />
        <line x1="280" y1="110" x2="500" y2="100" />
        <line x1="280" y1="110" x2="500" y2="220" />
        <line x1="280" y1="170" x2="500" y2="100" />
        <line x1="280" y1="170" x2="500" y2="220" />
        <line x1="280" y1="230" x2="500" y2="100" />
        <line x1="280" y1="230" x2="500" y2="220" />
      </g>

      <g fill="#1f2937" stroke="#4b5563" stroke-width="2">
        <circle cx="60" cy="80" r="12" fill="#3b434d" />
        <circle cx="60" cy="140" r="12" fill="#3b434d" />
        <circle cx="60" cy="200" r="12" fill="#3b434d" />
        <circle cx="280" cy="50" r="12" fill="#2d333b" />
        <circle cx="280" cy="110" r="12" fill="#2d333b" />
        <circle cx="280" cy="170" r="12" fill="#2d333b" />
        <circle cx="280" cy="230" r="12" fill="#2d333b" />
        <circle cx="500" cy="100" r="12" fill="#3b434d" />
        <circle cx="500" cy="220" r="12" fill="#3b434d" />
      </g>

      <text x="30" y="270" fill="#8b949e" font-size="12" font-weight="500">输入层</text>
      <text x="250" y="270" fill="#8b949e" font-size="12" font-weight="500">隐藏层</text>
      <text x="475" y="270" fill="#8b949e" font-size="12" font-weight="500">输出层</text>

      <g id="fwdGroup">
        <circle r="5" fill="#f0883e" opacity="0.95">
          <animateMotion dur="2.4s" repeatCount="indefinite" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
            <mpath href="#fwdPath1"/>
          </animateMotion>
        </circle>
        <circle r="5" fill="#f0883e" opacity="0.95">
          <animateMotion dur="2.4s" repeatCount="indefinite" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
            <mpath href="#fwdPath2"/>
          </animateMotion>
        </circle>
        <circle r="5" fill="#f0883e" opacity="0.95">
          <animateMotion dur="2.4s" repeatCount="indefinite" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
            <mpath href="#fwdPath3"/>
          </animateMotion>
        </circle>
        <animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.48;0.52;1" dur="2.4s" repeatCount="indefinite" />
      </g>
      <path id="fwdPath1" d="M60,80 L280,50 L500,100" fill="none" stroke="none" />
      <path id="fwdPath2" d="M60,140 L280,110 L500,220" fill="none" stroke="none" />
      <path id="fwdPath3" d="M60,200 L280,170 L500,100" fill="none" stroke="none" />

      <g id="bwdGroup">
        <circle r="5" fill="#58a6ff" opacity="0.9">
          <animateMotion dur="2.4s" repeatCount="indefinite" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
            <mpath href="#bwdPath1"/>
          </animateMotion>
        </circle>
        <circle r="5" fill="#58a6ff" opacity="0.9">
          <animateMotion dur="2.4s" repeatCount="indefinite" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
            <mpath href="#bwdPath2"/>
          </animateMotion>
        </circle>
        <animate attributeName="opacity" values="0;0;1;1" keyTimes="0;0.48;0.52;1" dur="2.4s" repeatCount="indefinite" />
      </g>
      <path id="bwdPath1" d="M500,220 L280,170 L60,140" fill="none" stroke="none" />
      <path id="bwdPath2" d="M500,100 L280,50 L60,80" fill="none" stroke="none" />

      <text x="310" y="310" fill="#e6edf3" font-size="15" font-weight="600" text-anchor="middle">
        <animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.48;0.52;1" dur="2.4s" repeatCount="indefinite" />
        <tspan x="310" dy="0">⚡ 前向传播</tspan>
      </text>
      <text x="310" y="310" fill="#e6edf3" font-size="15" font-weight="600" text-anchor="middle">
        <animate attributeName="opacity" values="0;0;1;1" keyTimes="0;0.48;0.52;1" dur="2.4s" repeatCount="indefinite" />
        <tspan x="310" dy="0">🔁 反向传播</tspan>
      </text>

      <polyline id="lossCurve" fill="none" stroke="url(#lossGrad)" stroke-width="2.5" points=""></polyline>
      <text x="540" y="300" fill="#8b949e" font-size="10">loss曲线</text>
    </svg>
  </div>

  <div class="info-panel">
    <div class="loss-box">
      <div class="loss-label">训练损失 (loss)</div>
      <div class="loss-value" id="lossDisplay">0.982</div>
    </div>
    <div class="weight-box">
      <div class="weight-header">权重更新 (w1→w2)</div>
      <div class="weight-delta" id="deltaDisplay">Δw = +0.021</div>
      <div class="weight-old" id="oldWeight">旧值: 0.421 → 新值: 0.442</div>
    </div>
  </div>

  <div class="controls">
    <button id="pauseBtn">⏸️ 暂停</button>
    <button id="resetBtn">↺ 重置</button>
  </div>
</div>

<script>
(function() {
  const TOTAL_FRAMES = 240;
  let frame = 0;
  let paused = false;
  let animationId = null;
  let w1 = 0.421, w2 = 0.318;
  const W1_INIT = 0.421, W2_INIT = 0.318;
  const lossHistory = [];
  const MAX_POINTS = 20;
  const lossDisplay = document.getElementById('lossDisplay');
  const deltaDisplay = document.getElementById('deltaDisplay');
  const oldWeight = document.getElementById('oldWeight');
  const phaseText = document.getElementById('phaseText');
  const lossCurve = document.getElementById('lossCurve');
  let lastWeightUpdateFrame = -1;

  function computeLoss(progress) {
    const base = 0.98 - progress * 0.35;
    return Math.max(0.2, base + (Math.sin(frame * 0.15) * 0.02));
  }

  function updateWeights() {
    const delta1 = 0.021;
    const delta2 = -0.013;
    w1 += delta1;
    w2 += delta2;
    if (w1 > 0.9) w1 = 0.9;
    if (w2 < 0.1) w2 = 0.1;
    return { delta1, delta2 };
  }

  function updateLossCurve() {
    const points = lossHistory.map((val, idx) => {
      const x = 40 + (idx * 24);
      const y = 260 - (val * 200);
      return `${x},${y}`;
    }).join(' ');
    lossCurve.setAttribute('points', points);
  }

  function getPhase(progress) {
    return progress < 0.48 ? 'forward' : 'backward';
  }

  function tick() {
    if (!paused) {
      frame = (frame + 1) % TOTAL_FRAMES;
      const progress = frame / TOTAL_FRAMES;
      const phase = getPhase(progress);

      phaseText.textContent = phase === 'forward' ? '前向传播' : '反向传播';
      phaseText.style.color = phase === 'forward' ? '#f0883e' : '#58a6ff';

      let currentLoss;
      if (phase === 'forward') {
        currentLoss = computeLoss(progress * 2);
      } else {
        const bProgress = (progress - 0.48) / 0.52;
        currentLoss = 0.65 - bProgress * 0.35;
        if (currentLoss < 0.2) currentLoss = 0.2;
      }

      lossDisplay.textContent = currentLoss.toFixed(3);

      if (frame % 2 === 0) {
        lossHistory.push(currentLoss);
        if (lossHistory.length > MAX_POINTS) lossHistory.shift();
        updateLossCurve();
      }

      if (phase === 'backward' && progress > 0.9 && frame !== lastWeightUpdateFrame) {
        const { delta1 } = updateWeights();
        lastWeightUpdateFrame = frame;
        deltaDisplay.textContent = `Δw = ${delta1 >= 0 ? '+' : ''}${delta1.toFixed(3)}`;
        oldWeight.textContent = `旧值: ${(w1 - delta1).toFixed(3)} → 新值: ${w1.toFixed(3)}`;
      }
    }
    animationId = requestAnimationFrame(tick);
  }

  document.getElementById('pauseBtn').addEventListener('click', function() {
    paused = !paused;
    this.textContent = paused ? '▶️ 继续' : '⏸️ 暂停';
  });

  document.getElementById('resetBtn').addEventListener('click', function() {
    frame = 0;
    w1 = W1_INIT;
    w2 = W2_INIT;
    lossHistory.length = 0;
    lastWeightUpdateFrame = -1;
    lossDisplay.textContent = '0.982';
    deltaDisplay.textContent = 'Δw = +0.021';
    oldWeight.textContent = '旧值: 0.421 → 新值: 0.442';
    lossCurve.setAttribute('points', '');
    phaseText.textContent = '前向传播';
    phaseText.style.color = '#f0883e';
  });

  animationId = requestAnimationFrame(tick);
})();
</script>
</body>
</html>