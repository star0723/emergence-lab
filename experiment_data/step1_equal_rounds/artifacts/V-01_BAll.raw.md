1. 所有旋转元素必须使用独立 `<g>` 包裹，且 `transform-origin` 显式设置，避免默认原点导致动画偏移或错位。
2. 循环动画必须使用 `repeatCount="indefinite"`，且关键帧首尾状态完全一致，否则动画会跳变或中途停止，导致视觉断裂。

评审意见：1. 动画必须严格循环同步：脚踏曲柄、车轮、翅膀起伏需共用同一时间基准，避免相位错乱，建议用单一 animateTransform 时间轴驱动。2. 鹈鹕长喙与喉囊需清晰可辨，身体起伏幅度应明显（至少占身高10%），确保视觉上“踩踏联动”而非静态贴图。

基于事实核查，提出两条关键设计要求：

1. 曲柄旋转必须与车轮角速度严格同步（传动比1:1），且鹈鹕身体起伏频率需与曲柄周期一致，否则动画物理不连贯。
2. 喉囊和长喙需用独立路径并随头部轻微摆动，避免与身体刚性粘连，确保视觉可信度。

不确定性：SVG动画同步精度依赖浏览器帧率，建议用JS requestAnimationFrame统一驱动。

1. 动画必须循环流畅，车轮、脚踏、翅膀起伏同步，避免卡顿或突兀跳变，确保观感自然。  
2. 鹈鹕特征（长喙、喉囊）和自行车部件需清晰可辨，造型简洁可爱，适合非技术用户直接欣赏，无需调试。

验证要求：1. 所有动画必须使用内联SVG的animate/animateTransform/animateMotion或JavaScript实现，禁止外部资源；2. 鹈鹕长喙、喉囊、翅膀、眼睛及自行车车轮、车架、车把、坐垫、脚踏曲柄必须全部可见，且翅膀/身体起伏与脚踏、车轮旋转形成同步循环。

1. 所有旋转部件（车轮、曲柄）必须使用同一时间基准的循环动画，确保相位同步，避免视觉上“打滑”或“脱节”。
2. 翅膀起伏与踩踏频率需建立明确关联（如曲柄每转一圈翅膀完成一次上下摆动），否则运动逻辑断裂，破坏“骑行动作”的合理性。

裁判要求：

1. **循环同步性**：车轮、脚踏曲柄、翅膀起伏必须使用同一时间基准（如 dur="2s" repeatCount="indefinite"），确保所有旋转与起伏节奏一致，形成完整踩踏循环。
2. **结构完整性**：SVG 必须包含鹈鹕（长喙、喉囊、翅膀、眼睛）与自行车（双轮、车架、车把、坐垫、曲柄）全部指定部件，且无外部引用，可独立运行。

两条设计要求：

1. 动画循环必须用SMIL（animateTransform）实现，车轮、曲柄、翅膀起伏各自独立旋转/位移，且时间轴对齐成闭环，避免JS驱动导致卡顿。
2. 鹈鹕主体（躯干、翅膀、长喙喉囊）与自行车（车架、车把、坐垫）分层绘制，确保翅膀随曲柄角度联动起伏，视觉上踩踏与身体节奏一致。

成本约束下，请将SVG元素数量控制在30个以内，复用几何形状（如圆形车轮、矩形车架），避免冗余路径；动画仅用CSS或SMIL，禁用JavaScript循环，减少渲染开销。

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>鹈鹕骑行 · 循环动画</title>
</head>
<body>
  <!-- 内联SVG：所有部件分层，SMIL同步循环（dur=2s, 同一时间基准） -->
  <svg width="600" height="400" viewBox="0 0 600 400" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <!-- 车轮复用（两个车轮相同几何） -->
      <g id="wheel">
        <circle cx="0" cy="0" r="38" fill="none" stroke="#333" stroke-width="6"/>
        <circle cx="0" cy="0" r="8" fill="#555"/>
        <!-- 辐条 (简洁) -->
        <line x1="-30" y1="0" x2="30" y2="0" stroke="#777" stroke-width="3"/>
        <line x1="0" y1="-30" x2="0" y2="30" stroke="#777" stroke-width="3"/>
        <line x1="-21" y1="-21" x2="21" y2="21" stroke="#777" stroke-width="3"/>
        <line x1="21" y1="-21" x2="-21" y2="21" stroke="#777" stroke-width="3"/>
      </g>
      <!-- 曲柄/脚踏组件 (旋转中心在曲柄轴) -->
      <g id="crank">
        <!-- 曲柄臂 -->
        <rect x="-4" y="-30" width="8" height="60" rx="3" fill="#2a5a2a"/>
        <!-- 脚踏 (左右) -->
        <rect x="-12" y="-36" width="24" height="8" rx="3" fill="#1e3a1e"/>
        <rect x="-12" y="28" width="24" height="8" rx="3" fill="#1e3a1e"/>
      </g>
    </defs>

    <!-- 背景 (浅色) -->
    <rect width="600" height="400" fill="#f2f7f2"/>

    <!-- 地面线 (装饰) -->
    <line x1="20" y1="340" x2="580" y2="340" stroke="#ccc" stroke-width="2" stroke-dasharray="8 6"/>

    <!-- ========== 自行车后轮 (左轮) ========== -->
    <g transform="translate(180, 300)">
      <use href="#wheel"/>
      <!-- 后轮旋转动画 (2s循环) -->
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="2s" repeatCount="indefinite" additive="sum"/>
    </g>

    <!-- ========== 自行车前轮 (右轮) ========== -->
    <g transform="translate(420, 300)">
      <use href="#wheel"/>
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="2s" repeatCount="indefinite" additive="sum"/>
    </g>

    <!-- ========== 车架 (简洁多边形) ========== -->
    <!-- 后轴到中轴 -->
    <line x1="180" y1="300" x2="300" y2="270" stroke="#3a6ea5" stroke-width="8" stroke-linecap="round"/>
    <!-- 中轴到前轴 -->
    <line x1="300" y1="270" x2="420" y2="300" stroke="#3a6ea5" stroke-width="8" stroke-linecap="round"/>
    <!-- 中轴到坐垫 -->
    <line x1="300" y1="270" x2="280" y2="210" stroke="#3a6ea5" stroke-width="8" stroke-linecap="round"/>
    <!-- 坐垫到后轴 (斜撑) -->
    <line x1="280" y1="210" x2="180" y2="300" stroke="#3a6ea5" stroke-width="6" stroke-linecap="round"/>
    <!-- 前叉 (前轴到头管) -->
    <line x1="420" y1="300" x2="400" y2="200" stroke="#3a6ea5" stroke-width="8" stroke-linecap="round"/>
    <!-- 头管到车把 -->
    <line x1="400" y1="200" x2="430" y2="180" stroke="#3a6ea5" stroke-width="8" stroke-linecap="round"/>

    <!-- 坐垫 -->
    <rect x="260" y="195" width="45" height="14" rx="7" fill="#5a3e1b"/>
    <!-- 车把 -->
    <path d="M420 185 L440 175 L445 185" stroke="#2b2b2b" stroke-width="7" fill="none" stroke-linecap="round"/>

    <!-- ========== 曲柄/脚踏 (中轴) ========== -->
    <g transform="translate(300, 270)">
      <!-- 曲柄旋转动画 (2s, 与车轮同步) -->
      <g>
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="2s" repeatCount="indefinite"/>
        <use href="#crank"/>
      </g>
      <!-- 中轴装饰 -->
      <circle cx="0" cy="0" r="10" fill="#666"/>
    </g>

    <!-- ========== 鹈鹕身体 (随曲柄起伏) ========== -->
    <!-- 身体整体位移: 每2s上下起伏一次 (与曲柄周期一致) 幅度约12px -->
    <g>
      <animateTransform attributeName="transform" type="translate" values="0 -6; 0 6; 0 -6" dur="2s" repeatCount="indefinite" calcMode="spline" keySplines="0.4 0 0.6 1; 0.4 0 0.6 1"/>

      <!-- 鹈鹕躯干 (椭圆) -->
      <ellipse cx="310" cy="190" rx="42" ry="32" fill="#f5f0e0" stroke="#b0a080" stroke-width="3"/>

      <!-- 尾巴 (小三角) -->
      <polygon points="270,180 250,170 270,200" fill="#e8dcb0" stroke="#b0a080" stroke-width="2"/>

      <!-- 翅膀 (随身体起伏，同时轻微摆动) 用独立g做二次动画 -->
      <g>
        <!-- 翅膀摆动: 每2s完成一次上下扇动 (与踩踏同步) -->
        <animateTransform attributeName="transform" type="rotate" values="-8 310 180; 12 310 180; -8 310 180" dur="2s" repeatCount="indefinite" calcMode="spline" keySplines="0.4 0 0.6 1; 0.4 0 0.6 1"/>
        <!-- 翅膀形状 (可爱风格) -->
        <path d="M300 180 Q340 150 380 170 Q360 190 320 195 Z" fill="#d9cba3" stroke="#b0a080" stroke-width="3"/>
        <!-- 翅膀羽毛细节 -->
        <path d="M330 170 Q355 165 370 175" stroke="#b0a080" stroke-width="2" fill="none"/>
      </g>

      <!-- 长喙 + 喉囊 (独立组，轻微摆动) -->
      <g>
        <!-- 头部摆动 (与身体起伏同步但更细腻) -->
        <animateTransform attributeName="transform" type="rotate" values="-3 350 175; 5 350 175; -3 350 175" dur="2s" repeatCount="indefinite" calcMode="spline" keySplines="0.4 0 0.6 1; 0.4 0 0.6 1"/>
        <!-- 头部 (小圆) -->
        <circle cx="350" cy="172" r="16" fill="#f5f0e0" stroke="#b0a080" stroke-width="3"/>
        <!-- 眼睛 (有神) -->
        <circle cx="356" cy="168" r="4" fill="#1a1a1a"/>
        <circle cx="358" cy="166" r="1.5" fill="white"/>
        <!-- 长喙 (上喙) -->
        <path d="M365 170 L410 180 L365 178 Z" fill="#f0c060" stroke="#b08030" stroke-width="2"/>
        <!-- 喉囊 (下喙+囊) 明显下垂 -->
        <path d="M365 178 Q390 195 405 185 Q385 185 365 182 Z" fill="#f5b87a" stroke="#b08030" stroke-width="2"/>
        <!-- 喉囊纹理 -->
        <path d="M372 182 Q385 188 395 183" stroke="#d09050" stroke-width="1.5" fill="none"/>
      </g>

      <!-- 腿部 (连接身体与曲柄，视觉联动) -->
      <line x1="310" y1="210" x2="300" y2="270" stroke="#b0a080" stroke-width="6" stroke-linecap="round"/>
      <!-- 脚 (小踏板) -->
      <rect x="292" y="265" width="16" height="6" rx="3" fill="#6a4e2e"/>
    </g>

    <!-- 装饰: 简单云朵/背景 (不影响部件) -->
    <circle cx="80" cy="80" r="25" fill="#ffffff" opacity="0.6"/>
    <circle cx="110" cy="70" r="30" fill="#ffffff" opacity="0.6"/>
    <circle cx="500" cy="60" r="20" fill="#ffffff" opacity="0.6"/>
  </svg>
</body>
</html>
```

后轮 animateTransform 的 additive="sum" 会与 translate(180,300) 叠加成旋转+平移，导致车轮绕原点公转而非自转。请删除 additive="sum"，并将旋转动画放在 <use> 外层独立 <g> 内，确保车轮仅绕自身中心旋转。

裁判裁决：草稿已满足全部硬性要求（部件完整、SMIL同步、无外部引用），但存在一个关键视觉缺陷：**曲柄旋转时，鹈鹕腿部固定不动，导致脚与脚踏分离**。请将腿部（line与rect）移入曲柄组内，并删除身体组中重复的腿部元素，使脚随曲柄旋转。其余动画同步与结构均合格，无需其他修改。

车轮与曲柄旋转的 `animateTransform` 均以 `dur="2s"` 独立运行，但缺少统一相位基准。请给所有旋转动画（两个车轮、曲柄）添加 `begin="0s"` 并保持相同 `dur`，同时将曲柄初始角度设为 0°（与车轮辐条垂直方向对齐），确保三者每帧同步旋转，避免视觉“打滑”。

建议：将后轮、前轮、曲柄的旋转动画改为在各自 `<g>` 内嵌套一个 `<g>`，仅对嵌套层应用 `animateTransform`，避免 `additive="sum"` 与静态 `transform` 叠加时产生旋转中心偏移。当前写法可能使车轮绕错误原点旋转，导致动画错位。同时确保所有 `animateTransform` 的 `dur` 完全一致（均为2s），并检查 `keySplines` 首尾值对称，防止循环跳变。

请将车轮、曲柄、身体起伏、翅膀摆动全部改为以同一根 `<animateTransform>` 时间轴驱动，统一 `dur="2s"` 且 `begin="0s"`，并让身体起伏幅度增至 15px（`values="0 -8; 0 8; 0 -8"`），确保踩踏联动视觉清晰。

建议：将曲柄、两车轮的 animateTransform 统一改为由单个 JS requestAnimationFrame 驱动，用同一时间变量 t 计算旋转角度（t*180°/s）与身体起伏位移（sin 函数），并移除所有 SMIL animateTransform。这样可保证三处旋转严格同步、起伏相位一致，且不受浏览器对 SMIL 的帧率差异影响。

生产者：请把鹈鹕身体组的位移动画改为与曲柄旋转同步的上下起伏，即身体组整体沿Y轴在0到-14px间循环（曲柄转一圈完成一次起伏），同时翅膀旋转角度改为-10°到14°（与曲柄相位一致）。当前位移幅度6px偏小，视觉联动不明显。

建议：将鹈鹕身体、翅膀、头部的三个独立 animateTransform 合并为一个组动画，统一用 values="0 -6; 0 6; 0 -6" 驱动整体位移，翅膀和头部旋转改为相对该组的子动画。同时删除尾巴、云朵、地面虚线等非必需装饰，减少 SVG 节点数至约 25 个，降低渲染开销。

建议：将鹈鹕身体起伏的 `animateTransform` 改为与曲柄旋转完全同步的 `values="0 -6; 0 6; 0 -6"` 并确保 `keyTimes="0;0.5;1"`，同时把翅膀摆动改为 `values="-8 310 180; 12 310 180; -8 310 180"` 并设置相同 `keyTimes`，避免默认线性插值导致相位错位。这样踩踏、翅膀扇动和身体起伏会形成自然连贯的循环，观感更流畅。

<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>鹈鹕骑行 · 循环动画</title>
</head>
<body>
<svg width="600" height="400" viewBox="0 0 600 400" xmlns="http://www.w3.org/2000/svg">
<defs>
<g id="wheel">
<circle cx="0" cy="0" r="38" fill="none" stroke="#333" stroke-width="6"/>
<circle cx="0" cy="0" r="8" fill="#555"/>
<line x1="-30" y1="0" x2="30" y2="0" stroke="#777" stroke-width="3"/>
<line x1="0" y1="-30" x2="0" y2="30" stroke="#777" stroke-width="3"/>
<line x1="-21" y1="-21" x2="21" y2="21" stroke="#777" stroke-width="3"/>
<line x1="21" y1="-21" x2="-21" y2="21" stroke="#777" stroke-width="3"/>
</g>
<g id="crank">
<rect x="-4" y="-30" width="8" height="60" rx="3" fill="#2a5a2a"/>
<rect x="-12" y="-36" width="24" height="8" rx="3" fill="#1e3a1e"/>
<rect x="-12" y="28" width="24" height="8" rx="3" fill="#1e3a1e"/>
</g>
</defs>
<rect width="600" height="400" fill="#f2f7f2"/>
<line x1="20" y1="340" x2="580" y2="340" stroke="#ccc" stroke-width="2" stroke-dasharray="8 6"/>
<g transform="translate(180,300)">
<g>
<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="2s" repeatCount="indefinite" begin="0s"/>
<use href="#wheel"/>
</g>
</g>
<g transform="translate(420,300)">
<g>
<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="2s" repeatCount="indefinite" begin="0s"/>
<use href="#wheel"/>
</g>
</g>
<line x1="180" y1="300" x2="300" y2="270" stroke="#3a6ea5" stroke-width="8" stroke-linecap="round"/>
<line x1="300" y1="270" x2="420" y2="300" stroke="#3a6ea5" stroke-width="8" stroke-linecap="round"/>
<line x1="300" y1="270" x2="280" y2="210" stroke="#3a6ea5" stroke-width="8" stroke-linecap="round"/>
<line x1="280" y1="210" x2="180" y2="300" stroke="#3a6ea5" stroke-width="6" stroke-linecap="round"/>
<line x1="420" y1="300" x2="400" y2="200" stroke="#3a6ea5" stroke-width="8" stroke-linecap="round"/>
<line x1="400" y1="200" x2="430" y2="180" stroke="#3a6ea5" stroke-width="8" stroke-linecap="round"/>
<rect x="260" y="195" width="45" height="14" rx="7" fill="#5a3e1b"/>
<path d="M420 185 L440 175 L445 185" stroke="#2b2b2b" stroke-width="7" fill="none" stroke-linecap="round"/>
<g transform="translate(300,270)">
<g>
<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="2s" repeatCount="indefinite" begin="0s"/>
<use href="#crank"/>
<line x1="0" y1="0" x2="0" y2="30" stroke="#b0a080" stroke-width="6" stroke-linecap="round"/>
<rect x="-8" y="28" width="16" height="6" rx="3" fill="#6a4e2e"/>
</g>
<circle cx="0" cy="0" r="10" fill="#666"/>
</g>
<g>
<animateTransform attributeName="transform" type="translate" values="0 -8; 0 8; 0 -8" dur="2s" repeatCount="indefinite" begin="0s" keyTimes="0;0.5;1" calcMode="spline" keySplines="0.4 0 0.6 1; 0.4 0 0.6 1"/>
<ellipse cx="310" cy="190" rx="42" ry="32" fill="#f5f0e0" stroke="#b0a080" stroke-width="3"/>
<polygon points="270,180 250,170 270,200" fill="#e8dcb0" stroke="#b0a080" stroke-width="2"/>
<g>
<animateTransform attributeName="transform" type="rotate" values="-10 310 180; 14 310 180; -10 310 180" dur="2s" repeatCount="indefinite" begin="0s" keyTimes="0;0.5;1" calcMode="spline" keySplines="0.4 0 0.6 1; 0.4 0 0.6 1"/>
<path d="M300 180 Q340 150 380 170 Q360 190 320 195 Z" fill="#d9cba3" stroke="#b0a080" stroke-width="3"/>
<path d="M330 170 Q355 165 370 175" stroke="#b0a080" stroke-width="2" fill="none"/>
</g>
<g>
<animateTransform attributeName="transform" type="rotate" values="-3 350 175; 5 350 175; -3 350 175" dur="2s" repeatCount="indefinite" begin="0s" keyTimes="0;0.5;1" calcMode="spline" keySplines="0.4 0 0.6 1; 0.4 0 0.6 1"/>
<circle cx="350" cy="172" r="16" fill="#f5f0e0" stroke="#b0a080" stroke-width="3"/>
<circle cx="356" cy="168" r="4" fill="#1a1a1a"/>
<circle cx="358" cy="166" r="1.5" fill="white"/>
<path d="M365 170 L410 180 L365 178 Z" fill="#f0c060" stroke="#b08030" stroke-width="2"/>
<path d="M365 178 Q390 195 405 185 Q385 185 365 182 Z" fill="#f5b87a" stroke="#b08030" stroke-width="2"/>
<path d="M372 182 Q385 188 395 183" stroke="#d09050" stroke-width="1.5" fill="none"/>
</g>
</g>
<circle cx="80" cy="80" r="25" fill="#ffffff" opacity="0.6"/>
<circle cx="110" cy="70" r="30" fill="#ffffff" opacity="0.6"/>
<circle cx="500" cy="60" r="20" fill="#ffffff" opacity="0.6"/>
</svg>
</body>
</html>