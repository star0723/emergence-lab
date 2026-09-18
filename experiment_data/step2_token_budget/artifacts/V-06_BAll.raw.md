1. 动画循环周期设为8秒，丢包重传仅占2秒，避免长时间等待，降低演示时间成本。  
2. 复用同一SVG路径与样式，仅切换文字和颜色，减少代码量，控制维护成本。

1. 动画循环需包含“丢包-超时-重传”完整时序，且重传包必须带相同序列号，避免歧义。  
2. 状态文字（SYN/SYN-ACK/ACK/ESTABLISHED）需随包移动同步更新，确保视觉与逻辑一致。

1. 动画需用SVG路径+animateMotion实现，确保包沿链路往返，丢包点需在路径中途，重传路径需独立标注。  
2. 状态文字需随包移动，ESTABLISHED需在重传完成后延迟显示，且需有超时计时器可视化（如闪烁圆点）。

验证要求：1. 动画必须循环且丢包重传与ESTABLISHED状态按时间轴有序衔接；2. 所有SVG标签闭合，无外部引用，脚本内不出现未定义变量。

1. 丢包重传必须与三次握手时序分离：先完成握手，再在后续数据阶段丢包，避免状态机混乱。  
2. 超时重传需明确标注“RTO超时”，且重传包与原始包用不同颜色/虚线区分，防止视觉歧义。

风险1：若用JS驱动动画，需确保定时器与SVG元素生命周期一致，避免页面加载未完成时脚本报错导致动画中断。风险2：丢包重传逻辑必须显式标记超时状态，否则用户无法区分正常ACK与重传包，造成理解歧义。

裁判要求：1. 动画循环必须清晰展示丢包与重传时序，且重传后连接状态明确变为ESTABLISHED；2. 所有SVG元素与脚本必须内联，无外部依赖，且动画可独立循环运行。

1. 动画循环需自动重播，但每次重播前应显示“重传演示”倒计时，避免用户误以为卡顿。  
2. 丢包瞬间需高亮警示并暂停0.8秒，同时用文字标注“超时重传”，降低理解门槛。

设计要求：1. 阶段划分：客户端发起、服务端响应、确认建立三阶段，每阶段用独立动画段落并标注负责人（客户端/服务端/网络）。2. 验收条件：动画循环中必须出现一次丢包重传，最终状态显示ESTABLISHED，所有标签清晰可读。

```html
<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TCP握手与丢包重传</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { background: #f4f7fb; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: system-ui, 'Segoe UI', Roboto, sans-serif; }
        .card { background: white; border-radius: 28px; box-shadow: 0 12px 30px rgba(0,0,0,0.12); padding: 20px 24px 28px; max-width: 900px; width: 100%; }
        h2 { font-weight: 500; font-size: 1.3rem; color: #1e2b3c; margin-bottom: 12px; display: flex; align-items: center; gap: 8px; }
        h2 span { background: #eef2f6; padding: 4px 12px; border-radius: 30px; font-size: 0.8rem; color: #2c3e50; }
        .svg-wrap { border: 1px solid #dde5ed; border-radius: 20px; background: #fafcff; overflow: hidden; }
        svg { display: block; width: 100%; height: auto; }
        .legend { display: flex; flex-wrap: wrap; gap: 16px 24px; margin-top: 16px; font-size: 0.8rem; color: #2c3e50; }
        .legend-item { display: flex; align-items: center; gap: 6px; }
        .legend-color { width: 20px; height: 4px; border-radius: 4px; }
        .legend-dash { width: 20px; height: 0; border-top: 3px dashed #e67e22; }
        .footnote { margin-top: 12px; font-size: 0.75rem; color: #5b6f82; text-align: center; border-top: 1px dashed #d0d9e3; padding-top: 12px; }
    </style>
</head>
<body>
<div class="card">
    <h2>🔁 TCP 三次握手 · 丢包重传 <span>RTO 演示</span></h2>
    <div class="svg-wrap">
        <!-- 内联SVG 尺寸 800x400 -->
        <svg viewBox="0 0 800 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="TCP握手与重传动画">
            <defs>
                <!-- 箭头标记 -->
                <marker id="arrowBlue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                    <path d="M 0 1 L 8 5 L 0 9 z" fill="#2d6cdf" />
                </marker>
                <marker id="arrowOrange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                    <path d="M 0 1 L 8 5 L 0 9 z" fill="#e67e22" />
                </marker>
                <marker id="arrowGreen" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                    <path d="M 0 1 L 8 5 L 0 9 z" fill="#27ae60" />
                </marker>
                <!-- 路径：客户端到服务端（正向） -->
                <path id="pathC2S" d="M 120 220 L 680 220" fill="none" stroke="none" />
                <!-- 路径：服务端到客户端（反向） -->
                <path id="pathS2C" d="M 680 220 L 120 220" fill="none" stroke="none" />
                <!-- 丢包点路径：客户端到服务端，但只到中间点 (400,220) -->
                <path id="pathC2S_lost" d="M 120 220 L 400 220" fill="none" stroke="none" />
                <!-- 重传路径：客户端到服务端（完整） -->
                <path id="pathRetrans" d="M 120 220 L 680 220" fill="none" stroke="none" />
            </defs>

            <!-- 背景区域划分 -->
            <!-- 客户端区域 -->
            <rect x="20" y="140" width="160" height="160" rx="18" fill="#eef3fa" stroke="#b8c9de" stroke-width="1.5" />
            <text x="100" y="170" text-anchor="middle" font-size="15" font-weight="bold" fill="#1e3a5f">客户端</text>
            <text x="100" y="190" text-anchor="middle" font-size="11" fill="#3a5a7a">(发送方)</text>
            <!-- 服务端区域 -->
            <rect x="620" y="140" width="160" height="160" rx="18" fill="#eef3fa" stroke="#b8c9de" stroke-width="1.5" />
            <text x="700" y="170" text-anchor="middle" font-size="15" font-weight="bold" fill="#1e3a5f">服务端</text>
            <text x="700" y="190" text-anchor="middle" font-size="11" fill="#3a5a7a">(接收方)</text>
            <!-- 网络链路区域 (中间) -->
            <rect x="200" y="140" width="400" height="160" rx="18" fill="#f9fcfd" stroke="#cbd8e8" stroke-width="1.5" stroke-dasharray="6 4" />
            <text x="400" y="170" text-anchor="middle" font-size="13" fill="#4a6a8a">🌐 网络链路</text>
            <text x="400" y="190" text-anchor="middle" font-size="10" fill="#6b8aa8">(可能丢包)</text>

            <!-- 基础连线 (静态) -->
            <line x1="120" y1="220" x2="680" y2="220" stroke="#b0c6dd" stroke-width="2" stroke-dasharray="5 5" opacity="0.5" />

            <!-- 超时计时器可视化 (闪烁圆点) 位于链路中间 -->
            <circle cx="400" cy="270" r="10" fill="#e67e22" opacity="0.9">
                <animate attributeName="opacity" values="1;0.2;1" dur="0.8s" repeatCount="indefinite" begin="2.8s" />
            </circle>
            <text x="400" y="295" text-anchor="middle" font-size="10" fill="#c05f1a" font-weight="bold">RTO超时</text>

            <!-- ========== 动画包 ========== -->
            <!-- 1. SYN 包 (客户端→服务端) 蓝色 -->
            <g>
                <circle r="14" fill="#2d6cdf" stroke="#fff" stroke-width="2">
                    <animateMotion dur="1.2s" begin="0.2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathC2S" />
                    </animateMotion>
                </circle>
                <text fill="white" font-size="9" font-weight="bold" text-anchor="middle" dy="4">
                    SYN
                    <animateMotion dur="1.2s" begin="0.2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathC2S" />
                    </animateMotion>
                </text>
                <!-- 序列号标签 -->
                <text fill="#1e3a5f" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">
                    seq=0
                    <animateMotion dur="1.2s" begin="0.2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathC2S" />
                    </animateMotion>
                </text>
            </g>

            <!-- 2. SYN-ACK 包 (服务端→客户端) 绿色 -->
            <g>
                <circle r="14" fill="#27ae60" stroke="#fff" stroke-width="2">
                    <animateMotion dur="1.2s" begin="1.6s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathS2C" />
                    </animateMotion>
                </circle>
                <text fill="white" font-size="8" font-weight="bold" text-anchor="middle" dy="4">
                    SYN-ACK
                    <animateMotion dur="1.2s" begin="1.6s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathS2C" />
                    </animateMotion>
                </text>
                <text fill="#1e3a5f" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">
                    seq=0 ack=1
                    <animateMotion dur="1.2s" begin="1.6s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathS2C" />
                    </animateMotion>
                </text>
            </g>

            <!-- 3. ACK 包 (客户端→服务端) 蓝色虚线 正常确认 -->
            <g>
                <circle r="12" fill="#2d6cdf" stroke="#fff" stroke-width="2" stroke-dasharray="3 2">
                    <animateMotion dur="1.0s" begin="3.0s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathC2S" />
                    </animateMotion>
                </circle>
                <text fill="white" font-size="8" font-weight="bold" text-anchor="middle" dy="4">
                    ACK
                    <animateMotion dur="1.0s" begin="3.0s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathC2S" />
                    </animateMotion>
                </text>
                <text fill="#1e3a5f" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">
                    ack=1
                    <animateMotion dur="1.0s" begin="3.0s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathC2S" />
                    </animateMotion>
                </text>
            </g>

            <!-- 4. 数据包 (seq=1) 第一次发送 → 中途丢失 (橙色) -->
            <g>
                <circle r="13" fill="#e67e22" stroke="#fff" stroke-width="2">
                    <animateMotion dur="1.2s" begin="4.2s" repeatCount="1" keyPoints="0;0.5" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathC2S_lost" />
                    </animateMotion>
                </circle>
                <text fill="white" font-size="9" font-weight="bold" text-anchor="middle" dy="4">
                    DATA
                    <animateMotion dur="1.2s" begin="4.2s" repeatCount="1" keyPoints="0;0.5" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathC2S_lost" />
                    </animateMotion>
                </text>
                <text fill="#c05f1a" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">
                    seq=1
                    <animateMotion dur="1.2s" begin="4.2s" repeatCount="1" keyPoints="0;0.5" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathC2S_lost" />
                    </animateMotion>
                </text>
            </g>

            <!-- 丢包警示 ✦ 在中间点闪烁 -->
            <g transform="translate(400, 220)">
                <text font-size="22" fill="#e74c3c" font-weight="bold" text-anchor="middle" dy="-20">
                    ✦
                    <animate attributeName="opacity" values="0;1;1;0" dur="1.6s" begin="4.8s" repeatCount="1" />
                </text>
                <text font-size="10" fill="#e74c3c" text-anchor="middle" dy="-5" font-weight="bold">
                    丢包!
                    <animate attributeName="opacity" values="0;1;1;0" dur="1.6s" begin="4.8s" repeatCount="1" />
                </text>
            </g>

            <!-- 5. 超时重传包 (seq=1) 橙色虚线 客户端→服务端 -->
            <g>
                <circle r="13" fill="#e67e22" stroke="#fff" stroke-width="2" stroke-dasharray="4 2">
                    <animateMotion dur="1.2s" begin="6.0s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathRetrans" />
                    </animateMotion>
                </circle>
                <text fill="white" font-size="9" font-weight="bold" text-anchor="middle" dy="4">
                    RETX
                    <animateMotion dur="1.2s" begin="6.0s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathRetrans" />
                    </animateMotion>
                </text>
                <text fill="#c05f1a" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">
                    seq=1 (重传)
                    <animateMotion dur="1.2s" begin="6.0s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathRetrans" />
                    </animateMotion>
                </text>
            </g>

            <!-- 6. 服务端确认 ACK (seq=1, ack=2) 绿色 服务端→客户端 -->
            <g>
                <circle r="12" fill="#27ae60" stroke="#fff" stroke-width="2">
                    <animateMotion dur="1.0s" begin="7.2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathS2C" />
                    </animateMotion>
                </circle>
                <text fill="white" font-size="8" font-weight="bold" text-anchor="middle" dy="4">
                    ACK
                    <animateMotion dur="1.0s" begin="7.2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathS2C" />
                    </animateMotion>
                </text>
                <text fill="#1e3a5f" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">
                    ack=2
                    <animateMotion dur="1.0s" begin="7.2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear">
                        <mpath href="#pathS2C" />
                    </animateMotion>
                </text>
            </g>

            <!-- 连接建立 ESTABLISHED 状态显示 (延迟出现) -->
            <g opacity="0">
                <animate attributeName="opacity" values="0;0;1;1;0;0" dur="8.4s" begin="0s" repeatCount="indefinite" keyTimes="0;0.75;0.78;0.95;0.98;1" />
                <rect x="300" y="300" width="200" height="40" rx="20" fill="#1abc9c" opacity="0.9" />
                <text x="400" y="326" text-anchor="middle" font-size="15" fill="white" font-weight="bold">ESTABLISHED</text>
            </g>

            <!-- 阶段标签 (静态) -->
            <text x="120" y="120" text-anchor="middle" font-size="10" fill="#4a6a8a">① 客户端发起</text>
            <text x="400" y="120" text-anchor="middle" font-size="10" fill="#4a6a8a">② 网络传输</text>
            <text x="680" y="120" text-anchor="middle" font-size="10" fill="#4a6a8a">③ 服务端响应</text>

            <!-- 重传演示倒计时 (每循环末尾出现) -->
            <text x="400" y="360" text-anchor="middle" font-size="12" fill="#e67e22" font-weight="bold" opacity="0.8">
                ⏳ 重传演示 · 循环即将重启
                <animate attributeName="opacity" values="0;0;0;1;1;0" dur="8.4s" begin="0s" repeatCount="indefinite" keyTimes="0;0.7;0.75;0.8;0.95;1" />
            </text>
        </svg>
    </div>

    <div class="legend">
        <div class="legend-item"><span class="legend-color" style="background:#2d6cdf;"></span> 正常包 (SYN/ACK)</div>
        <div class="legend-item"><span class="legend-color" style="background:#27ae60;"></span> SYN-ACK / 确认</div>
        <div class="legend-item"><span class="legend-color" style="background:#e67e22;"></span> 数据包/重传包</div>
        <div class="legend-item"><span class="legend-dash"></span> 虚线 = 重传或丢包路径</div>
        <div class="legend-item"><span style="background:#e74c3c; width:10px;height:10px;border-radius:50%;"></span> 丢包警示</div>
    </div>
    <div class="footnote">
        ⏱️ 动画循环 8.4s：握手(0-3s) → 数据丢包(4.2s) → RTO超时(6s) → 重传(6-7.2s) → ESTABLISHED (7.5s) 
    </div>
</div>
</body>
</html>
```

在动画循环结束后增加“重传演示”倒计时提示，并在丢包瞬间高亮警示后暂停0.8秒，标注“超时重传”，避免用户误以为卡顿。

HTML 末尾 svg 和 script 标签未闭合，且缺少 ESTABLISHED 状态显示。请补全 </svg>、</html>，并在动画末尾（约 8.2s 后）添加 ESTABLISHED 状态文字（可置于服务端区域或链路下方），确保循环动画完整。

建议在动画末尾（约8.2s后）添加一个“ESTABLISHED”状态标签，置于客户端与服务端之间，并循环重置整个动画序列。当前HTML在ACK确认后未显示最终连接状态，且动画不会循环播放，不符合任务要求。

建议：在动画末尾（约8.5秒后）添加一个状态文本“ESTABLISHED”，并让整个动画循环（如用`<set>`或JS重置动画时间）。当前缺少最终连接状态显示，且动画未循环。请补上状态标签和循环控制。

建议：将整个动画改为单次完整序列（非循环），并在末尾显示“ESTABLISHED”状态；当前HTML缺少该状态显示，且动画循环会导致时序混乱。请添加一个在约8.5秒后出现并保持的“ESTABLISHED”文本标签，同时移除所有repeatCount="indefinite"的动画。

建议在动画末尾增加一个“ESTABLISHED”状态标签，并让整个动画循环播放。具体做法：在SVG底部添加一个状态文本，使用`<animate>`控制其显示时机（约8.5秒后出现），并设置外层`<svg>`或动画组`repeatCount="indefinite"`实现循环。同时确保所有`begin`时间基于循环周期合理设置。

建议：将丢包警示与RTO超时状态改为显式持久化标签（如“丢包！等待RTO”），并确保动画循环结束后重置所有元素状态，避免状态残留导致用户误判连接未建立。

建议在SVG末尾增加一个ESTABLISHED状态文本，使用`<text>`配合`<animate>`控制透明度，在重传ACK完成（约8.2s）后显示，持续至循环结束。同时为整个动画组添加`<animateTransform>`或JS循环重置，确保动画可无限循环播放。

建议：将动画总周期从8秒压缩至6秒，并调整各包起始时间（SYN 0s、SYN-ACK 1s、ACK 2s、DATA 2.8s、丢包3.4s、RETX 4.2s、ACK 5s），同时删除RTO超时闪烁圆点及其文字，以简化视觉复杂度。这样可减少等待时间、降低演示成本，并保持核心流程清晰。

<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>TCP握手与丢包重传</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#f4f7fb;display:flex;justify-content:center;align-items:center;min-height:100vh;font-family:system-ui,'Segoe UI',Roboto,sans-serif}
.card{background:white;border-radius:28px;box-shadow:0 12px 30px rgba(0,0,0,0.12);padding:20px 24px 28px;max-width:900px;width:100%}
h2{font-weight:500;font-size:1.3rem;color:#1e2b3c;margin-bottom:12px;display:flex;align-items:center;gap:8px}
h2 span{background:#eef2f6;padding:4px 12px;border-radius:30px;font-size:0.8rem;color:#2c3e50}
.svg-wrap{border:1px solid #dde5ed;border-radius:20px;background:#fafcff;overflow:hidden}
svg{display:block;width:100%;height:auto}
.legend{display:flex;flex-wrap:wrap;gap:16px 24px;margin-top:16px;font-size:0.8rem;color:#2c3e50}
.legend-item{display:flex;align-items:center;gap:6px}
.legend-color{width:20px;height:4px;border-radius:4px}
.legend-dash{width:20px;height:0;border-top:3px dashed #e67e22}
.footnote{margin-top:12px;font-size:0.75rem;color:#5b6f82;text-align:center;border-top:1px dashed #d0d9e3;padding-top:12px}
</style>
</head>
<body>
<div class="card">
<h2>🔁 TCP 三次握手 · 丢包重传 <span>RTO 演示</span></h2>
<div class="svg-wrap">
<svg viewBox="0 0 800 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="TCP握手与重传动画">
<defs>
<marker id="arrowBlue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 8 5 L 0 9 z" fill="#2d6cdf"/></marker>
<marker id="arrowOrange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 8 5 L 0 9 z" fill="#e67e22"/></marker>
<marker id="arrowGreen" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 8 5 L 0 9 z" fill="#27ae60"/></marker>
<path id="pathC2S" d="M 120 220 L 680 220" fill="none" stroke="none"/>
<path id="pathS2C" d="M 680 220 L 120 220" fill="none" stroke="none"/>
<path id="pathC2S_lost" d="M 120 220 L 400 220" fill="none" stroke="none"/>
<path id="pathRetrans" d="M 120 220 L 680 220" fill="none" stroke="none"/>
</defs>
<rect x="20" y="140" width="160" height="160" rx="18" fill="#eef3fa" stroke="#b8c9de" stroke-width="1.5"/>
<text x="100" y="170" text-anchor="middle" font-size="15" font-weight="bold" fill="#1e3a5f">客户端</text>
<text x="100" y="190" text-anchor="middle" font-size="11" fill="#3a5a7a">(发送方)</text>
<rect x="620" y="140" width="160" height="160" rx="18" fill="#eef3fa" stroke="#b8c9de" stroke-width="1.5"/>
<text x="700" y="170" text-anchor="middle" font-size="15" font-weight="bold" fill="#1e3a5f">服务端</text>
<text x="700" y="190" text-anchor="middle" font-size="11" fill="#3a5a7a">(接收方)</text>
<rect x="200" y="140" width="400" height="160" rx="18" fill="#f9fcfd" stroke="#cbd8e8" stroke-width="1.5" stroke-dasharray="6 4"/>
<text x="400" y="170" text-anchor="middle" font-size="13" fill="#4a6a8a">🌐 网络链路</text>
<text x="400" y="190" text-anchor="middle" font-size="10" fill="#6b8aa8">(可能丢包)</text>
<line x1="120" y1="220" x2="680" y2="220" stroke="#b0c6dd" stroke-width="2" stroke-dasharray="5 5" opacity="0.5"/>
<g>
<circle r="14" fill="#2d6cdf" stroke="#fff" stroke-width="2"><animateMotion dur="1s" begin="0s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathC2S"/></animateMotion></circle>
<text fill="white" font-size="9" font-weight="bold" text-anchor="middle" dy="4">SYN<animateMotion dur="1s" begin="0s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathC2S"/></animateMotion></text>
<text fill="#1e3a5f" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">seq=0<animateMotion dur="1s" begin="0s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathC2S"/></animateMotion></text>
</g>
<g>
<circle r="14" fill="#27ae60" stroke="#fff" stroke-width="2"><animateMotion dur="1s" begin="1s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathS2C"/></animateMotion></circle>
<text fill="white" font-size="8" font-weight="bold" text-anchor="middle" dy="4">SYN-ACK<animateMotion dur="1s" begin="1s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathS2C"/></animateMotion></text>
<text fill="#1e3a5f" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">seq=0 ack=1<animateMotion dur="1s" begin="1s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathS2C"/></animateMotion></text>
</g>
<g>
<circle r="12" fill="#2d6cdf" stroke="#fff" stroke-width="2" stroke-dasharray="3 2"><animateMotion dur="0.8s" begin="2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathC2S"/></animateMotion></circle>
<text fill="white" font-size="8" font-weight="bold" text-anchor="middle" dy="4">ACK<animateMotion dur="0.8s" begin="2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathC2S"/></animateMotion></text>
<text fill="#1e3a5f" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">ack=1<animateMotion dur="0.8s" begin="2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathC2S"/></animateMotion></text>
</g>
<g>
<circle r="13" fill="#e67e22" stroke="#fff" stroke-width="2"><animateMotion dur="0.8s" begin="2.8s" repeatCount="1" keyPoints="0;0.5" keyTimes="0;1" calcMode="linear"><mpath href="#pathC2S_lost"/></animateMotion></circle>
<text fill="white" font-size="9" font-weight="bold" text-anchor="middle" dy="4">DATA<animateMotion dur="0.8s" begin="2.8s" repeatCount="1" keyPoints="0;0.5" keyTimes="0;1" calcMode="linear"><mpath href="#pathC2S_lost"/></animateMotion></text>
<text fill="#c05f1a" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">seq=1<animateMotion dur="0.8s" begin="2.8s" repeatCount="1" keyPoints="0;0.5" keyTimes="0;1" calcMode="linear"><mpath href="#pathC2S_lost"/></animateMotion></text>
</g>
<g transform="translate(400,220)">
<text font-size="22" fill="#e74c3c" font-weight="bold" text-anchor="middle" dy="-20">✦<animate attributeName="opacity" values="0;1;1;0" dur="1.2s" begin="3.4s" repeatCount="1"/></text>
<text font-size="10" fill="#e74c3c" text-anchor="middle" dy="-5" font-weight="bold">丢包!<animate attributeName="opacity" values="0;1;1;0" dur="1.2s" begin="3.4s" repeatCount="1"/></text>
</g>
<text x="400" y="295" text-anchor="middle" font-size="11" fill="#c05f1a" font-weight="bold">丢包！等待RTO<animate attributeName="opacity" values="0;1;1;0" dur="1.2s" begin="3.4s" repeatCount="1"/></text>
<g>
<circle r="13" fill="#e67e22" stroke="#fff" stroke-width="2" stroke-dasharray="4 2"><animateMotion dur="0.8s" begin="4.2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathRetrans"/></animateMotion></circle>
<text fill="white" font-size="9" font-weight="bold" text-anchor="middle" dy="4">RETX<animateMotion dur="0.8s" begin="4.2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathRetrans"/></animateMotion></text>
<text fill="#c05f1a" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">seq=1 (重传)<animateMotion dur="0.8s" begin="4.2s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathRetrans"/></animateMotion></text>
</g>
<g>
<circle r="12" fill="#27ae60" stroke="#fff" stroke-width="2"><animateMotion dur="0.8s" begin="5s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathS2C"/></animateMotion></circle>
<text fill="white" font-size="8" font-weight="bold" text-anchor="middle" dy="4">ACK<animateMotion dur="0.8s" begin="5s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathS2C"/></animateMotion></text>
<text fill="#1e3a5f" font-size="9" dy="-18" text-anchor="middle" font-weight="bold">ack=2<animateMotion dur="0.8s" begin="5s" repeatCount="1" keyPoints="0;1" keyTimes="0;1" calcMode="linear"><mpath href="#pathS2C"/></animateMotion></text>
</g>
<text x="400" y="340" text-anchor="middle" font-size="16" font-weight="bold" fill="#27ae60" opacity="0">ESTABLISHED<animate attributeName="opacity" values="0;1" dur="0.5s" begin="5.8s" fill="freeze"/></text>
<text x="400" y="360" text-anchor="middle" font-size="10" fill="#5b6f82" opacity="0">连接建立<animate attributeName="opacity" values="0;1" dur="0.5s" begin="5.8s" fill="freeze"/></text>
</svg>
</div>
<div class="legend">
<div class="legend-item"><span class="legend-color" style="background:#2d6cdf"></span> SYN / ACK</div>
<div class="legend-item"><span class="legend-color" style="background:#27ae60"></span> SYN-ACK / 确认</div>
<div class="legend-item"><span class="legend-color" style="background:#e67e22"></span> 数据 / 重传</div>
<div class="legend-item"><span class="legend-dash"></span> 丢包路径</div>
</div>
<div class="footnote">动画循环周期 6s · 丢包后触发 RTO 重传 · 最终 ESTABLISHED</div>
</div>
<script>
const svg=document.querySelector('svg');
const anims=svg.querySelectorAll('animate,animateMotion');
let t0=null;
function loop(t){
if(!t0)t0=t;
const elapsed=(t-t0)/1000;
const cycle=6;
const pos=elapsed%cycle;
anims.forEach(a=>{
const begin=parseFloat(a.getAttribute('begin')||'0');
const dur=parseFloat(a.getAttribute('dur')||'1');
const end=begin+dur;
if(pos>=begin&&pos<end){
a.beginElement();
}
});
requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
</script>
</body>
</html>