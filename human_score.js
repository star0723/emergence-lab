(function () {
  'use strict';

  let state;
  let selectedTask;
  const timers = new Map();
  const pending = new Map();
  const $ = (selector, parent = document) => parent.querySelector(selector);
  const escapeHtml = (value) => String(value == null ? '' : value).replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]));

  async function api(path, options) {
    const response = await fetch(path, options);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `请求失败 (${response.status})`);
    return data;
  }

  function rating(taskId, blindId) {
    return state.ratings[taskId]?.[blindId] || {};
  }

  function progress() {
    $('#progress').textContent = `${state.submitted} / ${state.total} 已确认`;
  }

  function renderToolbar() {
    const tabs = state.tasks.map((task) => {
      const done = task.blind_ids.every((blindId) => rating(task.id, blindId).status === 'submitted');
      return `<button type="button" class="task-tab ${task.id === selectedTask ? 'active' : ''} ${done ? 'complete' : ''}" data-task="${task.id}">${task.id} ${escapeHtml(task.title)}</button>`;
    }).join('');
    $('#toolbar').innerHTML = tabs + '<span class="toolbar-spacer"></span><button type="button" class="command" id="export" title="评分全部确认后导出原始数据"' + (state.revealed ? '' : ' disabled') + '>导出人工评分</button>';
    $('#toolbar').querySelectorAll('[data-task]').forEach((button) => button.addEventListener('click', () => {
      selectedTask = button.dataset.task;
      render();
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }));
    $('#export').addEventListener('click', () => { window.location.href = '/api/human-review/export'; });
  }

  function itemHtml(task, blindId) {
    const saved = rating(task.id, blindId);
    const noDelivery = !!saved.undeliverable;
    const fields = task.rubric.map((item) => {
      const value = saved.dimensions?.[item.key];
      return `<div class="rubric"><label for="${task.id}-${blindId}-${item.key}">${escapeHtml(item.label)} <b>/ ${item.max}</b><small>${escapeHtml(item.description)}</small></label><input id="${task.id}-${blindId}-${item.key}" data-key="${item.key}" type="number" min="0" max="${item.max}" step="1" inputmode="decimal" value="${value == null ? '' : value}" ${noDelivery ? 'disabled' : ''}></div>`;
    }).join('');
    const condition = state.revealed ? ` · ${escapeHtml(state.condition_map[task.id][blindId])}` : '';
    return `<article class="artifact" data-task="${task.id}" data-blind="${blindId}">
      <div class="artifact-header"><h3>工件 ${blindId}${condition}</h3><span class="state ${saved.status === 'submitted' ? 'done' : ''}">${saved.status === 'submitted' ? '已确认' : saved.status === 'draft' ? '草稿已保存' : '待评分'}</span></div>
      <iframe sandbox="allow-scripts" loading="lazy" src="/artifact/${task.id}/${blindId}" title="${task.id} 工件 ${blindId}"></iframe>
      <div class="artifact-actions"><a href="/artifact/${task.id}/${blindId}" target="_blank" rel="noopener">单独查看动画 ↗</a></div>
      <div class="form">${fields}<label class="delivery"><input type="checkbox" class="undeliverable" ${noDelivery ? 'checked' : ''}>无法完成交付，人工记 0 分</label>
      <textarea class="notes" placeholder="写下具体错误或评分依据" aria-label="工件 ${blindId} 评语">${escapeHtml(saved.notes || '')}</textarea>
      <div class="form-footer"><span class="total">人工分 <strong>—</strong> / 100</span><button type="button" class="submit">确认评分</button></div>
      <div class="message" aria-live="polite"></div></div>
    </article>`;
  }

  function collect(card, status) {
    const dimensions = {};
    card.querySelectorAll('[data-key]').forEach((input) => {
      dimensions[input.dataset.key] = input.value === '' ? null : Number(input.value);
    });
    return {
      task_id: card.dataset.task,
      blind_id: card.dataset.blind,
      status,
      dimensions,
      undeliverable: $('.undeliverable', card).checked,
      notes: $('.notes', card).value,
    };
  }

  function updateTotal(card) {
    const data = collect(card, 'draft');
    const numbers = Object.values(data.dimensions);
    const total = data.undeliverable ? '0' : numbers.every((x) => x !== null && Number.isFinite(x)) ? String(numbers.reduce((a, b) => a + b, 0)) : '—';
    $('.total strong', card).textContent = total;
  }

  function message(card, value, isError = false) {
    const area = $('.message', card);
    area.textContent = value;
    area.classList.toggle('error', isError);
  }

  async function save(card, status) {
    const data = collect(card, status);
    const key = `${data.task_id}:${data.blind_id}`;
    const prior = pending.get(key) || Promise.resolve();
    const work = prior.catch(() => {}).then(() => api('/api/human-review', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }));
    pending.set(key, work);
    try {
      const response = await work;
      state.ratings[data.task_id] ||= {};
      state.ratings[data.task_id][data.blind_id] = response.rating;
      state.submitted = response.submitted;
      state.revealed = response.revealed;
      progress();
      $('.state', card).textContent = status === 'submitted' ? '已确认' : '草稿已保存';
      $('.state', card).classList.toggle('done', status === 'submitted');
      message(card, status === 'submitted' ? '已保存到实验结果' : '草稿已保存');
      renderToolbar();
      if (response.revealed) {
        state = await api('/api/human-review');
        render();
      }
    } catch (error) {
      message(card, error.message, true);
      throw error;
    } finally {
      if (pending.get(key) === work) pending.delete(key);
    }
  }

  function bindCard(card) {
    const key = `${card.dataset.task}:${card.dataset.blind}`;
    const schedule = () => {
      updateTotal(card);
      $('.state', card).textContent = '编辑中';
      $('.state', card).classList.remove('done');
      clearTimeout(timers.get(key));
      timers.set(key, setTimeout(() => { save(card, 'draft').catch(() => {}); }, 650));
    };
    card.querySelectorAll('input[type="number"], .notes').forEach((input) => input.addEventListener('input', schedule));
    $('.undeliverable', card).addEventListener('change', (event) => {
      card.querySelectorAll('input[type="number"]').forEach((input) => { input.disabled = event.target.checked; });
      schedule();
    });
    $('.submit', card).addEventListener('click', async (event) => {
      clearTimeout(timers.get(key));
      event.currentTarget.disabled = true;
      try { await save(card, 'submitted'); }
      catch (_) { /* The card displays the validation or network error. */ }
      finally { if (event.currentTarget.isConnected) event.currentTarget.disabled = false; }
    });
    updateTotal(card);
  }

  function renderSummary() {
    const section = $('#summary');
    section.hidden = !state.revealed;
    if (!state.revealed) return;
    const columns = ['B0', 'B4Loop', 'SO-Role'];
    const rows = state.tasks.map((task) => {
      const byCondition = Object.fromEntries(task.blind_ids.map((blind) => [state.condition_map[task.id][blind], rating(task.id, blind).score]));
      return `<tr><th scope="row">${task.id} ${escapeHtml(task.title)}</th>${columns.map((condition) => `<td>${byCondition[condition]}</td>`).join('')}</tr>`;
    }).join('');
    section.innerHTML = `<h2>人工评分结果</h2><table><thead><tr><th>任务</th>${columns.map((x) => `<th>${x}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table><p>四个任务各运行一次，只能做同题配对描述，不能据此宣称统计显著性。</p>`;
  }

  function render() {
    renderToolbar();
    progress();
    const task = state.tasks.find((item) => item.id === selectedTask);
    $('#task').innerHTML = `<div class="task-head"><h2>${task.id} · ${escapeHtml(task.title)}</h2><p>${escapeHtml(task.problem)}</p></div><div class="grid">${task.blind_ids.map((blindId) => itemHtml(task, blindId)).join('')}</div>`;
    $('#task').querySelectorAll('.artifact').forEach(bindCard);
    renderSummary();
  }

  api('/api/human-review').then((data) => {
    state = data;
    selectedTask = data.tasks.find((task) => task.blind_ids.some((blind) => rating(task.id, blind).status !== 'submitted'))?.id || data.tasks[0].id;
    render();
  }).catch((error) => { $('#error').textContent = error.message; });
})();
