/* Weekly Parashah side panel. Loads each Parashah's material once from /parashah/<name>/. */
(() => {
  'use strict';
  const root = document.documentElement;

  // Standalone Parashah page: only the toolbar buttons need wiring.
  if (!document.querySelector('.pa')) { if (document.querySelector('.pa-standalone')) wire(document); return; }

  const panel = document.querySelector('.pa');
  const STATE = (location.pathname.split('/')[1] || 'site') + '.parashah-aids';  // Shiurim and Zohar share one origin
  const read = () => { try { return JSON.parse(localStorage.getItem(STATE)) || {}; } catch (_) { return {}; } };
  const write = () => { try { localStorage.setItem(STATE, JSON.stringify(state)); } catch (_) { /* optional */ } };
  const state = Object.assign({ open: false, pinned: false, tab: null }, read());
  const slugs = panel.dataset.pa.split(' ');
  const tabs = [...panel.querySelectorAll('.pa-tab')];
  const wide = () => matchMedia('(min-width:1101px)').matches;
  const loaded = new Map();
  let slug = slugs[0], tab = state.tab, returnFocus = null;

  root.classList.add('pa-ready');
  panel.setAttribute('role', 'complementary');
  panel.querySelectorAll('[data-pa-pin],[data-pa-close]').forEach(b => { b.hidden = false; });

  const launcher = document.createElement('button');
  launcher.type = 'button'; launcher.className = 'pa-launcher';
  launcher.title = `${panel.dataset.labelEn} · ${panel.dataset.labelHe}  (p)`;
  for (const [lang, text] of [['en', panel.dataset.labelEn], ['he', panel.dataset.labelHe]]) {
    const s = document.createElement('span'); s.className = 'l-' + lang; s.lang = lang; s.dir = lang === 'he' ? 'rtl' : 'ltr'; s.textContent = text; launcher.append(s);
  }
  document.body.append(launcher);

  // The open panel covers the page's language switch, so it carries its own copy.
  const languages = document.querySelector('.language-controls');
  if (languages) {
    const copy = languages.cloneNode(true);
    copy.classList.replace('language-controls', 'pa-lang');
    copy.querySelectorAll('[data-mode-set]').forEach(b => b.addEventListener('click', () =>
      languages.querySelector(`[data-mode-set="${b.dataset.modeSet}"]`)?.click()));
    panel.querySelector('.pa-controls').prepend(copy);
  }

  function load(name) {
    if (loaded.has(name)) return loaded.get(name);
    const src = panel.querySelector(`.pa-pane[data-slug="${name}"]`).dataset.src;
    const job = fetch(src, { credentials: 'same-origin' }).then(r => { if (!r.ok) throw new Error(r.status); return r.text(); }).then(text => {
      const doc = new DOMParser().parseFromString(text, 'text/html');
      panel.querySelectorAll(`.pa-pane[data-slug="${name}"]`).forEach(pane => {
        const source = doc.querySelector(`.pa-pane[data-pane="${pane.dataset.pane}"]`);
        if (!source) return;
        source.querySelector('.pa-pane-title')?.remove();
        pane.replaceChildren(...[...source.childNodes].map(n => document.importNode(n, true)));
        wire(pane);
      });
    }).catch(() => { loaded.delete(name); });
    loaded.set(name, job);
    return job;
  }
  function show() {
    panel.querySelectorAll('.pa-pane').forEach(p => { p.hidden = !(p.dataset.slug === slug && p.dataset.pane === tab); });
    tabs.forEach(t => t.setAttribute('aria-selected', String(t.dataset.paTab === tab)));
    panel.querySelectorAll('[data-pa-slug]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.paSlug === slug)));
    if (root.classList.contains('pa-is-open')) load(slug).then(showOpenBenIshChai);
  }
  function select(next, remember) { tab = next; if (remember) { state.tab = next; write(); } show(); panel.querySelector('.pa-body').scrollTop = 0; }
  function applyPin() {
    root.classList.toggle('pa-pinned', state.pinned && state.open && wide());
    panel.querySelector('[data-pa-pin]').setAttribute('aria-pressed', String(state.pinned));
  }
  function open(focus = true) {
    if (!state.open) returnFocus = document.activeElement;
    state.open = true; write();
    root.classList.add('pa-is-open'); panel.removeAttribute('aria-hidden');
    applyPin(); show();
    if (focus && !(state.pinned && wide())) panel.querySelector('.pa-tab[aria-selected=true]')?.focus({ preventScroll: true });
  }
  function close() {
    state.open = false; write();
    root.classList.remove('pa-is-open', 'pa-pinned'); panel.setAttribute('aria-hidden', 'true');
    (returnFocus && document.contains(returnFocus) ? returnFocus : launcher).focus({ preventScroll: true });
  }

  launcher.addEventListener('click', () => open());
  document.querySelectorAll('[data-pa-open]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); root.classList.contains('pa-is-open') ? close() : open(); }));
  panel.querySelector('[data-pa-close]').addEventListener('click', close);
  panel.querySelector('[data-pa-pin]').addEventListener('click', () => { state.pinned = !state.pinned; write(); applyPin(); });
  tabs.forEach((t, i) => {
    t.addEventListener('click', e => { e.preventDefault(); select(t.dataset.paTab, true); });
    t.addEventListener('keydown', e => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!step) return;
      const next = tabs[(i + step + tabs.length) % tabs.length]; next.focus(); select(next.dataset.paTab, true);
    });
  });
  panel.querySelectorAll('[data-pa-slug]').forEach(b => b.addEventListener('click', () => { slug = b.dataset.paSlug; show(); }));
  document.querySelectorAll('.contents a.pa-toc').forEach(a => a.addEventListener('click', e => { e.preventDefault(); select(a.dataset.paTab, true); open(false); }));
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && root.classList.contains('pa-is-open') && !(state.pinned && wide())) { close(); return; }
    if (e.key !== 'p' || e.ctrlKey || e.metaKey || e.altKey) return;
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable) return;
    root.classList.contains('pa-is-open') ? close() : open();
  });
  addEventListener('resize', applyPin);

  if (!tabs.some(t => t.dataset.paTab === tab)) tab = tabs[0].dataset.paTab;
  show();
  if (location.hash.startsWith('#pa-') || location.hash === '#parashah-aids') { const t = location.hash.slice(4); if (tabs.some(x => x.dataset.paTab === t)) tab = t; open(false); }
  else if (state.open && state.pinned && wide()) open(false);
  else { state.open = false; panel.setAttribute('aria-hidden', 'true'); }

  // Buttons inside loaded material: open all Rashi, Aramaic on/off.
  function wire(scope) {
    scope.querySelectorAll('[data-pa-rashi]').forEach(b => {
      b.hidden = false;
      b.addEventListener('click', () => {
        const all = [...b.closest('.pa-pane, main').querySelectorAll('.pa-rashi')];
        const openAll = !all.every(d => d.open); all.forEach(d => { d.open = openAll; });
      });
    });
    scope.querySelectorAll('[data-pa-aramaic]').forEach(b => {
      b.hidden = false;
      const pane = b.closest('.pa-pane');
      b.addEventListener('click', () => { const off = !pane.classList.toggle('pa-no-ar'); b.setAttribute('aria-pressed', String(off)); });
    });
    scope.querySelectorAll('[data-pa-bih]').forEach(details => {
      details.addEventListener('toggle', () => { if (details.open) loadBenIshChai(details); });
    });
    showOpenBenIshChai();
  }

  function showOpenBenIshChai() {
    document.querySelectorAll('.pa-pane:not([hidden]) [data-pa-bih][open]').forEach(loadBenIshChai);
  }

  function loadBenIshChai(details) {
    if (details.dataset.bihState) return;
    const source = details.dataset.paBih;
    const output = details.querySelector('.pa-bih-text');
    const pane = details.closest('.pa-pane');
    details.dataset.bihState = 'loading';
    output.setAttribute('aria-busy', 'true');
    fetch(source, { credentials: 'same-origin' }).then(response => {
      if (!response.ok) throw new Error(response.status);
      return response.text();
    }).then(text => {
      const doc = new DOMParser().parseFromString(text, 'text/html');
      const section = doc.querySelector('.bih-chapter-text');
      if (!section) throw new Error('Missing reading text');
      const key = source.split('/').filter(Boolean).slice(-2).join('-');
      section.querySelectorAll('.bih-segment[id]').forEach(segment => {
        const id = `pa-bih-${pane.dataset.slug}-${key}-${segment.id}`;
        segment.id = id;
        segment.querySelector('.bih-anchor').setAttribute('href', `#${id}`);
      });
      output.replaceChildren(...[...section.childNodes].map(n => document.importNode(n, true)));
      details.dataset.bihState = 'ready';
    }).catch(() => {
      delete details.dataset.bihState;
    }).finally(() => output.removeAttribute('aria-busy'));
  }
})();
