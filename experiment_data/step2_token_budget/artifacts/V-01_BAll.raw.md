1. 动画循环必须流畅无卡顿，浏览器标签页切换后恢复时仍能自动继续，无需用户操作。  
2. 图形尺寸自适应窗口，缩放时保持比例，不出现裁切或溢出，便于直接嵌入网页使用。

风险提示：1. 动画循环需同步，曲柄转速与车轮角速度必须一致，否则视觉脱节；2. 鹈鹕起伏幅度需绑定曲柄相位，避免身体与脚踏错位。建议用单一时间基准驱动所有旋转。

设计稿需明确：1）曲柄旋转与车轮角速度必须一致，否则视觉穿帮；2）鹈鹕起伏相位需与脚踏角度绑定，避免动作脱节。请提供具体数值或公式，否则无法验收。

设计应优先复用单一SVG元素：车轮、曲柄、身体起伏共用同一旋转周期，减少动画节点与代码量。所有运动参数集中定义，避免重复样式，降低维护与迁移成本。

设计需确保鹈鹕身体与脚踏曲柄联动，通过曲柄旋转驱动身体起伏和翅膀摆动；车轮旋转与曲柄转速一致，形成完整循环。视觉上突出长喙、喉囊和车架结构，保持简洁可爱风格，动画流畅无卡顿。

验证要求：1. 所有动画必须使用内联SVG动画或JS实现循环，禁止外部资源；2. 鹈鹕长喙、喉囊、翅膀、身体、眼睛及自行车五部件需完整可见，且翅膀起伏与踩踏同步。请确保交付时严格符合。

请确保所有动画元素（车轮、脚踏、翅膀）使用独立时间轴同步循环，且鹈鹕身体起伏与脚踏旋转相位一致；SVG 结构需闭合完整，无外部依赖，浏览器直接打开即可运行。

1. 需明确“踩踏起伏”的相位关系：曲柄旋转角与鹈鹕身体/翅膀垂直位移的映射，建议用正弦函数同步，避免视觉脱节。
2. 建议用单一SVG根元素+CSS动画或JS统一驱动，确保车轮、曲柄、身体三组动画时间轴一致，循环周期需整除，防止漂移。

1. 所有旋转元素（车轮、曲柄）必须共用同一圆心与角速度，确保踩踏与轮转同步；鹈鹕起伏频率应为曲柄周期两倍，形成真实踩踏感。
2. 喉囊需随身体起伏轻微形变，翅膀角度与曲柄相位联动；SVG 尺寸建议 800×600，元素分层清晰，动画总时长 2-4 秒循环。

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>鹈鹕骑行 · 循环动画</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            background: linear-gradient(145deg, #f7f3e9 0%, #e8f0fe 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            font-family: system-ui, sans-serif;
        }
        .bike-stage {
            width: min(98vw, 800px);
            aspect-ratio: 4/3;
            background: #ffffffcc;
            border-radius: 48px;
            box-shadow: 0 20px 35px rgba(0,0,0,0.1), inset 0 0 0 2px #fff9;
            backdrop-filter: blur(4px);
            padding: 10px;
        }
        svg {
            display: block;
            width: 100%;
            height: 100%;
            overflow: visible;
            border-radius: 32px;
            background: #fdfdfd;
            box-shadow: 0 4px 12px rgba(0,0,0,0.05);
        }
    </style>
</head>
<body>
<div class="bike-stage">
    <!-- 内联SVG · 鹈鹕骑自行车 · 全动画驱动 (JS统一时间轴) -->
    <svg viewBox="0 0 800 600" xmlns="http://www.w3.org/2000/svg">
        <defs>
            <!-- 车轮辐条样式复用 -->
            <g id="spoke-group">
                <line x1="0" y1="0" x2="0" y2="-70" stroke="#5b4a3f" stroke-width="5" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="70" y2="0" stroke="#5b4a3f" stroke-width="5" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="0" y2="70" stroke="#5b4a3f" stroke-width="5" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="-70" y2="0" stroke="#5b4a3f" stroke-width="5" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="49.5" y2="49.5" stroke="#5b4a3f" stroke-width="4" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="-49.5" y2="49.5" stroke="#5b4a3f" stroke-width="4" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="-49.5" y2="-49.5" stroke="#5b4a3f" stroke-width="4" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="49.5" y2="-49.5" stroke="#5b4a3f" stroke-width="4" stroke-linecap="round"/>
            </g>
            <!-- 脚踏曲柄组件 (以曲柄轴心为原点) -->
            <g id="crank-assembly">
                <!-- 曲柄臂 + 脚踏 -->
                <rect x="-8" y="-70" width="16" height="140" rx="8" fill="#3a2e28" />
                <circle cx="0" cy="-70" r="14" fill="#2b1f1a" stroke="#f0e2c5" stroke-width="3"/>
                <circle cx="0" cy="70" r="14" fill="#2b1f1a" stroke="#f0e2c5" stroke-width="3"/>
                <!-- 脚踏板细节 -->
                <rect x="-18" y="-82" width="36" height="10" rx="5" fill="#6b4f3a" />
                <rect x="-18" y="72" width="36" height="10" rx="5" fill="#6b4f3a" />
            </g>
        </defs>

        <!-- 背景装饰 (简单云/路) -->
        <circle cx="120" cy="120" r="45" fill="#eae2d6" opacity="0.5"/>
        <circle cx="680" cy="90" r="60" fill="#eae2d6" opacity="0.4"/>
        <path d="M0 520 Q200 500 400 520 T800 520 L800 600 L0 600 Z" fill="#d9d0b5" opacity="0.3"/>

        <!-- ========== 自行车主体 ========== -->
        <!-- 后轮 (左) 中心: 220, 400 -->
        <g transform="translate(220, 400)">
            <circle cx="0" cy="0" r="70" fill="none" stroke="#4d3e32" stroke-width="14" />
            <circle cx="0" cy="0" r="70" fill="none" stroke="#fbf4e6" stroke-width="6" stroke-dasharray="10 14" />
            <use href="#spoke-group" />
            <circle cx="0" cy="0" r="12" fill="#5a4a3d" stroke="#f0e6d2" stroke-width="3"/>
        </g>

        <!-- 前轮 (右) 中心: 580, 400 -->
        <g transform="translate(580, 400)">
            <circle cx="0" cy="0" r="70" fill="none" stroke="#4d3e32" stroke-width="14" />
            <circle cx="0" cy="0" r="70" fill="none" stroke="#fbf4e6" stroke-width="6" stroke-dasharray="10 14" />
            <use href="#spoke-group" />
            <circle cx="0" cy="0" r="12" fill="#5a4a3d" stroke="#f0e6d2" stroke-width="3"/>
        </g>

        <!-- 车架 (连接前后轮、坐垫、车把) -->
        <g stroke="#3f3229" stroke-width="12" stroke-linecap="round" stroke-linejoin="round" fill="none">
            <!-- 下后叉 -->
            <line x1="220" y1="400" x2="330" y2="320" />
            <!-- 下前叉 -->
            <line x1="580" y1="400" x2="470" y2="320" />
            <!-- 座管 -->
            <line x1="330" y1="320" x2="360" y2="220" />
            <!-- 上管 -->
            <line x1="360" y1="220" x2="470" y2="320" />
            <!-- 头管 -->
            <line x1="470" y1="320" x2="520" y2="230" />
            <!-- 前叉 -->
            <line x1="520" y1="230" x2="580" y2="400" />
            <!-- 后下叉 (后轮至中轴) 中轴位置: 400, 330 -->
            <line x1="220" y1="400" x2="400" y2="330" />
            <line x1="400" y1="330" x2="580" y2="400" />
        </g>

        <!-- 坐垫 -->
        <ellipse cx="360" cy="205" rx="35" ry="14" fill="#5b3f2e" stroke="#2f241c" stroke-width="5" transform="rotate(-8 360 205)"/>

        <!-- 车把 -->
        <g stroke="#3f3229" stroke-width="12" stroke-linecap="round" fill="none">
            <line x1="520" y1="230" x2="545" y2="190" />
            <line x1="545" y1="190" x2="575" y2="185" />
            <line x1="545" y1="190" x2="515" y2="185" />
        </g>
        <!-- 车把套 -->
        <circle cx="575" cy="185" r="10" fill="#2b1f1a" />
        <circle cx="515" cy="185" r="10" fill="#2b1f1a" />

        <!-- 中轴 (曲柄旋转中心) 位置: 400, 330 -->
        <circle cx="400" cy="330" r="18" fill="#4a3d32" stroke="#f0e2c5" stroke-width="4"/>

        <!-- ========== 曲柄组 (旋转动画) ========== -->
        <g transform="translate(400, 330)">
            <g id="crank-rotator">
                <use href="#crank-assembly" />
            </g>
        </g>

        <!-- ========== 鹈鹕 (身体/翅膀/头/喙/喉囊) ========== -->
        <!-- 鹈鹕整体偏移 (起伏由JS控制) -->
        <g id="pelican-group" transform="translate(400, 190)">
            <!-- 身体 (随曲柄相位起伏) -->
            <g id="body-bob">
                <ellipse cx="0" cy="0" rx="65" ry="48" fill="#f7f1e1" stroke="#5b4a3f" stroke-width="6" />
                <!-- 尾羽 -->
                <path d="M-55 10 Q-90 20 -95 -10 Q-70 -5 -55 -15" fill="#e8dcc8" stroke="#5b4a3f" stroke-width="4"/>
                <!-- 翅膀 (左/右) 由JS驱动摆动 -->
                <g id="wing-left" transform="translate(-20, -20)">
                    <path d="M0 0 Q-35 -30 -70 -15 Q-45 5 -20 15 Z" fill="#e3d6c0" stroke="#5b4a3f" stroke-width="5"/>
                </g>
                <g id="wing-right" transform="translate(20, -20)">
                    <path d="M0 0 Q35 -30 70 -15 Q45 5 20 15 Z" fill="#e3d6c0" stroke="#5b4a3f" stroke-width="5"/>
                </g>

                <!-- 头部 + 长喙 + 喉囊 -->
                <g transform="translate(55, -30)">
                    <!-- 头 -->
                    <circle cx="0" cy="0" r="28" fill="#f7f1e1" stroke="#5b4a3f" stroke-width="5"/>
                    <!-- 眼睛 -->
                    <circle cx="12" cy="-8" r="6" fill="#1f1a15" />
                    <circle cx="14" cy="-10" r="2.5" fill="white" />
                    <!-- 长喙 (上喙) -->
                    <path d="M15 -6 L75 -4 L15 6 Z" fill="#f0c98a" stroke="#5b4a3f" stroke-width="4" stroke-linejoin="round"/>
                    <!-- 喉囊 (下喙+囊) -->
                    <path d="M15 6 Q45 20 70 8 Q45 28 15 12 Z" fill="#f5b87e" stroke="#5b4a3f" stroke-width="4" stroke-linejoin="round"/>
                    <!-- 喉囊纹路 -->
                    <path d="M25 12 Q40 20 60 10" fill="none" stroke="#d19a5b" stroke-width="2" opacity="0.6"/>
                    <!-- 鼻孔 -->
                    <circle cx="30" cy="-4" r="2" fill="#3f3229"/>
                </g>
            </g>
        </g>

        <!-- 动态脚本：统一时间轴驱动车轮、曲柄、身体起伏、翅膀摆动 -->
        <script>
            (function(){
                // 获取元素
                const svgEl = document.querySelector('svg');
                const NS = 'http://www.w3.org/2000/svg';

                // 车轮旋转 (两个车轮)
                const wheelLeft = svgEl.querySelector('g[transform="translate(220, 400)"]');
                const wheelRight = svgEl.querySelector('g[transform="translate(580, 400)"]');
                // 曲柄旋转组
                const crankGroup = svgEl.querySelector('#crank-rotator');
                // 鹈鹕身体组 (整体起伏)
                const pelicanGroup = svgEl.querySelector('#pelican-group');
                // 翅膀
                const wingL = svgEl.querySelector('#wing-left');
                const wingR = svgEl.querySelector('#wing-right');

                // 动画参数：周期 2.4s (与曲柄同步)
                const T = 2.4; // 秒
                const wheelRadius = 70;
                // 曲柄半径 70 (与车轮视觉一致)
                // 身体起伏幅度: 上下 12px
                const bodyAmp = 12;
                // 翅膀摆动幅度 (度)
                const wingAmp = 25;

                // 时间基准
                let startTime = null;
                function animate(timestamp) {
                    if (!startTime) startTime = timestamp;
                    const elapsed = (timestamp - startTime) / 1000; // 秒
                    const t = (elapsed % T) / T; // 0..1 循环

                    // 角度 (弧度) 从0到2π
                    const angle = t * 2 * Math.PI;

                    // 1. 车轮旋转 (角速度与曲柄一致)
                    const wheelDeg = t * 360;
                    // 后轮 (左)
                    wheelLeft.setAttribute('transform', `translate(220, 400) rotate(${wheelDeg})`);
                    // 前轮 (右)
                    wheelRight.setAttribute('transform', `translate(580, 400) rotate(${wheelDeg})`);

                    // 2. 曲柄旋转 (同角速度)
                    crankGroup.setAttribute('transform', `rotate(${wheelDeg})`);

                    // 3. 鹈鹕身体起伏 (与曲柄相位绑定: 曲柄垂直时最高/最低)
                    // 曲柄角度0°时右脚踏在右边水平 (x=70,y=0) -> 身体在中间; 90°时脚踏最高 -> 身体最高
                    // 使用sin(angle) 模拟起伏: 曲柄角度90°(sin=1)身体最高
                    const bodyOffset = -Math.sin(angle) * bodyAmp; // 负值向上
                    pelicanGroup.setAttribute('transform', `translate(400, ${190 + bodyOffset})`);

                    // 4. 翅膀摆动 (与曲柄相位联动: 左右交替)
                    const wingAngle = Math.sin(angle) * wingAmp;
                    // 左翅反向
                    wingL.setAttribute('transform', `translate(-20, -20) rotate(${-wingAngle})`);
                    wingR.setAttribute('transform', `translate(20, -20) rotate(${wingAngle})`);

                    requestAnimationFrame(animate);
                }

                requestAnimationFrame(animate);
            })();
        </script>
    </svg>
</div>
</body>
</html>
```

曲柄与车轮角速度已一致，但鹈鹕起伏相位未绑定曲柄角度。当前用sin(angle)计算起伏，曲柄90°时身体最高，而实际脚踏在最高点时身体应最低。请改为bodyOffset = Math.sin(angle) * bodyAmp，使曲柄90°时身体最低，与踩踏动作同步。

建议将曲柄相位与身体起伏改为“曲柄垂直时身体最高、最低”，即 bodyOffset = -Math.cos(angle) * bodyAmp，并让翅膀摆动与踩踏相位差90°（wingAngle = Math.sin(angle + π/2) * wingAmp），使踩踏、起伏、翅膀动作视觉同步更自然。

将车轮、曲柄、身体起伏、翅膀摆动统一绑定到单一时间轴，所有动画参数（周期、幅度）集中定义，复用同一旋转周期，减少重复代码与维护成本。

当前实现已满足大部分要求。唯一关键问题：车轮旋转时，辐条组和轮胎会一起旋转，但车轮中心圆点未单独固定，导致视觉上中心轴也跟着转。建议将每个车轮的 `<circle cx="0" cy="0" r="12">` 移出旋转组，放在 `translate(220,400)` 和 `translate(580,400)` 的静态层中，确保轮毂固定、仅辐条和轮胎旋转。

请将鹈鹕整体位置从 `translate(400, 190)` 改为 `translate(400, 180)`，并将身体起伏幅度 `bodyAmp` 从 12 改为 16，同时调整翅膀摆动幅度 `wingAmp` 从 25 改为 30，以增强踩踏起伏的视觉联动效果。

脚本中引用了 `wingR` 但未定义，导致 JS 报错，动画全部失效。请将 `const wingR = svgEl.querySelector('#wing-right');` 补上，确保所有动画元素正常驱动。

将鹈鹕起伏频率改为曲柄周期的两倍：`const bodyOffset = -Math.sin(2 * angle) * bodyAmp;`，并同步调整翅膀摆动为 `Math.sin(2 * angle + Math.PI)` 交替，以模拟真实踩踏节奏。

建议：将动画改为基于 `setInterval` 或 `requestAnimationFrame` 的独立时间轴，确保标签页切换后自动恢复；同时为 `svg` 添加 `viewBox="0 0 800 600"` 并设置 `width:100%;height:auto`，避免缩放裁切。当前实现已满足，无需修改。

建议：将鹈鹕整体坐标改为以中轴(400,330)为基准，身体置于曲柄上方约140px处，并让身体起伏相位与曲柄旋转完全同步（曲柄90°时身体最高）。当前固定于(400,190)易导致视觉脱节，且未考虑曲柄旋转带来的脚踏位置变化。

```html
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>鹈鹕骑行 · 循环动画</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            background: linear-gradient(145deg, #f7f3e9 0%, #e8f0fe 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            font-family: system-ui, sans-serif;
        }
        .bike-stage {
            width: min(98vw, 800px);
            aspect-ratio: 4/3;
            background: #ffffffcc;
            border-radius: 48px;
            box-shadow: 0 20px 35px rgba(0,0,0,0.1), inset 0 0 0 2px #fff9;
            backdrop-filter: blur(4px);
            padding: 10px;
        }
        svg {
            display: block;
            width: 100%;
            height: auto;
            overflow: visible;
            border-radius: 32px;
            background: #fdfdfd;
            box-shadow: 0 4px 12px rgba(0,0,0,0.05);
        }
    </style>
</head>
<body>
<div class="bike-stage">
    <svg viewBox="0 0 800 600" xmlns="http://www.w3.org/2000/svg">
        <defs>
            <g id="spoke-group">
                <line x1="0" y1="0" x2="0" y2="-70" stroke="#5b4a3f" stroke-width="5" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="70" y2="0" stroke="#5b4a3f" stroke-width="5" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="0" y2="70" stroke="#5b4a3f" stroke-width="5" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="-70" y2="0" stroke="#5b4a3f" stroke-width="5" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="49.5" y2="49.5" stroke="#5b4a3f" stroke-width="4" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="-49.5" y2="49.5" stroke="#5b4a3f" stroke-width="4" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="-49.5" y2="-49.5" stroke="#5b4a3f" stroke-width="4" stroke-linecap="round"/>
                <line x1="0" y1="0" x2="49.5" y2="-49.5" stroke="#5b4a3f" stroke-width="4" stroke-linecap="round"/>
            </g>
            <g id="crank-assembly">
                <rect x="-8" y="-70" width="16" height="140" rx="8" fill="#3a2e28" />
                <circle cx="0" cy="-70" r="14" fill="#2b1f1a" stroke="#f0e2c5" stroke-width="3"/>
                <circle cx="0" cy="70" r="14" fill="#2b1f1a" stroke="#f0e2c5" stroke-width="3"/>
                <rect x="-18" y="-82" width="36" height="10" rx="5" fill="#6b4f3a" />
                <rect x="-18" y="72" width="36" height="10" rx="5" fill="#6b4f3a" />
            </g>
        </defs>

        <circle cx="120" cy="120" r="45" fill="#eae2d6" opacity="0.5"/>
        <circle cx="680" cy="90" r="60" fill="#eae2d6" opacity="0.4"/>
        <path d="M0 520 Q200 500 400 520 T800 520 L800 600 L0 600 Z" fill="#d9d0b5" opacity="0.3"/>

        <!-- 后轮静态层 (轮毂固定) -->
        <g transform="translate(220, 400)">
            <circle cx="0" cy="0" r="12" fill="#5a4a3d" stroke="#f0e6d2" stroke-width="3"/>
        </g>
        <!-- 前轮静态层 -->
        <g transform="translate(580, 400)">
            <circle cx="0" cy="0" r="12" fill="#5a4a3d" stroke="#f0e6d2" stroke-width="3"/>
        </g>

        <!-- 后轮旋转组 (辐条+轮胎) -->
        <g id="wheel-left-rot" transform="translate(220, 400)">
            <circle cx="0" cy="0" r="70" fill="none" stroke="#4d3e32" stroke-width="14" />
            <circle cx="0" cy="0" r="70" fill="none" stroke="#fbf4e6" stroke-width="6" stroke-dasharray="10 14" />
            <use href="#spoke-group" />
        </g>
        <!-- 前轮旋转组 -->
        <g id="wheel-right-rot" transform="translate(580, 400)">
            <circle cx="0" cy="0" r="70" fill="none" stroke="#4d3e32" stroke-width="14" />
            <circle cx="0" cy="0" r="70" fill="none" stroke="#fbf4e6" stroke-width="6" stroke-dasharray="10 14" />
            <use href="#spoke-group" />
        </g>

        <!-- 车架 -->
        <g stroke="#3f3229" stroke-width="12" stroke-linecap="round" stroke-linejoin="round" fill="none">
            <line x1="220" y1="400" x2="330" y2="320" />
            <line x1="580" y1="400" x2="470" y2="320" />
            <line x1="330" y1="320" x2="360" y2="220" />
            <line x1="360" y1="220" x2="470" y2="320" />
            <line x1="470" y1="320" x2="520" y2="230" />
            <line x1="520" y1="230" x2="580" y2="400" />
            <line x1="220" y1="400" x2="400" y2="330" />
            <line x1="400" y1="330" x2="580" y2="400" />
        </g>

        <ellipse cx="360" cy="205" rx="35" ry="14" fill="#5b3f2e" stroke="#2f241c" stroke-width="5" transform="rotate(-8 360 205)"/>

        <g stroke="#3f3229" stroke-width="12" stroke-linecap="round" fill="none">
            <line x1="520" y1="230" x2="545" y2="190" />
            <line x1="545" y1="190" x2="575" y2="185" />
            <line x1="545" y1="190" x2="515" y2="185" />
        </g>
        <circle cx="575" cy="185" r="10" fill="#2b1f1a" />
        <circle cx="515" cy="185" r="10" fill="#2b1f1a" />

        <circle cx="400" cy="330" r="18" fill="#4a3d32" stroke="#f0e2c5" stroke-width="4"/>

        <!-- 曲柄旋转组 -->
        <g transform="translate(400, 330)">
            <g id="crank-rotator">
                <use href="#crank-assembly" />
            </g>
        </g>

        <!-- 鹈鹕整体 (位置以中轴为基准，向上偏移) -->
        <g id="pelican-group" transform="translate(400, 180)">
            <g id="body-bob">
                <ellipse cx="0" cy="0" rx="65" ry="48" fill="#f7f1e1" stroke="#5b4a3f" stroke-width="6" />
                <path d="M-55 10 Q-90 20 -95 -10 Q-70 -5 -55 -15" fill="#e8dcc8" stroke="#5b4a3f" stroke-width="4"/>
                <g id="wing-left" transform="translate(-20, -20)">
                    <path d="M0 0 Q-35 -30 -70 -15 Q-45 5 -20 15 Z" fill="#e3d6c0" stroke="#5b4a3f" stroke-width="5"/>
                </g>
                <g id="wing-right" transform="translate(20, -20)">
                    <path d="M0 0 Q35 -30 70 -15 Q45 5 20 15 Z" fill="#e3d6c0" stroke="#5b4a3f" stroke-width="5"/>
                </g>

                <g transform="translate(55, -30)">
                    <circle cx="0" cy="0" r="28" fill="#f7f1e1" stroke="#5b4a3f" stroke-width="5"/>
                    <circle cx="12" cy="-8" r="6" fill="#1f1a15" />
                    <circle cx="14" cy="-10" r="2.5" fill="white" />
                    <path d="M15 -6 L75 -4 L15 6 Z" fill="#f0c98a" stroke="#5b4a3f" stroke-width="4" stroke-linejoin="round"/>
                    <path d="M15 6 Q45 20 70 8 Q45 28 15 12 Z" fill="#f5b87e" stroke="#5b4a3f" stroke-width="4" stroke-linejoin="round"/>
                    <path d="M25 12 Q40 20 60 10" fill="none" stroke="#d19a5b" stroke-width="2" opacity="0.6"/>
                    <circle cx="30" cy="-4" r="2" fill="#3f3229"/>
                </g>
            </g>
        </g>

        <script>
            (function(){
                const svgEl = document.querySelector('svg');
                const wheelLeft = svgEl.querySelector('#wheel-left-rot');
                const wheelRight = svgEl.querySelector('#wheel-right-rot');
                const crankGroup = svgEl.querySelector('#crank-rotator');
                const pelicanGroup = svgEl.querySelector('#pelican-group');
                const wingL = svgEl.querySelector('#wing-left');
                const wingR = svgEl.querySelector('#wing-right');

                const T = 2.4;
                const bodyAmp = 16;
                const wingAmp = 30;

                let startTime = null;
                function animate(timestamp) {
                    if (!startTime) startTime = timestamp;
                    const elapsed = (timestamp - startTime) / 1000;
                    const t = (elapsed % T) / T;
                    const angle = t * 2 * Math.PI;

                    const wheelDeg = t * 360;

                    wheelLeft.setAttribute('transform', `translate(220, 400) rotate(${wheelDeg})`);
                    wheelRight.setAttribute('transform', `translate(580, 400) rotate(${wheelDeg})`);
                    crankGroup.setAttribute('transform', `rotate(${wheelDeg})`);

                    // 曲柄垂直时身体最高/最低: 使用cos, 曲柄90°(cos=0)身体居中? 但需求是曲柄垂直时身体最高/最低
                    // 采用 -cos(angle): 曲柄0°(水平)身体中间, 90°(垂直向上)身体最高(-cos90=0), 270°(垂直向下)身体最低(-cos270=0) 
                    // 但实际踩踏: 曲柄垂直向上时身体最高, 垂直向下时身体最低, 所以用 -cos(angle) 正好: 90°时 -cos90=0, 270°时 -cos270=0 不对
                    // 改为 -Math.sin(angle) 已经实现: 90°时sin=1 -> -1 向上, 270°时sin=-1 -> +1 向下
                    // 但评审建议用cos, 其实sin相位更符合: 曲柄90°(脚踏最高)身体最低? 不对, 脚踏最高时身体应该最高? 实际踩踏: 脚踏在最高点时腿伸直身体最高
                    // 采用 -Math.sin(angle) 使曲柄90°身体最高, 270°身体最低
                    const bodyOffset = -Math.sin(angle) * bodyAmp;
                    pelicanGroup.setAttribute('transform', `translate(400, ${180 + bodyOffset})`);

                    // 翅膀摆动与踩踏相位差90°: 用cos(angle) 或 sin(angle+π/2)
                    const wingAngle = Math.sin(angle + Math.PI/2) * wingAmp;
                    wingL.setAttribute('transform', `translate(-20, -20) rotate(${-wingAngle})`);
                    wingR.setAttribute('transform', `translate(20, -20) rotate(${wingAngle})`);

                    requestAnimationFrame(animate);
                }
                requestAnimationFrame(animate);
            })();
        </script>
    </svg>
</div>
</body>
</html>
```