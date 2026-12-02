/* 영상 학습 플레이어: 챕터 이동, 챕터 반복, 속도, 자막(자체 렌더). file:// 에서도 동작하도록 데이터는 JS로 로드한다. */
(function () {
  const D = window.EXPLAINER_DATA, N = window.EXPLAINER_NOTES || {};
  const $ = (s) => document.querySelector(s);
  const v = $('#video'), sub = $('#sub'), scrub = $('#scrub'), timeEl = $('#time'), list = $('#chlist'), notes = $('#notes');
  const st = { loop: false, cc: true, ch: -1 };
  const fmt = (t) => { t = Math.max(0, t || 0); const m = Math.floor(t / 60), s = Math.floor(t % 60); return `${m}:${String(s).padStart(2, '0')}`; };
  const chAt = (t) => { let k = 0; D.chapters.forEach((c, i) => { if (t >= c.start - 0.01) k = i; }); return k; };
  const esc = (s) => s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));

  v.src = 'out/' + encodeURIComponent(D.video);
  document.title = D.title; $('#title').textContent = D.title; $('#subtitle').textContent = D.subtitle || '';
  $('#sources').innerHTML = '출처: ' + (D.sources || []).map(([t, u]) => (u ? `<a href="${u}">${t}</a>` : t)).join(' · ');
  if (D.estimated) $('#estimated').hidden = false;
  scrub.max = D.total;

  D.chapters.forEach((c, i) => {
    const li = document.createElement('li'); const b = document.createElement('button');
    b.dataset.i = i;
    b.innerHTML = `<span class="n">${String(c.num).padStart(2, '0')}</span><span>${c.title}</span><span class="d">${fmt(c.start)}</span>`;
    b.addEventListener('click', () => go(i, true));
    li.appendChild(b); list.appendChild(li);
    if (i > 0) { const m = document.createElement('i'); m.style.left = `${(c.start / D.total) * 100}%`; $('#chmarks').appendChild(m); }
  });

  function renderNotes(i) {
    const c = D.chapters[i], n = N[c.scene] || {};
    const tags = (n.tags || []).map((t) => `<span class="tag ${t}">${{ paper: '원문', prev: '선행', follow: '후속', demo: '예시·데모' }[t]}</span>`).join('');
    notes.innerHTML = `<h3>${String(c.num).padStart(2, '0')}. ${c.title}</h3>${tags}
      <h4>핵심</h4><ul>${(n.points || []).map((p) => `<li>${p}</li>`).join('')}</ul>
      ${n.formula ? `<h4>수식</h4><div class="formula">${n.formula}</div>` : ''}
      ${n.source ? `<h4>원문 위치</h4><p class="source">${n.source}</p>` : ''}
      ${(n.quiz || []).map((q) => { const [a, b] = q.split(' → '); return `<details class="quiz"><summary>${a}</summary>${b || ''}</details>`; }).join('')}`;
  }
  function setCh(i) {
    if (i === st.ch) return;
    st.ch = i;
    list.querySelectorAll('button').forEach((b) => (+b.dataset.i === i ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current')));
    renderNotes(i);
    history.replaceState(null, '', `#ch=${D.chapters[i].num}`);
  }
  function go(i, play) {
    i = Math.max(0, Math.min(D.chapters.length - 1, i));
    v.currentTime = D.chapters[i].start + 0.01; setCh(i);
    if (play) v.play();
  }
  let lastCue = null;
  function update() {
    const t = v.currentTime;
    scrub.value = t; timeEl.textContent = `${fmt(t)} / ${fmt(D.total)}`;
    const i = chAt(t); setCh(i);
    if (st.loop) { const c = D.chapters[st.ch]; if (t >= c.end - 0.05) v.currentTime = c.start + 0.01; }
    const cue = D.cues.find((q) => t >= q.start && t < q.end) || null;
    if (cue !== lastCue) { lastCue = cue; sub.innerHTML = cue ? cue.text.split('\n').map((l) => `<span>${esc(l)}</span>`).join('\n') : ''; }
  }
  function tick() { update(); requestAnimationFrame(tick); }

  const playBtn = $('#play'), big = $('#bigplay');
  const syncPlay = () => { playBtn.textContent = v.paused ? '▶ 재생' : '❚❚ 정지'; big.classList.toggle('hide', !v.paused); };
  v.addEventListener('play', syncPlay); v.addEventListener('pause', syncPlay);
  const toggle = () => (v.paused ? v.play() : v.pause());
  playBtn.addEventListener('click', toggle); big.addEventListener('click', toggle); v.addEventListener('click', toggle);
  $('#prev').addEventListener('click', () => go(v.currentTime - D.chapters[st.ch].start > 2 ? st.ch : st.ch - 1, !v.paused));
  $('#next').addEventListener('click', () => go(st.ch + 1, !v.paused));
  $('#back').addEventListener('click', () => (v.currentTime = Math.max(0, v.currentTime - 5)));
  $('#fwd').addEventListener('click', () => (v.currentTime = Math.min(D.total, v.currentTime + 5)));
  scrub.addEventListener('input', () => { v.currentTime = +scrub.value; });
  const loopBtn = $('#loop'); loopBtn.addEventListener('click', () => { st.loop = !st.loop; loopBtn.setAttribute('aria-pressed', st.loop); });
  const ccBtn = $('#cc'); ccBtn.addEventListener('click', () => { st.cc = !st.cc; ccBtn.setAttribute('aria-pressed', st.cc); sub.classList.toggle('off', !st.cc); });
  $('#ccsize').addEventListener('change', (e) => sub.style.setProperty('--cc', e.target.value));
  const sp = $('#speed'); sp.addEventListener('change', () => { v.playbackRate = +sp.value; });
  $('#fs').addEventListener('click', () => { const box = $('.video-box'); document.fullscreenElement ? document.exitFullscreen() : box.requestFullscreen && box.requestFullscreen(); });
  window.addEventListener('keydown', (e) => {
    if (/INPUT|SELECT|SUMMARY/.test(e.target.tagName)) return;
    const speeds = [0.5, 0.75, 1, 1.25, 1.5, 2];
    if (e.code === 'Space') { e.preventDefault(); toggle(); }
    else if (e.key === 'ArrowRight') go(st.ch + 1, !v.paused);
    else if (e.key === 'ArrowLeft') go(st.ch - 1, !v.paused);
    else if (e.key === '.') v.currentTime = Math.min(D.total, v.currentTime + 5);
    else if (e.key === ',') v.currentTime = Math.max(0, v.currentTime - 5);
    else if (e.key === 'l' || e.key === 'L') loopBtn.click();
    else if (e.key === 'c' || e.key === 'C') ccBtn.click();
    else if (e.key === 'f' || e.key === 'F') $('#fs').click();
    else if ('-+='.includes(e.key)) { const k = speeds.indexOf(v.playbackRate); const n = speeds[Math.max(0, Math.min(speeds.length - 1, (k < 0 ? 2 : k) + (e.key === '-' ? -1 : 1)))]; v.playbackRate = n; sp.value = String(n); }
  });
  window.addEventListener('hashchange', () => { const m = location.hash.match(/ch=(\d+)/); if (m) go(D.chapters.findIndex((c) => c.num === +m[1]), !v.paused); });

  const m = location.hash.match(/ch=(\d+)/);
  setCh(0);
  v.addEventListener('loadedmetadata', () => { if (m) go(Math.max(0, D.chapters.findIndex((c) => c.num === +m[1])), false); }, { once: true });
  syncPlay(); tick();
  window.EXPLAINER = { state: () => ({ t: v.currentTime, paused: v.paused, ch: st.ch, loop: st.loop, cc: st.cc, rate: v.playbackRate, cue: lastCue && lastCue.text }), go };
})();
