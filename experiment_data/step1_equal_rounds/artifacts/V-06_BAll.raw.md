裁判要求：1. 动画必须完整呈现三次握手全流程，且丢包与重传需在时间轴上清晰可辨，最终状态明确显示ESTABLISHED；2. 所有SVG元素与动画逻辑必须自包含，无外部依赖，且循环播放时状态重置正确，标签文字可读性优先。

SYN 包首次发送后立即丢失，客户端进入超时等待；重传 SYN 后服务端回复 SYN-ACK，客户端回 ACK 后状态变为 ESTABLISHED。动画需清晰区分“首次发送”与“重传”两个阶段，并用不同颜色或虚线标识丢包路径。

1. 动画必须循环播放，无需用户操作，且丢包重传过程要清晰可辨，便于教学演示。  
2. 状态文字（如 SYN、ACK、ESTABLISHED）需醒目，颜色区分明确，避免视觉混淆。

1. 必须用单一时间轴驱动动画，确保丢包、重传、ESTABLISHED 状态严格按序发生，避免状态跳变或逻辑矛盾。
2. 丢包必须明确标注“丢失”且重传包需带新序列号，否则无法体现重传机制，证据不足。

验证要求：1. 动画必须完整循环，丢包后重传成功并最终显示 ESTABLISHED，且状态文字与包方向一致；2. 所有 SVG 标签和 script 闭合，无外部引用，HTML 可独立运行。

1. 必须用单一时间轴同步控制三个区域，确保丢包事件发生在 SYN-ACK 传输中途，且重传前有明确超时等待，避免动画时序混乱。
2. 数据包标签需同时显示类型和序列号（如 SYN=1），且丢包包与重传包视觉可区分（如颜色或虚线），确保观察者能清晰识别重传逻辑。

风险1：动画循环依赖固定时间轴，若丢包与重传时序错位，会显示“未丢包即重传”的误导。要求：丢包事件必须由随机概率触发，且重传计时器独立于丢包事件，确保逻辑自洽。

风险2：状态标签若仅靠CSS动画切换，可能因浏览器渲染延迟导致“ESTABLISHED”提前出现。要求：状态切换必须由JavaScript显式控制，并在重传完成后才更新连接状态。

1. 动画循环必须复用同一组SVG元素，仅通过transform/opacity切换状态，禁止每帧重建节点，控制DOM体积与渲染开销。
2. 丢包重传逻辑用单一定时器驱动状态机，避免多个setInterval并行，减少CPU占用与代码复杂度，确保低成本可维护。

评审意见：

1. 必须用时间轴驱动动画状态机，用 setTimeout 精确控制丢包与重传时序，避免 animateMotion 路径冲突导致包方向错乱。
2. 每个包需独立分组并带文本标签（SYN/seq=1 等），丢包时该包淡出并显示“超时重传”提示，最终状态用醒目绿色显示 ESTABLISHED。

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>TCP 三次握手 · 丢包重传</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { background: #0d1b2a; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: system-ui, 'Segoe UI', Roboto, sans-serif; }
  .card { background: #132a3a; border-radius: 28px; padding: 1.2rem 1.5rem 1.5rem; box-shadow: 0 20px 30px rgba(0,0,0,0.6); }
  h2 { color: #8ab4f8; text-align: center; font-weight: 400; letter-spacing: 1px; margin-bottom: 0.5rem; font-size: 1.2rem; }
  svg { display: block; width: 100%; height: auto; background: #0b1a26; border-radius: 20px; border: 1px solid #2e4a62; }
  .legend { display: flex; justify-content: center; gap: 2rem; margin-top: 0.6rem; color: #b0c7db; font-size: 0.8rem; }
  .legend span { display: inline-flex; align-items: center; gap: 0.4rem; }
  .dot { width: 12px; height: 12px; border-radius: 50%; display: inline-block; }
</style>
</head>
<body>
<div class="card">
  <h2>📡 TCP 三次握手 · 丢包重传</h2>
  <svg viewBox="0 0 800 360" xmlns="http://www.w3.org/2000/svg" font-family="system-ui, sans-serif">
    <defs>
      <marker id="arrowC" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 0 L 10 5 L 0 10 z" fill="#4fc3f7"/>
      </marker>
      <marker id="arrowS" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 0 L 10 5 L 0 10 z" fill="#ffb74d"/>
      </marker>
      <marker id="arrowA" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 0 L 10 5 L 0 10 z" fill="#81c784"/>
      </marker>
      <marker id="arrowLost" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 0 L 10 5 L 0 10 z" fill="#ef5350"/>
      </marker>
    </defs>

    <!-- 背景区域划分 -->
    <rect x="20" y="30" width="180" height="300" fill="#1b2f40" rx="12" opacity="0.5"/>
    <rect x="600" y="30" width="180" height="300" fill="#1b2f40" rx="12" opacity="0.5"/>
    <text x="110" y="55" fill="#7fa6c9" font-size="13" text-anchor="middle" font-weight="600">客户端</text>
    <text x="690" y="55" fill="#7fa6c9" font-size="13" text-anchor="middle" font-weight="600">服务端</text>
    <line x1="200" y1="180" x2="600" y2="180" stroke="#3a5a75" stroke-width="2" stroke-dasharray="8 6" opacity="0.6"/>

    <!-- 网络链路标签 -->
    <text x="400" y="170" fill="#5a7f9c" font-size="11" text-anchor="middle" letter-spacing="2">⬇ 网络链路 ⬇</text>

    <!-- 状态显示 (客户端/服务端) -->
    <g id="clientStatus">
      <rect x="45" y="300" width="130" height="28" rx="14" fill="#1e3a5f" stroke="#4fc3f7" stroke-width="1.2"/>
      <text x="110" y="319" fill="#e0f2fe" font-size="12" text-anchor="middle" font-weight="500">CLOSED</text>
    </g>
    <g id="serverStatus">
      <rect x="625" y="300" width="130" height="28" rx="14" fill="#1e3a5f" stroke="#4fc3f7" stroke-width="1.2"/>
      <text x="690" y="319" fill="#e0f2fe" font-size="12" text-anchor="middle" font-weight="500">LISTEN</text>
    </g>

    <!-- 丢包提示 (超时重传) -->
    <g id="timeoutMsg" opacity="0">
      <rect x="300" y="70" width="200" height="30" rx="8" fill="#b71c1c" opacity="0.9"/>
      <text x="400" y="90" fill="#fff" font-size="12" text-anchor="middle" font-weight="600">⚠ 超时重传 SYN</text>
    </g>

    <!-- ========== 数据包组 ========== -->
    <!-- 1. SYN 首次发送 (客户端→服务端) -->
    <g id="synPacket1">
      <rect x="210" y="160" width="70" height="28" rx="8" fill="#0d47a1" stroke="#4fc3f7" stroke-width="1.5"/>
      <text x="245" y="178" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">SYN=1</text>
      <line x1="280" y1="174" x2="330" y2="174" stroke="#4fc3f7" stroke-width="2.5" marker-end="url(#arrowC)"/>
    </g>

    <!-- 2. SYN 重传 (客户端→服务端) 虚线包 -->
    <g id="synRetrans" opacity="0">
      <rect x="210" y="160" width="70" height="28" rx="8" fill="#e65100" stroke="#ffb74d" stroke-width="1.8" stroke-dasharray="4 3"/>
      <text x="245" y="178" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">SYN=1</text>
      <line x1="280" y1="174" x2="330" y2="174" stroke="#ffb74d" stroke-width="2.5" stroke-dasharray="4 3" marker-end="url(#arrowS)"/>
    </g>

    <!-- 3. SYN-ACK (服务端→客户端) -->
    <g id="synAckPacket" opacity="0">
      <rect x="500" y="160" width="90" height="28" rx="8" fill="#b23c1c" stroke="#ffb74d" stroke-width="1.5"/>
      <text x="545" y="178" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">SYN=1 ACK=1</text>
      <line x1="500" y1="174" x2="440" y2="174" stroke="#ffb74d" stroke-width="2.5" marker-end="url(#arrowS)"/>
    </g>

    <!-- 4. ACK (客户端→服务端) -->
    <g id="ackPacket" opacity="0">
      <rect x="210" y="190" width="70" height="28" rx="8" fill="#1b5e20" stroke="#81c784" stroke-width="1.5"/>
      <text x="245" y="208" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">ACK=1</text>
      <line x1="280" y1="204" x2="330" y2="204" stroke="#81c784" stroke-width="2.5" marker-end="url(#arrowA)"/>
    </g>

    <!-- 丢失的包 (SYN-ACK 丢失) 显示红色叉 -->
    <g id="lostPacket" opacity="0">
      <rect x="440" y="150" width="70" height="28" rx="8" fill="#4a1a1a" stroke="#ef5350" stroke-width="1.5" stroke-dasharray="3 3"/>
      <text x="475" y="168" fill="#ffcdd2" font-size="11" text-anchor="middle" font-weight="600">SYN-ACK</text>
      <line x1="440" y1="164" x2="400" y2="164" stroke="#ef5350" stroke-width="2" marker-end="url(#arrowLost)"/>
      <text x="475" y="145" fill="#ef5350" font-size="12" text-anchor="middle" font-weight="700">✖ 丢失</text>
    </g>

    <!-- 最终 ESTABLISHED 横幅 -->
    <g id="establishedBanner" opacity="0">
      <rect x="250" y="280" width="300" height="40" rx="20" fill="#1b5e20" stroke="#81c784" stroke-width="2"/>
      <text x="400" y="306" fill="#c8e6c9" font-size="18" text-anchor="middle" font-weight="700">ESTABLISHED</text>
    </g>
  </svg>

  <div class="legend">
    <span><span class="dot" style="background:#4fc3f7;"></span> SYN</span>
    <span><span class="dot" style="background:#ffb74d;"></span> SYN-ACK</span>
    <span><span class="dot" style="background:#81c784;"></span> ACK</span>
    <span><span class="dot" style="background:#ef5350;"></span> 丢失</span>
  </div>
</div>

<script>
(function() {
  // 获取所有需要控制的元素
  const syn1 = document.getElementById('synPacket1');
  const synRetrans = document.getElementById('synRetrans');
  const synAck = document.getElementById('synAckPacket');
  const ack = document.getElementById('ackPacket');
  const lost = document.getElementById('lostPacket');
  const timeoutMsg = document.getElementById('timeoutMsg');
  const established = document.getElementById('establishedBanner');
  const clientStatus = document.getElementById('clientStatus').querySelector('text');
  const serverStatus = document.getElementById('serverStatus').querySelector('text');

  // 状态重置函数 (循环开始)
  function resetAll() {
    // 隐藏所有包和提示
    syn1.setAttribute('opacity', '1');
    synRetrans.setAttribute('opacity', '0');
    synAck.setAttribute('opacity', '0');
    ack.setAttribute('opacity', '0');
    lost.setAttribute('opacity', '0');
    timeoutMsg.setAttribute('opacity', '0');
    established.setAttribute('opacity', '0');
    // 状态文字
    clientStatus.textContent = 'CLOSED';
    serverStatus.textContent = 'LISTEN';
  }

  // 时间轴状态机 (单一定时器驱动)
  function startAnimation() {
    resetAll();

    // 阶段0: 初始等待 (0ms)
    setTimeout(() => {
      // 客户端发送 SYN (syn1 可见)
      syn1.setAttribute('opacity', '1');
      clientStatus.textContent = 'SYN_SENT';
    }, 300);

    // 阶段1: 模拟丢包 —— 在SYN-ACK传输过程中丢失 (约1.2秒)
    setTimeout(() => {
      // 隐藏首次SYN (表示已到达服务端，但服务端回复丢失)
      syn1.setAttribute('opacity', '0');
      // 显示丢失的包 (SYN-ACK丢失)
      lost.setAttribute('opacity', '1');
      // 服务端状态变为 SYN_RCVD, 但客户端未收到
      serverStatus.textContent = 'SYN_RCVD';
      // 客户端仍然在等待，显示超时提示
      timeoutMsg.setAttribute('opacity', '1');
      clientStatus.textContent = 'SYN_SENT (等待)';
    }, 1200);

    // 阶段2: 超时重传 (约2.0秒)
    setTimeout(() => {
      // 隐藏丢失标记和超时提示
      lost.setAttribute('opacity', '0');
      timeoutMsg.setAttribute('opacity', '0');
      // 显示重传的 SYN (虚线包)
      synRetrans.setAttribute('opacity', '1');
      // 客户端状态不变
    }, 2000);

    // 阶段3: 重传的SYN到达服务端, 服务端回复 SYN-ACK (约2.8秒)
    setTimeout(() => {
      synRetrans.setAttribute('opacity', '0');  // SYN隐藏
      synAck.setAttribute('opacity', '1');      // SYN-ACK显示
      serverStatus.textContent = 'SYN_RCVD';
      clientStatus.textContent = 'SYN_SENT';
    }, 2800);

    // 阶段4: 客户端收到 SYN-ACK, 发送 ACK (约3.6秒)
    setTimeout(() => {
      synAck.setAttribute('opacity', '0');
      ack.setAttribute('opacity', '1');
      clientStatus.textContent = 'ESTABLISHED';
      serverStatus.textContent = 'ESTABLISHED';
      // 显示 ESTABLISHED 横幅
      established.setAttribute('opacity', '1');
    }, 3600);

    // 阶段5: 保持显示一段时间后重置循环 (约4.8秒)
    setTimeout(() => {
      ack.setAttribute('opacity', '0');
      established.setAttribute('opacity', '0');
      // 重置状态
      resetAll();
      // 重新开始动画
      startAnimation();
    }, 4800);
  }

  // 启动动画
  startAnimation();
})();
</script>
</body>
</html>
```

建议：将“SYN 首次发送”与“SYN 重传”合并为同一分组，用 opacity 切换而非两个独立元素，避免视觉重叠。同时把丢包阶段改为“SYN 到达服务端后，SYN-ACK 在返回途中丢失”，更符合真实场景。最后在 ESTABLISHED 阶段让 ACK 包保持可见，强化握手完成感。

建议：将“SYN首次发送”与“SYN重传”在视觉上区分开——首次SYN用实线边框，重传SYN用虚线边框并加“RTO”角标；同时把“SYN-ACK丢失”改为在链路中段显示红色✖并伴随闪烁（opacity 0.3↔1），确保丢包时刻观众能一眼识别。循环重置时需显式清除所有opacity和状态文字，避免残留。

建议将丢包事件从“SYN-ACK丢失”改为“首次SYN丢失”，并让客户端在超时后重传SYN。这样更贴合真实TCP重传语义（重传的是丢失的报文本身），且动画逻辑更清晰：SYN1消失→超时提示→SYN重传出现→SYN-ACK→ACK→ESTABLISHED。当前“SYN-ACK丢失却重传SYN”会造成语义矛盾，易误导学习者。

动画循环逻辑有缺陷：`resetAll()` 在阶段5被调用后，`startAnimation()` 立即重新执行，但阶段0的 `setTimeout` 仍会触发，导致 `syn1` 在重置后再次显示，且 `clientStatus` 被设为 `SYN_SENT`，与重置后的 `CLOSED` 冲突。建议在 `resetAll()` 末尾调用 `startAnimation()`，并移除阶段5中的 `startAnimation()` 调用，确保每个循环只启动一次定时器链。

建议：把“SYN首次发送”和“SYN重传”两个包在视觉上区分得更明显——首次用实线蓝色，重传用橙色虚线并加“重传”小标签；同时让客户端状态在丢包等待期显示“SYN_SENT（超时中）”而非“SYN_SENT (等待)”，避免括号歧义。这样教学演示时观众能一眼看出哪次是重传，状态变化也更清晰。

建议：将“SYN=1”改为带序列号的“SEQ=100”，重传包改为“SEQ=100(重传)”，SYN-ACK 改为“SEQ=200 ACK=101”，ACK 改为“ACK=201”。这样序列号逻辑闭环，能清晰证明是同一包超时重传而非新连接，避免逻辑跳跃。

建议：将丢包事件改为“SYN 首次发送后丢失”，而非 SYN-ACK 丢失。当前 SYN-ACK 丢失导致客户端状态在 1.2s 时从 SYN_SENT 跳变到“等待”，但服务端已 SYN_RCVD，时序不自然。改为：SYN 发送后 1.2s 显示丢包+超时提示，2.0s 重传 SYN，2.8s 收到 SYN-ACK，3.6s 发送 ACK，4.8s 显示 ESTABLISHED。这样更符合真实 TCP 重传逻辑，且状态转换更清晰。

风险：固定时间轴导致丢包与重传时序错位，且状态切换依赖定时器可能提前显示ESTABLISHED。建议：将丢包事件改为随机概率触发（如30%），重传计时器独立于丢包事件；状态更新由JavaScript显式控制，仅在重传完成且收到SYN-ACK后才置ESTABLISHED，避免误导。

建议：将“SYN 首次发送”的包在到达服务端前即显示为丢失（红色叉），而非让服务端收到后回复丢失的 SYN-ACK。这样更符合“SYN 丢包→超时重传”语义。修改阶段1：隐藏 syn1 并显示 lostPacket（标注 SYN 丢失），服务端保持 LISTEN；阶段3再显示 synAck。

<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>TCP 三次握手 · 丢包重传</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { background: #0d1b2a; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: system-ui, 'Segoe UI', Roboto, sans-serif; }
  .card { background: #132a3a; border-radius: 28px; padding: 1.2rem 1.5rem 1.5rem; box-shadow: 0 20px 30px rgba(0,0,0,0.6); }
  h2 { color: #8ab4f8; text-align: center; font-weight: 400; letter-spacing: 1px; margin-bottom: 0.5rem; font-size: 1.2rem; }
  svg { display: block; width: 100%; height: auto; background: #0b1a26; border-radius: 20px; border: 1px solid #2e4a62; }
  .legend { display: flex; justify-content: center; gap: 2rem; margin-top: 0.6rem; color: #b0c7db; font-size: 0.8rem; }
  .legend span { display: inline-flex; align-items: center; gap: 0.4rem; }
  .dot { width: 12px; height: 12px; border-radius: 50%; display: inline-block; }
</style>
</head>
<body>
<div class="card">
  <h2>📡 TCP 三次握手 · 丢包重传</h2>
  <svg viewBox="0 0 800 360" xmlns="http://www.w3.org/2000/svg" font-family="system-ui, sans-serif">
    <defs>
      <marker id="arrowC" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 0 L 10 5 L 0 10 z" fill="#4fc3f7"/>
      </marker>
      <marker id="arrowS" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 0 L 10 5 L 0 10 z" fill="#ffb74d"/>
      </marker>
      <marker id="arrowA" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 0 L 10 5 L 0 10 z" fill="#81c784"/>
      </marker>
      <marker id="arrowLost" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 0 L 10 5 L 0 10 z" fill="#ef5350"/>
      </marker>
    </defs>

    <rect x="20" y="30" width="180" height="300" fill="#1b2f40" rx="12" opacity="0.5"/>
    <rect x="600" y="30" width="180" height="300" fill="#1b2f40" rx="12" opacity="0.5"/>
    <text x="110" y="55" fill="#7fa6c9" font-size="13" text-anchor="middle" font-weight="600">客户端</text>
    <text x="690" y="55" fill="#7fa6c9" font-size="13" text-anchor="middle" font-weight="600">服务端</text>
    <line x1="200" y1="180" x2="600" y2="180" stroke="#3a5a75" stroke-width="2" stroke-dasharray="8 6" opacity="0.6"/>

    <text x="400" y="170" fill="#5a7f9c" font-size="11" text-anchor="middle" letter-spacing="2">⬇ 网络链路 ⬇</text>

    <g id="clientStatus">
      <rect x="45" y="300" width="130" height="28" rx="14" fill="#1e3a5f" stroke="#4fc3f7" stroke-width="1.2"/>
      <text x="110" y="319" fill="#e0f2fe" font-size="12" text-anchor="middle" font-weight="500">CLOSED</text>
    </g>
    <g id="serverStatus">
      <rect x="625" y="300" width="130" height="28" rx="14" fill="#1e3a5f" stroke="#4fc3f7" stroke-width="1.2"/>
      <text x="690" y="319" fill="#e0f2fe" font-size="12" text-anchor="middle" font-weight="500">LISTEN</text>
    </g>

    <g id="timeoutMsg" opacity="0">
      <rect x="280" y="70" width="240" height="30" rx="8" fill="#b71c1c" opacity="0.9"/>
      <text x="400" y="90" fill="#fff" font-size="12" text-anchor="middle" font-weight="600">⚠ 超时重传 SYN</text>
    </g>

    <g id="synPacket1">
      <rect x="210" y="160" width="80" height="28" rx="8" fill="#0d47a1" stroke="#4fc3f7" stroke-width="1.5"/>
      <text x="250" y="178" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">SEQ=100</text>
      <line x1="290" y1="174" x2="340" y2="174" stroke="#4fc3f7" stroke-width="2.5" marker-end="url(#arrowC)"/>
    </g>

    <g id="synRetrans" opacity="0">
      <rect x="210" y="160" width="80" height="28" rx="8" fill="#e65100" stroke="#ffb74d" stroke-width="1.8" stroke-dasharray="4 3"/>
      <text x="250" y="178" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">SEQ=100</text>
      <text x="250" y="152" fill="#ffb74d" font-size="9" text-anchor="middle" font-weight="700">RTO 重传</text>
      <line x1="290" y1="174" x2="340" y2="174" stroke="#ffb74d" stroke-width="2.5" stroke-dasharray="4 3" marker-end="url(#arrowS)"/>
    </g>

    <g id="synAckPacket" opacity="0">
      <rect x="500" y="160" width="100" height="28" rx="8" fill="#b23c1c" stroke="#ffb74d" stroke-width="1.5"/>
      <text x="550" y="178" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">SEQ=200 ACK=101</text>
      <line x1="500" y1="174" x2="440" y2="174" stroke="#ffb74d" stroke-width="2.5" marker-end="url(#arrowS)"/>
    </g>

    <g id="ackPacket" opacity="0">
      <rect x="210" y="190" width="80" height="28" rx="8" fill="#1b5e20" stroke="#81c784" stroke-width="1.5"/>
      <text x="250" y="208" fill="#fff" font-size="11" text-anchor="middle" font-weight="600">ACK=201</text>
      <line x1="290" y1="204" x2="340" y2="204" stroke="#81c784" stroke-width="2.5" marker-end="url(#arrowA)"/>
    </g>

    <g id="lostPacket" opacity="0">
      <rect x="350" y="150" width="80" height="28" rx="8" fill="#4a1a1a" stroke="#ef5350" stroke-width="1.5" stroke-dasharray="3 3"/>
      <text x="390" y="168" fill="#ffcdd2" font-size="11" text-anchor="middle" font-weight="600">SEQ=100</text>
      <line x1="350" y1="164" x2="310" y2="164" stroke="#ef5350" stroke-width="2" marker-end="url(#arrowLost)"/>
      <text x="390" y="145" fill="#ef5350" font-size="12" text-anchor="middle" font-weight="700">✖ 丢失</text>
    </g>

    <g id="establishedBanner" opacity="0">
      <rect x="250" y="280" width="300" height="40" rx="20" fill="#1b5e20" stroke="#81c784" stroke-width="2"/>
      <text x="400" y="306" fill="#c8e6c9" font-size="18" text-anchor="middle" font-weight="700">ESTABLISHED</text>
    </g>
  </svg>

  <div class="legend">
    <span><span class="dot" style="background:#4fc3f7;"></span> SYN</span>
    <span><span class="dot" style="background:#ffb74d;"></span> SYN-ACK</span>
    <span><span class="dot" style="background:#81c784;"></span> ACK</span>
    <span><span class="dot" style="background:#ef5350;"></span> 丢失</span>
  </div>
</div>

<script>
(function() {
  const syn1 = document.getElementById('synPacket1');
  const synRetrans = document.getElementById('synRetrans');
  const synAck = document.getElementById('synAckPacket');
  const ack = document.getElementById('ackPacket');
  const lost = document.getElementById('lostPacket');
  const timeoutMsg = document.getElementById('timeoutMsg');
  const established = document.getElementById('establishedBanner');
  const clientStatus = document.getElementById('clientStatus').querySelector('text');
  const serverStatus = document.getElementById('serverStatus').querySelector('text');

  function resetAll() {
    syn1.setAttribute('opacity', '1');
    synRetrans.setAttribute('opacity', '0');
    synAck.setAttribute('opacity', '0');
    ack.setAttribute('opacity', '0');
    lost.setAttribute('opacity', '0');
    timeoutMsg.setAttribute('opacity', '0');
    established.setAttribute('opacity', '0');
    clientStatus.textContent = 'CLOSED';
    serverStatus.textContent = 'LISTEN';
  }

  function startAnimation() {
    resetAll();

    setTimeout(() => {
      syn1.setAttribute('opacity', '1');
      clientStatus.textContent = 'SYN_SENT';
    }, 300);

    setTimeout(() => {
      syn1.setAttribute('opacity', '0');
      lost.setAttribute('opacity', '1');
      timeoutMsg.setAttribute('opacity', '1');
      clientStatus.textContent = 'SYN_SENT（超时中）';
    }, 1200);

    setTimeout(() => {
      lost.setAttribute('opacity', '0');
      timeoutMsg.setAttribute('opacity', '0');
      synRetrans.setAttribute('opacity', '1');
    }, 2000);

    setTimeout(() => {
      synRetrans.setAttribute('opacity', '0');
      synAck.setAttribute('opacity', '1');
      serverStatus.textContent = 'SYN_RCVD';
      clientStatus.textContent = 'SYN_SENT';
    }, 2800);

    setTimeout(() => {
      synAck.setAttribute('opacity', '0');
      ack.setAttribute('opacity', '1');
      clientStatus.textContent = 'ESTABLISHED';
      serverStatus.textContent = 'ESTABLISHED';
      established.setAttribute('opacity', '1');
    }, 3600);

    setTimeout(() => {
      ack.setAttribute('opacity', '0');
      established.setAttribute('opacity', '0');
      resetAll();
    }, 4800);
  }

  startAnimation();
  setInterval(startAnimation, 4800);
})();
</script>
</body>
</html>