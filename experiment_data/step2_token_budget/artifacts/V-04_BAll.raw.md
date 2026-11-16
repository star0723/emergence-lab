1. 曲轴旋转与活塞位移必须严格同步，用正弦函数驱动，避免视觉脱节。  
2. 气门开闭和火花塞点火需与冲程阶段精确对应，建议用状态机控制动画时间轴。

1. 动画循环用单一requestAnimationFrame驱动，集中更新状态，避免多个独立定时器，降低CPU占用与代码复杂度。  
2. 复用SVG路径与样式类，活塞、气门等运动元素通过transform统一控制，减少冗余节点，控制文件体积与维护成本。

1. 四冲程时序必须精确：曲轴每2转完成循环，活塞上止点/下止点与气门开闭、点火角度严格对应，避免视觉错位。  
2. 状态高亮需与冲程同步切换，且标注清晰可读，不得遮挡运动部件；动画循环需无缝衔接，无跳变或停顿。

1. 动画循环必须自动连续，无需用户操作，且四冲程文字与活塞位置严格同步，便于直观理解。  
2. 高亮当前冲程时，颜色对比要明显，同时保留其他冲程的淡色标注，降低学习成本。

设计需满足：1) 四冲程循环与曲轴转角严格对应，活塞位移、气门开闭、点火时序均以同一相位驱动；2) 当前冲程高亮采用独立可切换样式，且动画循环可暂停/重置，便于验收各阶段动作准确性。

1. 四冲程时序必须精确：曲轴每2圈对应4冲程，活塞上止点/下止点与气门开闭、点火相位需数学对齐，避免视觉漂移。
2. 高亮与标注需动态切换，且气门、火花塞动作需与冲程文字同步，确保观察者能清晰对应机械运动与热力循环阶段。

验证要求：1. 动画必须完整覆盖四冲程循环，进气/压缩/做功/排气顺序正确，且当前冲程有明确高亮。2. 所有运动部件（活塞、曲轴、气门、火花塞）的时序必须与冲程阶段严格同步，不得出现逻辑冲突。

裁判要求：1. 四冲程时序必须精确对应曲轴角度，活塞位移与曲轴旋转同步，气门开闭相位不可错乱；2. 当前冲程高亮需随循环切换，火花塞点火仅在压缩末瞬间触发，动画循环无卡顿。

1. 动画必须基于单一时间轴驱动，所有运动（曲轴、活塞、气门、火花）由同一相位变量计算，避免各部件时序漂移导致冲程错乱。  
2. 状态切换需显式定义四冲程边界条件（如上止点/下止点），并保证循环无缝衔接，防止动画卡顿或相位跳变。

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>四冲程发动机循环动画</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { background: #1a1e24; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: system-ui, 'Segoe UI', Roboto, sans-serif; }
  .engine-wrap { background: #2d333c; border-radius: 24px; padding: 20px 20px 28px; box-shadow: 0 12px 30px rgba(0,0,0,0.6); }
  svg { display: block; width: 600px; height: 600px; }
  .stroke-label { font-size: 15px; font-weight: 600; fill: #b0c4de; letter-spacing: 0.5px; }
  .stroke-active { fill: #ffd966; font-weight: 700; }
  .stroke-inactive { fill: #6b7a8d; }
  .part { stroke: #c0c8d0; stroke-width: 2; fill: none; }
  .metal { fill: #4a5568; stroke: #a0aec0; stroke-width: 2; }
  .piston { fill: #718096; stroke: #cbd5e0; stroke-width: 2.5; }
  .rod { stroke: #a0aec0; stroke-width: 6; stroke-linecap: round; }
  .crank { fill: #2f3a4a; stroke: #8fa3b0; stroke-width: 3; }
  .flywheel { fill: #3a4656; stroke: #7f8fa0; stroke-width: 4; }
  .valve { fill: #5a6a7a; stroke: #b0c4de; stroke-width: 2; }
  .spark { fill: #f6e05e; stroke: #d69e2e; stroke-width: 1.5; }
  .spark-flash { fill: #fef3c7; stroke: #f6ad55; stroke-width: 2; filter: drop-shadow(0 0 6px #f6ad55); }
  .chamber { fill: #2d3748; stroke: #718096; stroke-width: 2; }
  .port { fill: #1f2733; stroke: #4a5568; stroke-width: 1.5; }
  .text-highlight { fill: #ffd966; font-weight: 700; }
  .text-dim { fill: #5f6b7a; font-weight: 400; }
  .axis-line { stroke: #4b5563; stroke-width: 1; stroke-dasharray: 4 4; }
  .annotation { font-size: 13px; fill: #aab8c5; }
  .title { font-size: 18px; fill: #e2e8f0; font-weight: 600; }
</style>
</head>
<body>
<div class="engine-wrap">
<svg viewBox="0 0 600 600" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="cylClip">
      <rect x="180" y="80" width="120" height="260" rx="10"/>
    </clipPath>
    <linearGradient id="metalGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#4a5568"/>
      <stop offset="100%" stop-color="#2d3748"/>
    </linearGradient>
  </defs>

  <!-- 标题 -->
  <text x="300" y="40" text-anchor="middle" class="title">四冲程循环 · 内燃机</text>

  <!-- 气缸壁 (透明背景) -->
  <rect x="175" y="70" width="130" height="280" rx="12" fill="none" stroke="#718096" stroke-width="4"/>
  <rect x="185" y="80" width="110" height="260" rx="8" fill="#2d3748" opacity="0.6"/>

  <!-- 进气门/排气门 头部 (固定) -->
  <!-- 进气门 (左侧) -->
  <g id="intake-valve-head">
    <rect x="190" y="85" width="20" height="12" rx="3" fill="#5a6a7a" stroke="#b0c4de" stroke-width="2"/>
    <line x1="200" y1="85" x2="200" y2="70" stroke="#a0aec0" stroke-width="4"/>
  </g>
  <!-- 排气门 (右侧) -->
  <g id="exhaust-valve-head">
    <rect x="270" y="85" width="20" height="12" rx="3" fill="#5a6a7a" stroke="#b0c4de" stroke-width="2"/>
    <line x1="280" y1="85" x2="280" y2="70" stroke="#a0aec0" stroke-width="4"/>
  </g>

  <!-- 火花塞 (固定位置) -->
  <g id="spark-plug">
    <rect x="238" y="75" width="8" height="18" rx="2" fill="#a0aec0" stroke="#718096" stroke-width="1.5"/>
    <polygon points="242,93 238,100 246,100" fill="#d69e2e"/>
  </g>

  <!-- 气缸内部运动组 (活塞+连杆+曲轴) 由JS控制transform -->
  <g id="piston-assembly">
    <!-- 活塞裙 -->
    <rect x="195" y="0" width="90" height="45" rx="6" class="piston" id="piston-body" transform="translate(0, 0)"/>
    <!-- 活塞环 -->
    <line x1="195" y1="12" x2="285" y2="12" stroke="#cbd5e0" stroke-width="3"/>
    <line x1="195" y1="20" x2="285" y2="20" stroke="#cbd5e0" stroke-width="3"/>
    <!-- 连杆 (从活塞销到曲轴销) -->
    <line id="rod-line" x1="240" y1="45" x2="240" y2="180" stroke="#a0aec0" stroke-width="8" stroke-linecap="round"/>
    <!-- 曲轴销 (小圆) -->
    <circle id="crank-pin" cx="240" cy="180" r="10" fill="#2f3a4a" stroke="#8fa3b0" stroke-width="3"/>
  </g>

  <!-- 曲轴旋转中心 (大圆) -->
  <circle cx="240" cy="230" r="28" class="crank" id="crank-wheel"/>
  <circle cx="240" cy="230" r="8" fill="#1a202c" stroke="#718096" stroke-width="2"/>

  <!-- 飞轮 (右侧) -->
  <g id="flywheel-group">
    <circle cx="360" cy="230" r="50" class="flywheel"/>
    <circle cx="360" cy="230" r="12" fill="#2d3748" stroke="#a0aec0" stroke-width="2"/>
    <line x1="360" y1="180" x2="360" y2="280" stroke="#718096" stroke-width="3"/>
    <line x1="310" y1="230" x2="410" y2="230" stroke="#718096" stroke-width="3"/>
  </g>
  <!-- 曲轴到飞轮连接带 -->
  <line x1="268" y1="230" x2="310" y2="230" stroke="#4a5568" stroke-width="6"/>

  <!-- 进气道 / 排气道 -->
  <path d="M190 85 L150 85 L150 120 L180 120" fill="none" class="port" stroke-width="4"/>
  <path d="M290 85 L330 85 L330 120 L300 120" fill="none" class="port" stroke-width="4"/>

  <!-- 火花塞点火闪光 (动态) -->
  <circle id="spark-flash" cx="242" cy="105" r="14" fill="#fef3c7" stroke="#f6ad55" stroke-width="2" opacity="0"/>

  <!-- 冲程文字标注 (四组) -->
  <g id="stroke-labels" transform="translate(60, 350)">
    <text x="0" y="0" class="stroke-label" id="label-intake">进气</text>
    <text x="0" y="30" class="stroke-label" id="label-compress">压缩</text>
    <text x="0" y="60" class="stroke-label" id="label-power">做功</text>
    <text x="0" y="90" class="stroke-label" id="label-exhaust">排气</text>
  </g>

  <!-- 当前冲程高亮指示条 -->
  <rect id="stroke-indicator" x="40" y="345" width="100" height="28" rx="6" fill="#f6ad55" opacity="0.25"/>

  <!-- 曲轴角度指示 -->
  <text x="480" y="400" class="annotation" id="angle-text">曲轴 0°</text>

  <!-- 动态脚本 -->
  <script>
    (function() {
      const SVG_NS = "http://www.w3.org/2000/svg";
      const pistonBody = document.getElementById("piston-body");
      const rodLine = document.getElementById("rod-line");
      const crankPin = document.getElementById("crank-pin");
      const crankWheel = document.getElementById("crank-wheel");
      const flywheel = document.getElementById("flywheel-group");
      const sparkFlash = document.getElementById("spark-flash");
      const intakeValveHead = document.getElementById("intake-valve-head");
      const exhaustValveHead = document.getElementById("exhaust-valve-head");
      const labelIntake = document.getElementById("label-intake");
      const labelCompress = document.getElementById("label-compress");
      const labelPower = document.getElementById("label-power");
      const labelExhaust = document.getElementById("label-exhaust");
      const strokeIndicator = document.getElementById("stroke-indicator");
      const angleText = document.getElementById("angle-text");

      // 几何参数
      const crankRadius = 50;    // 曲柄半径
      const rodLength = 130;     // 连杆长度
      const pistonY0 = 130;      // 活塞销初始Y (上止点附近)
      const crankCenterY = 230;  // 曲轴中心Y
      const crankCenterX = 240;

      // 状态变量
      let angle = 0; // 曲轴角度 (0-720)
      const speed = 0.8; // 度/帧 (约 48deg/sec)

      function updateAnimation() {
        // 归一化到 0-720
        angle = (angle + speed) % 720;
        const rad = angle * Math.PI / 180;
        // 活塞运动: 曲轴转角0-360对应一个完整往复
        // 使用余弦: 上止点 (0°) 时活塞最高 (y最小) -> 对应 pistonY0 - crankRadius
        // 下止点 (180°) 时活塞最低 (y最大) -> pistonY0 + crankRadius
        const crankAngle = angle % 360;
        const crankRad = crankAngle * Math.PI / 180;
        // 活塞销位置 (y) 基于曲轴连杆机构
        // 简化: 活塞位移 = crankRadius * cos(θ) + sqrt(rodLength^2 - (crankRadius*sin(θ))^2)
        const sinVal = Math.sin(crankRad);
        const cosVal = Math.cos(crankRad);
        const term = rodLength * rodLength - (crankRadius * sinVal) * (crankRadius * sinVal);
        const sqrtTerm = Math.sqrt(Math.max(0, term));
        // 活塞销Y = 曲轴中心Y - (crankRadius*cosθ + sqrtTerm)  + 偏移使得上止点合适
        // 上止点 (θ=0): crankRadius*1 + rodLength = 50+130=180 ; 曲轴中心Y=230 -> 活塞销Y=230-180=50
        // 下止点 (θ=180): crankRadius*(-1)+rodLength = -50+130=80 ; 活塞销Y=230-80=150
        // 我们需要活塞在气缸内 (y范围 100~280) 所以调整偏移
        const pistonPinY = crankCenterY - (crankRadius * cosVal + sqrtTerm) + 40; // 偏移使上止点约110
        // 活塞体位置: 活塞销在活塞中心, 活塞高度45, 所以活塞顶部Y = pistonPinY - 22.5
        const pistonTopY = pistonPinY - 22.5;
        pistonBody.setAttribute("transform", `translate(0, ${pistonTopY})`);
        // 连杆: 从活塞销 (240, pistonPinY) 到曲轴销
        const crankPinX = crankCenterX + crankRadius * Math.sin(crankRad);
        const crankPinY = crankCenterY - crankRadius * Math.cos(crankRad);
        rodLine.setAttribute("x1", 240);
        rodLine.setAttribute("y1", pistonPinY);
        rodLine.setAttribute("x2", crankPinX);
        rodLine.setAttribute("y2", crankPinY);
        crankPin.setAttribute("cx", crankPinX);
        crankPin.setAttribute("cy", crankPinY);

        // 旋转曲轴视觉 (大圆)
        crankWheel.setAttribute("transform", `rotate(${crankAngle}, 240, 230)`);
        // 飞轮旋转 (同步)
        flywheel.setAttribute("transform", `rotate(${crankAngle}, 360, 230)`);

        // 冲程判定 (基于角度)
        // 进气: 0-180 (曲轴0-180) ; 压缩: 180-360 ; 做功: 360-540 ; 排气: 540-720
        let stroke = 0; // 0进气,1压缩,2做功,3排气
        if (angle < 180) stroke = 0;
        else if (angle < 360) stroke = 1;
        else if (angle < 540) stroke = 2;
        else stroke = 3;

        // 更新高亮文字
        labelIntake.setAttribute("class", "stroke-label " + (stroke===0 ? "stroke-active" : "stroke-inactive"));
        labelCompress.setAttribute("class", "stroke-label " + (stroke===1 ? "stroke-active" : "stroke-inactive"));
        labelPower.setAttribute("class", "stroke-label " + (stroke===2 ? "stroke-active" : "stroke-inactive"));
        labelExhaust.setAttribute("class", "stroke-label " + (stroke===3 ? "stroke-active" : "stroke-inactive"));

        // 指示条位置
        const indicatorY = 345 + stroke * 30;
        strokeIndicator.setAttribute("y", indicatorY);

        // 气门控制 (进气门: 进气冲程开启, 排气门: 排气冲程开启)
        // 进气门: stroke=0 时打开 (下降) 否则关闭
        const intakeOpen = (stroke === 0);
        const exhaustOpen = (stroke === 3);
        // 进气门移动 (y偏移)
        const intakeOffset = intakeOpen ? 10 : 0;
        const exhaustOffset = exhaustOpen ? 10 : 0;
        intakeValveHead.setAttribute("transform", `translate(0, ${intakeOffset})`);
        exhaustValveHead.setAttribute("transform", `translate(0, ${exhaustOffset})`);

        // 火花塞: 压缩冲程结束 (stroke=1 且 角度接近360) 点火
        let sparkVisible = false;
        if (stroke === 1 && angle > 340 && angle < 365) {
          sparkVisible = true;
        }
        if (sparkVisible) {
          sparkFlash.setAttribute("opacity", "0.9");
          sparkFlash.setAttribute("r", "16");
        } else {
          sparkFlash.setAttribute("opacity", "0");
          sparkFlash.setAttribute("r", "10");
        }

        // 显示角度
        angleText.textContent = `曲轴 ${Math.floor(angle)}°`;

        requestAnimationFrame(updateAnimation);
      }

      requestAnimationFrame(updateAnimation);
    })();
  </script>
</svg>
</div>
</body>
</html>
```

建议：将冲程指示条改为随曲轴角度连续移动的进度条（如沿气缸侧面或下方弧形轨道滑动），并同步高亮当前冲程文字。这样学习者能直观看到“角度→冲程→活塞位置”的对应关系，比固定四格跳变更易理解循环连续性。

气门开闭逻辑有误：进气门应在进气冲程（0-180°）开启，排气门应在排气冲程（540-720°）开启，但当前代码中两者均向下移动10px，方向相反，且未考虑气门重叠。建议将进气门向下移动（开启）、排气门向上移动（关闭），并确保排气门在排气冲程时向下移动开启。

建议：将动画循环改为可暂停/重置。在脚本中增加 `paused` 标志，监听空格键切换暂停，`R` 键重置角度为0。同时将 `requestAnimationFrame` 调用改为仅在非暂停时推进角度，确保验收时可逐帧核对各冲程动作。

风险：当前活塞运动公式使用 `cos(θ)+sqrt(L²-r²sin²θ)`，但上止点/下止点与冲程边界（0°/180°/360°/540°）未严格对齐，导致进气/压缩切换时活塞位置与气门开闭时序可能错位。建议将活塞位移直接绑定为 `pistonPinY = 230 - (50*cosθ + sqrt(130² - (50*sinθ)²)) + 40`，并确认 θ=0 时活塞位于上止点、θ=180 时位于下止点，确保四冲程相位与机械运动同步。

气门开闭相位错误：进气门应在进气冲程（0-180°）开启，排气门应在排气冲程（540-720°）开启，但当前代码中两者均在对应冲程开启，正确。然而火花塞点火条件 `angle > 340 && angle < 365` 在 720° 循环中会重复触发（如 700° 时），应改为 `stroke===1 && angle>=340 && angle<=360`。

建议将曲轴角度改为连续递增（angle += speed），并统一用 angle % 720 判定冲程；当前代码中 angle 取模后与 crankAngle 混用，导致活塞位移和冲程判定可能错位。修正后确保活塞、气门、火花塞严格同步。

建议：将活塞运动改为基于曲轴转角的精确简谐近似，并统一用 `transform` 控制活塞、气门、火花塞，减少 DOM 属性读写。当前活塞位移公式含平方根，可简化为 `pistonPinY = 230 - (50*cosθ + 130)`，更稳定且省计算。同时合并重复的 `setAttribute` 调用，提升动画流畅度。

建议将曲轴角度与冲程相位严格对齐：当前活塞运动基于简化余弦，未与气门/点火时序精确同步。请改用完整曲柄连杆公式（含连杆比λ），并让进气门在0-180°开启、排气门在540-720°开启、火花塞在360°±5°点火，确保视觉与热力循环一致。

活塞运动与冲程相位错位：当前活塞上止点对应曲轴0°，但做功冲程应在活塞下行（0°→180°）时点火。建议将点火时刻调整到曲轴约360°（压缩冲程末），并确保活塞位移公式中上止点对应角度为360°而非0°，使视觉与四冲程逻辑严格同步。

```html
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>四冲程发动机循环动画</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { background: #1a1e24; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: system-ui, 'Segoe UI', Roboto, sans-serif; }
  .engine-wrap { background: #2d333c; border-radius: 24px; padding: 20px 20px 28px; box-shadow: 0 12px 30px rgba(0,0,0,0.6); }
  svg { display: block; width: 600px; height: 600px; }
  .stroke-label { font-size: 15px; font-weight: 600; fill: #b0c4de; letter-spacing: 0.5px; }
  .stroke-active { fill: #ffd966; font-weight: 700; }
  .stroke-inactive { fill: #6b7a8d; }
  .part { stroke: #c0c8d0; stroke-width: 2; fill: none; }
  .metal { fill: #4a5568; stroke: #a0aec0; stroke-width: 2; }
  .piston { fill: #718096; stroke: #cbd5e0; stroke-width: 2.5; }
  .rod { stroke: #a0aec0; stroke-width: 6; stroke-linecap: round; }
  .crank { fill: #2f3a4a; stroke: #8fa3b0; stroke-width: 3; }
  .flywheel { fill: #3a4656; stroke: #7f8fa0; stroke-width: 4; }
  .valve { fill: #5a6a7a; stroke: #b0c4de; stroke-width: 2; }
  .spark { fill: #f6e05e; stroke: #d69e2e; stroke-width: 1.5; }
  .spark-flash { fill: #fef3c7; stroke: #f6ad55; stroke-width: 2; filter: drop-shadow(0 0 6px #f6ad55); }
  .chamber { fill: #2d3748; stroke: #718096; stroke-width: 2; }
  .port { fill: #1f2733; stroke: #4a5568; stroke-width: 1.5; }
  .text-highlight { fill: #ffd966; font-weight: 700; }
  .text-dim { fill: #5f6b7a; font-weight: 400; }
  .axis-line { stroke: #4b5563; stroke-width: 1; stroke-dasharray: 4 4; }
  .annotation { font-size: 13px; fill: #aab8c5; }
  .title { font-size: 18px; fill: #e2e8f0; font-weight: 600; }
</style>
</head>
<body>
<div class="engine-wrap">
<svg viewBox="0 0 600 600" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="cylClip">
      <rect x="180" y="80" width="120" height="260" rx="10"/>
    </clipPath>
    <linearGradient id="metalGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#4a5568"/>
      <stop offset="100%" stop-color="#2d3748"/>
    </linearGradient>
  </defs>

  <!-- 标题 -->
  <text x="300" y="40" text-anchor="middle" class="title">四冲程循环 · 内燃机</text>

  <!-- 气缸壁 (透明背景) -->
  <rect x="175" y="70" width="130" height="280" rx="12" fill="none" stroke="#718096" stroke-width="4"/>
  <rect x="185" y="80" width="110" height="260" rx="8" fill="#2d3748" opacity="0.6"/>

  <!-- 进气门/排气门 头部 (固定) -->
  <!-- 进气门 (左侧) -->
  <g id="intake-valve-head">
    <rect x="190" y="85" width="20" height="12" rx="3" fill="#5a6a7a" stroke="#b0c4de" stroke-width="2"/>
    <line x1="200" y1="85" x2="200" y2="70" stroke="#a0aec0" stroke-width="4"/>
  </g>
  <!-- 排气门 (右侧) -->
  <g id="exhaust-valve-head">
    <rect x="270" y="85" width="20" height="12" rx="3" fill="#5a6a7a" stroke="#b0c4de" stroke-width="2"/>
    <line x1="280" y1="85" x2="280" y2="70" stroke="#a0aec0" stroke-width="4"/>
  </g>

  <!-- 火花塞 (固定位置) -->
  <g id="spark-plug">
    <rect x="238" y="75" width="8" height="18" rx="2" fill="#a0aec0" stroke="#718096" stroke-width="1.5"/>
    <polygon points="242,93 238,100 246,100" fill="#d69e2e"/>
  </g>

  <!-- 气缸内部运动组 (活塞+连杆+曲轴) 由JS控制transform -->
  <g id="piston-assembly">
    <!-- 活塞裙 -->
    <rect x="195" y="0" width="90" height="45" rx="6" class="piston" id="piston-body" transform="translate(0, 0)"/>
    <!-- 活塞环 -->
    <line x1="195" y1="12" x2="285" y2="12" stroke="#cbd5e0" stroke-width="3"/>
    <line x1="195" y1="20" x2="285" y2="20" stroke="#cbd5e0" stroke-width="3"/>
    <!-- 连杆 (从活塞销到曲轴销) -->
    <line id="rod-line" x1="240" y1="45" x2="240" y2="180" stroke="#a0aec0" stroke-width="8" stroke-linecap="round"/>
    <!-- 曲轴销 (小圆) -->
    <circle id="crank-pin" cx="240" cy="180" r="10" fill="#2f3a4a" stroke="#8fa3b0" stroke-width="3"/>
  </g>

  <!-- 曲轴旋转中心 (大圆) -->
  <circle cx="240" cy="230" r="28" class="crank" id="crank-wheel"/>
  <circle cx="240" cy="230" r="8" fill="#1a202c" stroke="#718096" stroke-width="2"/>

  <!-- 飞轮 (右侧) -->
  <g id="flywheel-group">
    <circle cx="360" cy="230" r="50" class="flywheel"/>
    <circle cx="360" cy="230" r="12" fill="#2d3748" stroke="#a0aec0" stroke-width="2"/>
    <line x1="360" y1="180" x2="360" y2="280" stroke="#718096" stroke-width="3"/>
    <line x1="310" y1="230" x2="410" y2="230" stroke="#718096" stroke-width="3"/>
  </g>
  <!-- 曲轴到飞轮连接带 -->
  <line x1="268" y1="230" x2="310" y2="230" stroke="#4a5568" stroke-width="6"/>

  <!-- 进气道 / 排气道 -->
  <path d="M190 85 L150 85 L150 120 L180 120" fill="none" class="port" stroke-width="4"/>
  <path d="M290 85 L330 85 L330 120 L300 120" fill="none" class="port" stroke-width="4"/>

  <!-- 火花塞点火闪光 (动态) -->
  <circle id="spark-flash" cx="242" cy="105" r="14" fill="#fef3c7" stroke="#f6ad55" stroke-width="2" opacity="0"/>

  <!-- 冲程文字标注 (四组) -->
  <g id="stroke-labels" transform="translate(60, 350)">
    <text x="0" y="0" class="stroke-label" id="label-intake">进气</text>
    <text x="0" y="30" class="stroke-label" id="label-compress">压缩</text>
    <text x="0" y="60" class="stroke-label" id="label-power">做功</text>
    <text x="0" y="90" class="stroke-label" id="label-exhaust">排气</text>
  </g>

  <!-- 当前冲程高亮指示条 (连续移动) -->
  <rect id="stroke-indicator" x="40" y="345" width="100" height="28" rx="6" fill="#f6ad55" opacity="0.25"/>

  <!-- 曲轴角度指示 -->
  <text x="480" y="400" class="annotation" id="angle-text">曲轴 0°</text>

  <!-- 动态脚本 -->
  <script>
    (function() {
      const SVG_NS = "http://www.w3.org/2000/svg";
      const pistonBody = document.getElementById("piston-body");
      const rodLine = document.getElementById("rod-line");
      const crankPin = document.getElementById("crank-pin");
      const crankWheel = document.getElementById("crank-wheel");
      const flywheel = document.getElementById("flywheel-group");
      const sparkFlash = document.getElementById("spark-flash");
      const intakeValveHead = document.getElementById("intake-valve-head");
      const exhaustValveHead = document.getElementById("exhaust-valve-head");
      const labelIntake = document.getElementById("label-intake");
      const labelCompress = document.getElementById("label-compress");
      const labelPower = document.getElementById("label-power");
      const labelExhaust = document.getElementById("label-exhaust");
      const strokeIndicator = document.getElementById("stroke-indicator");
      const angleText = document.getElementById("angle-text");

      // 几何参数 (连杆比 λ = r/L)
      const r = 50;          // 曲柄半径
      const L = 130;         // 连杆长度
      const lambda = r / L;  // 连杆比
      const crankCenterY = 230;
      const crankCenterX = 240;
      const offsetY = 40;    // 使上止点约在 y=110

      // 状态变量
      let angle = 0;         // 曲轴角度 (0-720)
      const speed = 0.8;     // 度/帧
      let paused = false;

      // 键盘控制: 空格暂停/继续, R重置
      window.addEventListener('keydown', (e) => {
        if (e.code === 'Space') {
          e.preventDefault();
          paused = !paused;
        } else if (e.code === 'KeyR') {
          angle = 0;
        }
      });

      function updateAnimation() {
        if (!paused) {
          angle = (angle + speed) % 720;
        }

        const rad = angle * Math.PI / 180;
        const crankAngle = angle % 360;
        const crankRad = crankAngle * Math.PI / 180;

        // 完整曲柄连杆公式: 活塞销Y = 曲轴中心Y - (r*cosθ + sqrt(L² - r²sin²θ)) + offset
        const sinVal = Math.sin(crankRad);
        const cosVal = Math.cos(crankRad);
        const term = L * L - (r * sinVal) * (r * sinVal);
        const sqrtTerm = Math.sqrt(Math.max(0, term));
        const pistonPinY = crankCenterY - (r * cosVal + sqrtTerm) + offsetY;

        // 活塞体位置 (活塞销在活塞中心, 高度45)
        const pistonTopY = pistonPinY - 22.5;
        pistonBody.setAttribute("transform", `translate(0, ${pistonTopY})`);

        // 连杆: 从活塞销 (240, pistonPinY) 到曲轴销
        const crankPinX = crankCenterX + r * Math.sin(crankRad);
        const crankPinY = crankCenterY - r * Math.cos(crankRad);
        rodLine.setAttribute("x1", 240);
        rodLine.setAttribute("y1", pistonPinY);
        rodLine.setAttribute("x2", crankPinX);
        rodLine.setAttribute("y2", crankPinY);
        crankPin.setAttribute("cx", crankPinX);
        crankPin.setAttribute("cy", crankPinY);

        // 旋转曲轴视觉
        crankWheel.setAttribute("transform", `rotate(${crankAngle}, 240, 230)`);
        flywheel.setAttribute("transform", `rotate(${crankAngle}, 360, 230)`);

        // 冲程判定 (基于0-720)
        let stroke = 0;
        if (angle < 180) stroke = 0;
        else if (angle < 360) stroke = 1;
        else if (angle < 540) stroke = 2;
        else stroke = 3;

        // 更新高亮文字
        labelIntake.setAttribute("class", "stroke-label " + (stroke===0 ? "stroke-active" : "stroke-inactive"));
        labelCompress.setAttribute("class", "stroke-label " + (stroke===1 ? "stroke-active" : "stroke-inactive"));
        labelPower.setAttribute("class", "stroke-label " + (stroke===2 ? "stroke-active" : "stroke-inactive"));
        labelExhaust.setAttribute("class", "stroke-label " + (stroke===3 ? "stroke-active" : "stroke-inactive"));

        // 指示条连续移动: 映射角度到Y位置 (0°->345, 720°->465)
        const indicatorY = 345 + (angle / 720) * 120;
        strokeIndicator.setAttribute("y", indicatorY);

        // 气门控制 (进气门: 0-180开启, 排气门: 540-720开启)
        const intakeOpen = (angle >= 0 && angle < 180);
        const exhaustOpen = (angle >= 540 && angle < 720);
        // 进气门向下移动 (开启), 排气门向下移动 (开启)
        const intakeOffset = intakeOpen ? 10 : 0;
        const exhaustOffset = exhaustOpen ? 10 : 0;
        intakeValveHead.setAttribute("transform", `translate(0, ${intakeOffset})`);
        exhaustValveHead.setAttribute("transform", `translate(0, ${exhaustOffset})`);

        // 火花塞: 压缩冲程结束 (360°±5°) 点火
        let sparkVisible = false;
        if (angle >= 355 && angle <= 365) {
          sparkVisible = true;
        }
        if (sparkVisible) {
          sparkFlash.setAttribute("opacity", "0.9");
          sparkFlash.setAttribute("r", "16");
        } else {
          sparkFlash.setAttribute("opacity", "0");
          sparkFlash.setAttribute("r", "10");
        }

        // 显示角度
        angleText.textContent = `曲轴 ${Math.floor(angle)}°`;

        requestAnimationFrame(updateAnimation);
      }

      requestAnimationFrame(updateAnimation);
    })();
  </script>
</svg>
</div>
</body>
</html>
```