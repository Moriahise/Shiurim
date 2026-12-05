/* Lehrhaus · guided learning of the weekly Parashah.
   Opens over the page and leaves everything beneath it untouched. It reads the Parashah
   page and its commentaries page (the same pages the study aids use) and lets a teacher
   lead through verse, Rashi, the Mefarshim and Rav Hirsch, with read-aloud, choices and notes.
   Wording varies by a seeded random choice: similar each time, never quite the same. */
(() => {
  'use strict';
  const starts = [...document.querySelectorAll('[data-lh-start]')];
  const V = window.LEHRHAUS_VOICES;
  if (!starts.length || !V || !window.fetch || !window.DOMParser) return;

  const root = document.documentElement;
  const KEY = 'shiurim.lehrhaus';
  const BACKUP = 'shiurim.lehrhaus';
  const MAX_NOTE = 4000;
  const isRecord = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  let temporaryState = null;
  const load = () => {
    if (temporaryState) return temporaryState;
    try { const data = JSON.parse(localStorage.getItem(KEY)); return isRecord(data) ? data : {}; }
    catch (_) { return {}; }
  };
  function save(data, { restore = false } = {}) {
    try {
      localStorage.setItem(KEY, JSON.stringify(data));
      temporaryState = null;
      return true;
    } catch (_) {
      if (!restore) temporaryState = data;
      return false;
    }
  }
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const bi = (en, he) => `<span class="l-en" lang="en" dir="ltr">${en}</span><span class="l-he" lang="he" dir="rtl">${he}</span>`;
  const T = (en, he) => ({ en, he: he === undefined ? en : he });
  const mode = () => root.dataset.mode || 'en';

  // ------------------------------------------------------------------ numbers and names
  const GEM = [[400, 'ת'], [300, 'ש'], [200, 'ר'], [100, 'ק'], [90, 'צ'], [80, 'פ'], [70, 'ע'], [60, 'ס'], [50, 'נ'], [40, 'מ'], [30, 'ל'], [20, 'כ'], [10, 'י'], [9, 'ט'], [8, 'ח'], [7, 'ז'], [6, 'ו'], [5, 'ה'], [4, 'ד'], [3, 'ג'], [2, 'ב'], [1, 'א']];
  function gem(n) {
    let out = '';
    for (const [value, letter] of GEM) while (n >= value) {
      if (n === 15) { out += 'טו'; n = 0; break; }
      if (n === 16) { out += 'טז'; n = 0; break; }
      out += letter; n -= value;
    }
    return out;
  }
  const ref = (c, v) => T(`${c}:${v}`, `${gem(c)}:${gem(v)}`);
  const ORD_EN = ['', 'first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh'];
  const ORD_HE = ['', 'ראשונה', 'שנייה', 'שלישית', 'רביעית', 'חמישית', 'שישית', 'שביעית'];
  const DAYS = [['Sunday', 'יום ראשון'], ['Monday', 'יום שני'], ['Tuesday', 'יום שלישי'], ['Wednesday', 'יום רביעי'], ['Thursday', 'יום חמישי'], ['Friday', 'יום שישי'], ['Shabbat', 'שבת']];
  const MARKS = { torah: 'תורה', rashi: 'רש״י', ramban: 'רמב״ן', abarbanel: 'אבר׳', 'ibn-ezra': 'ראב״ע', 'or-hachaim': 'אוה״ח', 'rabbenu-bachya': 'רב״ח', sforno: 'ספורנו', hirsch: 'רש״ר', you: '·' };
  const MENTIONS = { rashi: [/רש"י|רש״י|רשי ז"ל/, /\bRashi\b/], ramban: [/רמב"ן|רמב״ן|הרמב"ן/, /\bRamban\b|Nachmanides/], 'ibn-ezra': [/אבן עזרא|ראב"ע|ראב״ע/, /Ibn Ezra/], abarbanel: [/אברבנאל/, /Abarbanel/], sforno: [/ספורנו/, /Sforno/] };

  // ------------------------------------------------------------------ seeded variation
  function mulberry(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function hash(text) { let h = 2166136261; for (const ch of text) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }

  // ------------------------------------------------------------------ Hebrew text helpers
  const strip = s => s.replace(/־/g, ' ').replace(/[֑-ׇ]/g, '');
  const FINALS = { 'ך': 'כ', 'ם': 'מ', 'ן': 'נ', 'ף': 'פ', 'ץ': 'צ' };
  const skeleton = w => strip(w).replace(/[^א-ת]/g, '').replace(/[ךםןףץ]/g, c => FINALS[c]).replace(/(?!^)[וי]/g, '');
  const enWord = w => w.toLowerCase().replace(/[^a-z']/g, '');
  const SKIP = new Set(['וגו', 'וכו', 'כו', 'וגומר', 'גו', 'etc']);
  function textOf(html) {
    const box = document.createElement('div');
    box.innerHTML = html;
    box.querySelectorAll('small, sup, .pa-verse-credit').forEach(n => n.remove());
    return box.textContent.replace(/\s+/g, ' ').trim();
  }
  function lemmaOf(html) {
    if (!html) return '';
    const box = document.createElement('div');
    box.innerHTML = html;
    const b = box.querySelector('b, strong');
    return b ? b.textContent.replace(/[.:,;]+\s*$/, '').trim() : '';
  }
  function findRun(tokens, lemma, he) {
    const words = lemma.split(/[\s־]+/).map(w => he ? skeleton(w) : enWord(w)).filter(w => w && !SKIP.has(w)).slice(0, 4);
    if (!words.length) return null;
    const norm = tokens.map(t => he ? skeleton(t) : enWord(t));
    const same = (a, b) => a === b || (he && a.length > 1 && b.length > 1 && (a.slice(1) === b || b.slice(1) === a));
    for (let need = words.length; need >= 1; need--) {
      for (let i = 0; i + need <= norm.length; i++) {
        let ok = true;
        for (let j = 0; j < need; j++) if (!same(norm[i + j], words[j])) { ok = false; break; }
        if (ok) return [i, i + need - 1];
      }
      if (need <= Math.min(2, words.length - 1)) break;
    }
    return null;
  }

  // ------------------------------------------------------------------ reading the pages
  async function fetchDoc(url) {
    const response = await fetch(url, { credentials: 'same-origin' });
    if (!response.ok) throw new Error(`${response.status} ${url}`);
    return new DOMParser().parseFromString(await response.text(), 'text/html');
  }
  function pairs(container) {
    return [...container.querySelectorAll(':scope > .pa-rc')].map(rc => ({
      he: [...rc.querySelectorAll('p.l-he, p.pa-he-only')].map(p => p.innerHTML),
      en: [...rc.querySelectorAll('p.l-en')].map(p => p.innerHTML)
    })).filter(seg => seg.he.length || seg.en.length);
  }
  async function readLesson(src) {
    const base = new URL(src, location.href);
    const doc = await fetchDoc(base);
    const meta = JSON.parse(doc.getElementById('lh-data').textContent);
    const voices = { rashi: { key: 'rashi', en: 'Rashi', he: 'רש״י' } };
    const verses = [...doc.querySelectorAll('.pa-pane[data-pane="chumash"] .pa-verse')].map(node => {
      const [, c, v] = node.id.match(/-v-(\d+)-(\d+)$/);
      const vt = node.querySelector('.pa-vt');
      const rashi = vt.querySelector(':scope > details.pa-rashi');
      return { c: +c, v: +v, he: textOf(vt.querySelector(':scope > p.l-he')?.innerHTML || ''), en: textOf(vt.querySelector(':scope > p.l-en')?.innerHTML || ''),
        voices: rashi ? { rashi: { segs: pairs(rashi) } } : {} };
    });
    const at = new Map(verses.map((x, i) => [`${x.c}:${x.v}`, i]));
    doc.querySelectorAll('.pa-hirsch-verse').forEach(node => {
      const match = node.id.match(/hirsch-(\d+)-(\d+)$/);
      const i = match && at.get(`${match[1]}:${match[2]}`);
      if (i === undefined || i === null) return;
      const translation = node.querySelector(':scope > div > p')?.textContent.trim();
      const comment = node.querySelector('details.pa-hirsch-comment');
      const paragraphs = comment ? [...comment.querySelectorAll('.pa-rc > p:not(.pa-verse-credit)')].map(p => p.innerHTML) : [];
      if (translation) verses[i].hirsch = { de: translation, comment: paragraphs };
    });
    if (meta.mefarshim) {
      const mdoc = await fetchDoc(new URL('mefarshim/', base));
      mdoc.querySelectorAll('.pa-mef-tools [data-pa-mef]').forEach(button => {
        const key = button.dataset.paMef;
        if (key !== 'all') voices[key] = { key, en: button.querySelector('.l-en').textContent, he: button.querySelector('.l-he').textContent };
      });
      mdoc.querySelectorAll('.pa-pane[data-pane="commentaries"] .pa-verse').forEach(node => {
        const match = node.id.match(/-m-(\d+)-(\d+)$/);
        const i = match && at.get(`${match[1]}:${match[2]}`);
        if (i === undefined || i === null) return;
        node.querySelectorAll('details.pa-mef').forEach(details => {
          const segs = pairs(details);
          if (segs.length) verses[i].voices[details.dataset.mef] = { segs, credit: details.querySelector('.pa-verse-credit')?.innerHTML || '' };
        });
      });
    }
    return { ...meta, base, verses, voices };
  }

  // ------------------------------------------------------------------ the dialog
  const dlg = document.createElement('div');
  dlg.className = 'lh';
  dlg.hidden = true;
  dlg.setAttribute('role', 'dialog');
  dlg.setAttribute('aria-modal', 'true');
  dlg.setAttribute('aria-labelledby', 'lh-title');
  dlg.innerHTML = `<div class="lh-frame">
    <header class="lh-head">
      <div class="lh-heading"><p class="eyebrow">${bi('Beit Midrash · guided learning', 'בית המדרש · לימוד מודרך')}</p><h2 id="lh-title"></h2><p class="lh-sub" data-lh-sub></p></div>
      <div class="lh-ctl">
        <div class="lh-lang" role="group" aria-label="Language · שפה"><button type="button" data-lh-mode="en">EN</button><button type="button" data-lh-mode="he" lang="he">עב</button><button type="button" data-lh-mode="parallel">EN | עב</button></div>
        <button type="button" class="lh-toggle" data-lh-speak aria-pressed="true" title="Read aloud · הקראה">${bi('Read aloud', 'הקראה')}</button>
        <label class="lh-rate">${bi('Speed', 'מהירות')} <select data-lh-rate><option value="0.8">0.8×</option><option value="0.9">0.9×</option><option value="1" selected>1×</option><option value="1.15">1.15×</option><option value="1.3">1.3×</option></select></label>
        <button type="button" class="lh-toggle" data-lh-auto aria-pressed="false" title="Continue automatically · המשך אוטומטי">${bi('Auto', 'אוטומטי')}</button>
        <button type="button" class="lh-x" data-lh-close aria-label="Close · סגירה">×</button>
      </div>
      <div class="lh-progress" aria-hidden="true"><span></span></div>
    </header>
    <details class="lh-backup" data-lh-backup>
      <summary>${bi('Learning backup', 'גיבוי הלימוד')}</summary>
      <div class="lh-backup-controls">
        <button type="button" data-lh-export>${bi('Save learning state (JSON)', 'שמירת מצב הלימוד (JSON)')}</button>
        <button type="button" data-lh-import>${bi('Load learning state (JSON)', 'טעינת מצב הלימוד (JSON)')}</button>
        <input type="file" accept=".json,application/json" data-lh-file hidden>
      </div>
      <p class="lh-backup-status" data-lh-backup-status role="status"></p>
    </details>
    <div class="lh-setup" data-lh-setup></div>
    <div class="lh-log" data-lh-log aria-live="polite" hidden></div>
    <footer class="lh-bar" data-lh-bar hidden>
      <div class="lh-actions" data-lh-actions></div>
      <div class="lh-tools">
        <label class="lh-jump">${bi('Verse', 'פסוק')} <select data-lh-jump></select></label>
        <button type="button" data-lh-repeat>${bi('Repeat', 'שוב')}</button>
        <button type="button" data-lh-note>${bi('Note / question', 'הערה / שאלה')}</button>
      </div>
      <form class="lh-note" data-lh-noteform hidden>
        <label for="lh-note-text">${bi('Write a note or ask about the verse and its commentaries.', 'כתבו הערה או שאלה על הפסוק ופירושיו.')}</label>
        <textarea id="lh-note-text" rows="2" dir="auto" maxlength="${MAX_NOTE}" required></textarea>
        <div class="lh-note-buttons">
          <button type="submit" value="question">${bi('Ask the teacher', 'לשאול את המורה')}</button>
          <button type="submit" value="note">${bi('Save note', 'לשמור הערה')}</button>
          <button type="button" data-lh-note-cancel>${bi('Cancel', 'ביטול')}</button>
        </div>
      </form>
    </footer>
  </div>`;
  document.body.appendChild(dlg);
  const $ = selector => dlg.querySelector(selector);
  const log = $('[data-lh-log]');
  const actions = $('[data-lh-actions]');

  // ------------------------------------------------------------------ language
  function syncMode() {
    const m = mode();
    dlg.querySelectorAll('[data-lh-mode]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.lhMode === m)));
    dlg.dir = m === 'he' ? 'rtl' : 'ltr';
  }
  new MutationObserver(syncMode).observe(root, { attributes: true, attributeFilter: ['data-mode'] });
  function setMode(next) {
    const site = [...document.querySelectorAll(`[data-mode-set="${next}"]`)].find(x => !dlg.contains(x));
    if (site) site.click();
    else { root.dataset.mode = next; try { localStorage.setItem('shiurim.readingMode', next); } catch (_) { /* optional */ } }
  }
  dlg.querySelectorAll('[data-lh-mode]').forEach(b => b.addEventListener('click', () => setMode(b.dataset.lhMode)));
  syncMode();

  // ------------------------------------------------------------------ read aloud
  const synth = window.speechSynthesis;
  let voiceList = [];
  const refreshVoices = () => { voiceList = synth ? synth.getVoices() : []; };
  if (synth) { refreshVoices(); synth.addEventListener?.('voiceschanged', refreshVoices); }
  const PREFIX = { he: ['he', 'iw'], en: ['en'], de: ['de'] };
  function voiceFor(lang) {
    const fits = v => PREFIX[lang].some(p => v.lang.toLowerCase().startsWith(p));
    return voiceList.find(v => fits(v) && v.localService) || voiceList.find(fits) || null;
  }
  function speakable(text, lang) {
    let t = text.replace(/\[|\]|\(|\)/g, ' ');
    if (lang === 'he') {
      t = strip(t).replace(/ה['׳]/g, 'השם').replace(/יהוה/g, 'השם').replace(/(^|[\s־])(ו?)אלהים/g, '$1$2אלוקים').replace(/(^|\s)(ו?)אלהי/g, '$1$2אלוקי');
    }
    return t.replace(/\s+/g, ' ').trim();
  }
  function chunks(text) {
    const out = [];
    for (const sentence of text.split(/(?<=[.!?:;׃])\s+/)) {
      let rest = sentence;
      while (rest.length > 220) {
        const comma = rest.lastIndexOf(',', 220);
        const space = rest.lastIndexOf(' ', 220);
        const cut = comma > 60 ? comma + 1 : space > 0 ? space : 220;
        out.push(rest.slice(0, cut));
        rest = rest.slice(cut);
      }
      if (rest.trim()) out.push(rest);
    }
    return out;
  }
  let speechToken = 0;
  let warnedHebrew = false;
  function stopSpeech() { speechToken++; if (synth) synth.cancel(); }
  function speak(parts) {
    stopSpeech();
    if (!S || !S.settings.speak || !synth) return Promise.resolve(false);
    const token = speechToken;
    const queue = [];
    for (const part of parts) {
      if (!part.text) continue;
      const voice = voiceFor(part.lang);
      if (!voice) {
        if (part.lang === 'he' && !warnedHebrew) {
          warnedHebrew = true;
          setTimeout(() => { if (S && token === speechToken) guide('noHebrewVoice', {}, { silent: true }); }, 0);
        }
        continue;
      }
      for (const piece of chunks(speakable(part.text, part.lang))) queue.push({ piece, voice });
    }
    return new Promise(resolve => {
      let i = 0;
      const step = () => {
        if (token !== speechToken) return resolve(false);
        if (i >= queue.length) return resolve(true);
        const { piece, voice } = queue[i++];
        const u = new SpeechSynthesisUtterance(piece);
        u.voice = voice; u.lang = voice.lang; u.rate = S.settings.rate;
        u.onend = step; u.onerror = step;
        synth.speak(u);
      };
      setTimeout(step, 60);   // some engines drop an utterance queued right after cancel()
    });
  }
  // What to read for a two-language text in the current mode.
  function readParts(en, he, { guideLine = false } = {}) {
    const m = mode();
    if (m === 'he') return [{ lang: 'he', text: he || en }];
    if (m === 'en') return en ? [{ lang: 'en', text: en }] : [{ lang: 'he', text: he }];
    return guideLine ? [{ lang: 'en', text: en }] : [{ lang: 'he', text: he }, { lang: 'en', text: en }];
  }

  // ------------------------------------------------------------------ session state
  let S = null;
  const settingsDefaults = { role: 'rav', speak: !!synth, rate: 1, auto: false, hirsch: true };

  function line(key, vars) {
    const bank = V.lines[key] || {};
    const own = bank[S.role] || [];
    const shared = bank.all || [];
    const pool = own.map(x => [x, 2]).concat(shared.map(x => [x, 1]));
    if (!pool.length) return T('');
    const recent = S.recent[key] || [];
    let candidates = pool.filter(([x]) => !recent.includes(x[0]));
    if (!candidates.length) candidates = pool;
    const total = candidates.reduce((sum, [, w]) => sum + w, 0);
    let r = S.rng() * total;
    let chosen = candidates[0][0];
    for (const [x, w] of candidates) { r -= w; if (r <= 0) { chosen = x; break; } }
    S.recent[key] = [chosen[0], ...recent].slice(0, Math.max(1, pool.length - 1));
    const fill = (template, lang) => template.replace(/\{(\w+)\}/g, (_, k) => {
      const value = vars[k];
      if (value === undefined || value === null) return '';
      return typeof value === 'object' ? value[lang] : String(value);
    });
    return T(fill(chosen[0], 'en'), fill(chosen[1], 'he'));
  }
  const nameOf = key => key === 'hirsch' ? T('Rav Hirsch', 'רש״ר הירש') : T(S.L.voices[key]?.en || key, S.L.voices[key]?.he || key);
  function listNames(keys) {
    const names = keys.map(nameOf);
    const join = (lang, and) => names.length < 2 ? (names[0]?.[lang] || '') : names.slice(0, -1).map(n => n[lang]).join(', ') + and + names[names.length - 1][lang];
    return T(join('en', ' and '), join('he', ' ו'));
  }

  // ------------------------------------------------------------------ messages
  function message(kind, who, body, { voiceKey = kind, mark } = {}) {
    log.querySelector('.lh-msg.is-active')?.classList.remove('is-active');
    const node = document.createElement('div');
    node.className = `lh-msg lh-${kind} is-active`;
    node.dataset.voice = voiceKey;
    node.innerHTML = `<div class="lh-av" aria-hidden="true">${esc(mark || MARKS[voiceKey] || '')}</div><div class="lh-bub">${who ? `<p class="lh-who">${who}</p>` : ''}<div class="lh-txt">${body}</div></div>`;
    log.appendChild(node);
    requestAnimationFrame(() => node.scrollIntoView({ block: 'nearest', behavior: 'smooth' }));
    return node;
  }
  // say(): the guide's line on screen; returns what is to be read aloud, so a following text can join it.
  function say(key, vars = {}) {
    const text = line(key, vars);
    const role = V.roles[S.role];
    message('guide', bi(esc(role.en), esc(role.he)), `<p>${bi(esc(text.en), esc(text.he))}</p>`, { voiceKey: 'guide', mark: role.mark });
    return readParts(text.en, text.he, { guideLine: true });
  }
  function guide(key, vars = {}, { silent = false } = {}) {
    const parts = say(key, vars);
    return silent ? Promise.resolve() : speak(parts);
  }
  function learner(text) {
    message('you', bi('You', 'אתם'), `<p>${bi(esc(text.en), esc(text.he))}</p>`, { voiceKey: 'you' });
  }

  // ------------------------------------------------------------------ verse and voices
  const SPLIT = /(\s+|־)/;
  function tokens(text, cls) {
    return text.split(SPLIT).map((part, i) => /^\s+$|^־$/.test(part) || !part ? esc(part) : `<span class="lh-w ${cls}" role="button" tabindex="0" data-i="${i}">${esc(part)}</span>`).join('');
  }
  function verseTokens(v) {
    if (!v.tok) {
      const words = text => text.split(SPLIT).filter((_, k) => k % 2 === 0);
      v.tok = { he: words(v.he), en: words(v.en) };
      v.ranges = {};
      for (const [key, voice] of Object.entries(v.voices)) {
        v.ranges[key] = voice.segs.map(seg => ({ he: findRun(v.tok.he, lemmaOf(seg.he[0]), true), en: findRun(v.tok.en, lemmaOf(seg.en[0]), false) }));
      }
    }
    return v.tok;
  }
  function showVerse(i, lead = []) {
    const v = S.L.verses[i];
    verseTokens(v);
    const keys = Object.keys(v.voices).concat(v.hirsch && S.settings.hirsch ? ['hirsch'] : []);
    const chips = keys.map(k => `<button type="button" class="lh-chip" data-lh-voice="${k}" data-lh-verse="${i}">${bi(esc(nameOf(k).en), esc(nameOf(k).he))}</button>`).join('');
    const node = message('torah', bi(`Torah · ${esc(S.L.en)} ${v.c}:${v.v}`, `תורה · ${esc(S.L.he)} ${gem(v.c)}:${gem(v.v)}`),
      `<p class="l-he lh-verse-he" lang="he" dir="rtl" data-lh-lang="he">${tokens(v.he, '')}</p><p class="l-en lh-verse-en" lang="en" dir="ltr" data-lh-lang="en">${tokens(v.en, '')}</p>`
      + (chips ? `<div class="lh-chips" aria-label="Voices on this verse · הקולות על הפסוק">${chips}</div>` : ''), { voiceKey: 'torah' });
    node.dataset.verse = i;
    S.verseNode.set(i, node);
    return speak([...lead, ...readParts(v.en, v.he)]);
  }
  function highlight(i, key, segIndex) {
    const node = S.verseNode.get(i);
    if (!node) return;
    node.querySelectorAll('.lh-hl').forEach(w => w.classList.remove('lh-hl'));
    const range = S.L.verses[i].ranges?.[key]?.[segIndex];
    if (!range) return;
    for (const lang of ['he', 'en']) {
      const r = range[lang];
      if (!r) continue;
      const words = node.querySelectorAll(`[data-lh-lang="${lang}"] .lh-w`);
      const byIndex = new Map([...words].map(w => [Math.floor(+w.dataset.i / 2), w]));
      for (let k = r[0]; k <= r[1]; k++) byIndex.get(k)?.classList.add('lh-hl');
    }
  }
  function segHtml(seg) {
    const he = seg.he.map(h => `<p class="l-he" lang="he" dir="rtl">${h}</p>`).join('');
    if (!seg.en.length) return `<p class="l-en lh-he-note" lang="en" dir="ltr">Hebrew only · no English translation on Sefaria</p>` + seg.he.map(h => `<p class="lh-he-only" lang="he" dir="rtl">${h}</p>`).join('');
    return he + seg.en.map(e => `<p class="l-en" lang="en" dir="ltr">${e}</p>`).join('');
  }
  function segSpeech(seg) { return readParts(seg.en.map(textOf).join(' '), seg.he.map(textOf).join(' ')); }
  function lemmaVars(i, key, segIndex = 0) {
    const seg = S.L.verses[i].voices[key]?.segs[segIndex];
    if (!seg) return null;
    const he = lemmaOf(seg.he[0]); const en = lemmaOf(seg.en[0]);
    if (!he && !en) return null;
    return T(en || strip(he), strip(he || en));
  }
  function heard(i, key) {
    S.heard[i] = S.heard[i] || new Set();
    S.heard[i].add(key);
    S.count[key] = (S.count[key] || 0) + 1;
    S.last[key] = S.step;
    S.verseNode.get(i)?.querySelector(`[data-lh-voice="${key}"]`)?.classList.add('is-heard');
  }
  function sayVoice(i, key, lead = []) {
    const v = S.L.verses[i];
    if (key === 'hirsch') {
      heard(i, 'hirsch');
      const h = v.hirsch;
      const body = `<p lang="de" dir="ltr" class="lh-de">${esc(h.de)}</p>` + h.comment.slice(0, 2).map(p => `<p lang="de" dir="ltr" class="lh-de lh-de-comment">${p}</p>`).join('');
      message('voice', 'Samson Raphael Hirsch · <span lang="de">Der Pentateuch</span>', body, { voiceKey: 'hirsch' });
      return speak([...lead, { lang: 'de', text: [h.de, ...h.comment.slice(0, 2).map(textOf)].join(' ') }]);
    }
    const voice = v.voices[key];
    heard(i, key);
    const segs = voice.segs;
    const node = message('voice', bi(esc(nameOf(key).en), esc(nameOf(key).he)), `<div class="lh-seg">${segHtml(segs[0])}</div>`, { voiceKey: key });
    highlight(i, key, 0);
    let shown = 1;
    const more = () => {
      if (shown >= segs.length) return;
      const footer = node.querySelector('.lh-more');
      footer.insertAdjacentHTML('beforebegin', `<div class="lh-seg">${segHtml(segs[shown])}</div>`);
      highlight(i, key, shown);
      speak(segSpeech(segs[shown]));
      shown++;
      if (shown >= segs.length) footer.remove();
      else footer.querySelector('button').innerHTML = bi(`Read on (${segs.length - shown})`, `להמשך (${segs.length - shown})`);
    };
    const txt = node.querySelector('.lh-txt');
    if (segs.length > 1) {
      txt.insertAdjacentHTML('beforeend', `<p class="lh-more"><button type="button">${bi(`Read on (${segs.length - 1})`, `להמשך (${segs.length - 1})`)}</button></p>`);
      txt.querySelector('.lh-more button').addEventListener('click', more);
    }
    if (voice.credit) txt.insertAdjacentHTML('beforeend', `<p class="lh-credit">${voice.credit}</p>`);
    txt.querySelectorAll('a').forEach(a => { a.target = '_blank'; a.rel = 'noopener'; });
    return speak([...lead, ...segSpeech(segs[0])]);
  }
  function mentions(i, key, others) {
    const seg = S.L.verses[i].voices[key]?.segs[0];
    if (!seg) return null;
    const text = strip(seg.he.join(' ')) + ' ' + seg.en.map(textOf).join(' ');
    return others.find(o => o !== key && MENTIONS[o] && MENTIONS[o].some(rx => rx.test(text))) || null;
  }

  // ------------------------------------------------------------------ the script of a verse
  function depth() {
    const base = { aliyah: 2, chapter: 1, all: 1 }[S.unit.type] ?? 1;
    return Math.max(0, Math.min(4, base + V.roles[S.role].depth));
  }
  function rank(i, shown) {
    const v = S.L.verses[i];
    const prefer = V.roles[S.role].prefer;
    return Object.keys(v.voices).filter(k => k !== 'rashi' && !shown.includes(k)).map(k => {
      const hasEnglish = v.voices[k].segs.some(s => s.en.length);
      let score = (prefer[k] || 0) + S.rng() * 1.6;
      if (mentions(i, k, shown)) score += 3;
      score += Math.min(2, (S.step - (S.last[k] ?? -20)) / 12);
      if (mode() === 'en') score += hasEnglish ? 1 : -1.2;
      if (k === 'abarbanel' && S.unit.type === 'all') score -= 1;
      return [k, score];
    }).sort((a, b) => b[1] - a[1]).map(([k]) => k);
  }
  function planVerse(pos, intro = null) {
    const i = S.unit.verses[pos];
    const v = S.L.verses[i];
    const role = V.roles[S.role];
    const beats = [];
    const previous = pos > 0 ? S.L.verses[S.unit.verses[pos - 1]] : null;
    beats.push(() => { S.pos = pos; progress(); remember(); return 'skip'; });
    const newChapter = (!previous || previous.c !== v.c) && (pos > 0 || v.v === 1);
    beats.push(() => {
      const lead = intro ? intro() : [];
      if (newChapter) lead.push(...say('chapter', { chapter: T(String(v.c), gem(v.c)) }));
      return showVerse(i, [...lead, ...say(pos === 0 ? 'verseFirst' : 'verse', { ref: ref(v.c, v.v) })]);
    });
    const shown = [];
    if (v.voices.rashi) {
      const lemma = lemmaVars(i, 'rashi');
      shown.push('rashi');
      if (lemma && role.questionFirst && S.rng() < role.ask) {
        beats.push(() => choice('rashiAsk', { lemma }, [
          { label: T('Show me Rashi', 'הראו לי את רש״י'), run: () => [() => sayVoice(i, 'rashi')] },
          { label: T('I have an answer', 'יש לי תשובה'), run: () => [() => openNote(true), () => sayVoice(i, 'rashi')] }]));
      } else {
        beats.push(() => sayVoice(i, 'rashi', lemma ? say('rashi', { lemma }) : say('rashiPlain')));
      }
    }
    const picks = rank(i, shown).slice(0, depth());
    for (const key of picks) {
      const other = mentions(i, key, shown.slice());
      const lemma = lemmaVars(i, key);
      beats.push(() => {
        let lead;
        if (other) lead = say('dialog', { name: nameOf(key), other: nameOf(other) });
        else if (mode() === 'en' && !S.L.verses[i].voices[key].segs.some(s => s.en.length)) lead = say('heOnly', { name: nameOf(key) });
        else lead = lemma ? say('voice', { name: nameOf(key), lemma }) : say('voicePlain', { name: nameOf(key) });
        return sayVoice(i, key, lead);
      });
      shown.push(key);
    }
    if (v.hirsch && S.settings.hirsch && S.rng() < (V.roles[S.role].prefer.hirsch ? 0.5 : 0.22)) {
      beats.push(() => sayVoice(i, 'hirsch', say('hirsch')));
      shown.push('hirsch');
    }
    if (shown.length >= 2 && S.rng() < role.contrast) {
      const [a, b] = shown.slice(-2);
      beats.push(() => choice('contrastAsk', { a: nameOf(a), b: nameOf(b) }, [
        { label: nameOf(a), run: () => [() => guide('contrastReact', { pick: nameOf(a), other: nameOf(b) })] },
        { label: nameOf(b), run: () => [() => guide('contrastReact', { pick: nameOf(b), other: nameOf(a) })] },
        { label: T('Both', 'שניהם'), run: () => [() => guide('bothReact')] }]));
    }
    const rest = Object.keys(v.voices).filter(k => !shown.includes(k));
    if (!shown.length && !rest.length) {
      // Several silent verses in a row (genealogies, lists): say it once, then simply read on.
      if (S.silentAt !== pos - 1) beats.push(() => guide('none'));
      S.silentAt = pos;
    }
    else if (rest.length) beats.push(() => offer(i, rest));
    S.sinceReflect++;
    if (S.sinceReflect >= 3 && S.rng() < role.reflect) {
      S.sinceReflect = 0;
      beats.push(() => choice('reflect', { ref: ref(v.c, v.v) }, [
        { label: T('Continue', 'המשך'), run: () => [] },
        { label: T('Write a note', 'לכתוב הערה'), run: () => [() => openNote(true)] }], { quiet: true }));
    } else if (pos > 0 && pos % S.recapEvery === 0) {
      beats.push(() => guide('recap', { count: pos + 1, voices: listNames(topVoices(4)) }));
    }
    if (pos === S.unit.verses.length - 1) beats.push(() => guide('last'));
    return beats;
  }
  function topVoices(n) { return Object.entries(S.count).sort((a, b) => b[1] - a[1]).slice(0, n).map(([k]) => k); }
  function offer(i, keys) {
    const names = listNames(keys);
    const text = line('more', { names });
    const role = V.roles[S.role];
    const node = message('guide', bi(esc(role.en), esc(role.he)), `<p>${bi(esc(text.en), esc(text.he))}</p><div class="lh-chips">`
      + keys.map(k => `<button type="button" class="lh-chip" data-lh-voice="${k}" data-lh-verse="${i}">${bi(esc(nameOf(k).en), esc(nameOf(k).he))}</button>`).join('') + '</div>', { voiceKey: 'guide', mark: role.mark });
    node.classList.add('lh-offer');
    return Promise.resolve();
  }

  // ------------------------------------------------------------------ beats, choices, flow
  function setActions(buttons) {
    actions.replaceChildren(...buttons.map(({ label, run, primary }) => {
      const b = document.createElement('button');
      b.type = 'button';
      if (primary) b.className = 'lh-primary';
      b.innerHTML = bi(esc(label.en), esc(label.he));
      b.addEventListener('click', run);
      return b;
    }));
    actions.querySelector('button')?.focus({ preventScroll: true });
  }
  function continueButton() { setActions([{ label: T('Continue ▸', '◂ המשך'), run: () => next(), primary: true }]); }
  function choice(key, vars, options, { quiet = false } = {}) {
    S.waiting = true;
    const spoken = guide(key, vars);
    setActions(options.map((o, n) => ({ label: o.label, primary: n === 0, run: () => {
      S.waiting = false;
      if (!quiet || n > 0) learner(o.label);
      S.queue.unshift(...o.run());
      next();
    } })));
    return spoken.then(() => 'wait');
  }
  async function next() {
    if (!S || S.busy) return;
    const session = S;
    stopSpeech();
    clearTimeout(S.timer);
    if (!S.queue.length) {
      if (S.done) return;
      if (S.pos + 1 < S.unit.verses.length) S.queue.push(...planVerse(S.pos + 1));
      else { S.queue.push(...planEnd()); }
    }
    const beat = S.queue.shift();
    S.step++;
    S.busy = true;
    continueButton();
    let result;
    try { result = beat(); } finally { S.busy = false; }
    if (result === 'skip') return next();
    const run = ++S.run;
    const outcome = await Promise.resolve(result);
    if (S !== session || outcome === 'wait' || S.waiting || run !== S.run) return;
    if (S.settings.auto && !S.done) {
      const last = log.lastElementChild?.textContent.length || 0;
      S.timer = setTimeout(() => { if (S === session && run === S.run && !S.waiting) next(); }, outcome === true ? 700 : Math.max(1600, Math.min(9000, last * 45)));
    }
  }
  function interject(beats) {
    stopSpeech();
    S.waiting = false;
    S.run++;
    S.queue.unshift(...beats);
    next();
  }

  // Look up learner questions in the same texts used by the lesson.
  const questionWords = text => text.normalize('NFKD').toLowerCase().replace(/\p{M}/gu, '')
    .replace(/['"’‘׳״]/g, '').match(/[\p{L}\p{N}]+/gu) || [];
  const QUESTION_STOP = new Set(questionWords(
    'a an and are as at about be book but by can chapter comment comments commentary compare could did do does explain for from here how i in is it me mean means meaning on of or parasha parashah pasuk please problem read says say show speak tell than that the their there these they this to torah us verse was what when where which who why with word would you bother bothers bothered differ different difference interpretations ' +
    'ach als am auf aus bei bitte das dass dem den der des die dieser diesem ein eine er erklaert erklärt frage gestört hat hier im in ist kapitel kann man meint mich mir mit nach oder sagt sagen sich steht stört über und unterschied vergleiche vers von warum was welche wem wenn wer wie wird wort wo zum zur ' +
    'אומר אמר אומרת איך האם את בין במה בפסוק כאן למה מה מדוע מי מסביר מפרש על עם הפסוק פסוק פרק של זה זאת יש הוא היא כיצד כתוב הכתוב פירוש פירושים קושי והשווה השווה הבדל ההבדל דברי הקשה קשה מילה'
  ));
  const QUESTION_ALIASES = {
    rashi: ['Raschi', 'רשי'], ramban: ['Nachmanides', 'Nachmanid', 'רמבן'],
    'ibn-ezra': ['Ibn Ezra', 'Ibn Esra', 'ראבע'], abarbanel: ['Abravanel', 'אברבנאל', 'אברבניל'],
    'or-hachaim': ['Or HaChaim', 'Or Hachajim', 'אוהח', 'אור החיים'],
    'rabbenu-bachya': ['Rabbeinu Bachya', 'Rabbenu Bechaye', 'Rabbenu Bachja', 'רבינו בחיי', 'רבנו בחיי'],
    sforno: ['Sforno', 'ספורנו'], hirsch: ['Hirsch', 'רשר', 'הירש']
  };
  const BOOK_ALIASES = {
    Genesis: ['Genesis', 'Bereshit', 'Bereishit', 'Bereschit', 'בראשית', '1 Mose'],
    Exodus: ['Exodus', 'Shemot', 'Schemot', 'שמות', '2 Mose'],
    Leviticus: ['Leviticus', 'Vayikra', 'ויקרא', '3 Mose'],
    Numbers: ['Numbers', 'Bamidbar', 'Bemidbar', 'במדבר', '4 Mose'],
    Deuteronomy: ['Deuteronomy', 'Devarim', 'דברים', '5 Mose']
  };
  const questionTerm = word => word.length >= 5 && /^[a-z]+$/.test(word) ? word.replace(/(?:ing|ed|s)$/, '') : word;
  const questionTerms = words => [...new Set(words.filter(w => w.length >= 2 && !QUESTION_STOP.has(w)).map(questionTerm))];
  const questionNumber = word => /^\d+$/.test(word) ? Number(word)
    : [...word].reduce((n, ch) => n + (GEM.find(([, letter]) => letter === ch)?.[0] || 0), 0);
  const namedIn = (text, name) => {
    const words = questionWords(name).join(' ');
    return text.includes(` ${words} `) || (/^[א-ת]/.test(words) && ['ו', 'כ', 'ל', 'מ', 'ב', 'ה', 'ש'].some(prefix => text.includes(` ${prefix}${words} `)));
  };
  function answerExcerpt(text, terms) {
    if (text.length <= 640) return text;
    const word = [...text.matchAll(/\S+/g)].find(w => questionWords(w[0]).some(token => terms.includes(questionTerm(token))));
    const start = word?.index > 480 ? text.lastIndexOf(' ', word.index - 120) + 1 : 0;
    const end = text.length - start > 640 ? text.lastIndexOf(' ', start + 640) : text.length;
    return (start ? '…' : '') + text.slice(start, end > start ? end : start + 640).trim() + (end < text.length ? '…' : '');
  }

  function questionSources(L, verse, key) {
    const { c, v } = verse;
    const source = (en, he, lemma, url, de = '') => ({ c, v, key, en, he, de, lemma, url,
      terms: new Set(questionTerms(questionWords(`${en} ${he} ${de}`))),
      focus: new Set(questionTerms(questionWords(`${lemma.en} ${lemma.he}`))) });
    if (key === 'torah') return [source(verse.en, verse.he, T(''), new URL(`#${L.slug}-v-${c}-${v}`, L.base))];
    if (key === 'hirsch') {
      if (!verse.hirsch) return [];
      const url = new URL(`#hirsch-${c}-${v}`, L.base);
      const paragraphs = verse.hirsch.comment.map(textOf).filter(Boolean);
      return (paragraphs.length ? paragraphs : [verse.hirsch.de]).map(de => source('', '', T(''), url, de));
    }
    const url = new URL(key === 'rashi' ? `#${L.slug}-v-${c}-${v}` : `mefarshim/#${L.slug}-m-${c}-${v}`, L.base);
    return (verse.voices[key]?.segs || []).map(seg => source(seg.en.map(textOf).join(' '), seg.he.map(textOf).join(' '),
      T(lemmaOf(seg.en[0]), lemmaOf(seg.he[0])), url));
  }

  function lookupQuestion(text, current) {
    const { L } = S;
    const query = ' ' + questionWords(text).join(' ') + ' ';
    const names = Object.keys(QUESTION_ALIASES).filter(key => {
      const label = nameOf(key);
      return QUESTION_ALIASES[key].concat(label.en, label.he).some(name => namedIn(query, name));
    });
    const passage = text.match(/([0-9]{1,3}|[א-ת׳״"']{1,4})\s*[:：]\s*([0-9]{1,3}|[א-ת׳״"']{1,4})(?![0-9א-ת])/);
    let at = current;
    if (passage) {
      const before = ' ' + questionWords(text.slice(0, passage.index)).join(' ');
      const book = Object.entries(BOOK_ALIASES).find(([, labels]) => labels.some(label =>
        before.endsWith(' ' + questionWords(label).join(' '))))?.[0];
      const [chapter, number] = passage.slice(1).map(word => questionNumber(questionWords(word)[0] || ''));
      at = L.verses.find(v => v.c === chapter && v.v === number);
      if (!at || (book && book !== L.book)) return { outside: true, hits: [] };
    }
    const ignored = new Set(names.flatMap(key => [...QUESTION_ALIASES[key], nameOf(key).en, nameOf(key).he].flatMap(questionWords)));
    const quoted = text.match(/“([^”]+)”|(?:^|\s)"([^"]+)"(?=\W|$)/u);
    const terms = questionTerms(questionWords(quoted ? quoted[1] || quoted[2] : text.replace(passage?.[0] || '', '')).filter(word =>
      !ignored.has(word) && !(/^[וכלמבהש][א-ת]/.test(word) && ignored.has(word.slice(1)))));
    // A named commentator with no verse or keyword refers to the verse being studied.
    const verses = passage || terms.length === 0 || /\b(?:here|this verse|hier|diesem vers)\b|(?:^|\s)(?:כאן|בפסוק הזה)(?:\s|$)/i.test(text)
      ? [at] : [at, ...L.verses.filter(verse => verse !== at)];
    if (!names.length && !terms.length && !passage) return { hits: [] };

    const best = new Map();
    const cache = L.questionIndex || (L.questionIndex = new Map());
    for (const verse of verses) {
      const keys = names.length ? names : ['torah', ...Object.keys(verse.voices), ...(S.settings.hirsch ? ['hirsch'] : [])];
      for (const key of keys) {
        const cacheKey = `${verse.c}:${verse.v}|${key}`;
        if (!cache.has(cacheKey)) cache.set(cacheKey, questionSources(L, verse, key));
        for (const item of cache.get(cacheKey)) {
          const matches = terms.filter(term => item.terms.has(term) || item.focus.has(term));
          const literal = terms.length === 1 && matches.some(term => term.length >= 3);
          const direct = passage && (names.length || !terms.length);
          const contextual = names.length && !terms.length;
          if (!direct && !contextual && matches.length < 2 && !literal) continue;
          const score = matches.length * 3 + matches.filter(term => item.focus.has(term)).length * 2 + (verse === at ? 1 : 0);
          const previous = best.get(key);
          if (!previous || score > previous.score) best.set(key, { item: { ...item, matches }, score });
        }
      }
    }
    const hits = names.length ? names.map(key => best.get(key)?.item).filter(Boolean)
      : [...best.values()].sort((a, b) => b.score - a.score).slice(0, 2).map(({ item }) => item);
    return { hits, missing: names.filter(key => !best.has(key)), compared: names.length > 1 };
  }

  function answerQuestion(text, verse) {
    const { hits, missing, compared, outside } = lookupQuestion(text, verse);
    const intro = outside ? T('That verse is outside the Parashah we are studying.', 'הפסוק הזה מחוץ לפרשה שאנו לומדים.')
      : !hits.length ? T('I found no clear match in our texts. Try a verse number (such as 6:9), a word from the verse, or the name of a commentator.',
        'לא מצאתי התאמה ברורה במקורות שלנו. נסו לציין פסוק (למשל 6:9), מילה מהפסוק או שם של מפרש.')
      : compared ? T('Read these sources alongside one another. The passage or opening words show what each commentator is addressing.',
        'קראו את המקורות זה לצד זה. הקטע או מילות הפתיחה מראים במה עוסק כל מפרש.')
      : T('Here is what I found in the text.', 'הנה מה שמצאתי במקורות.');
    const role = V.roles[S.role];
    const blocks = hits.map(item => {
      const name = item.key === 'torah' ? T('Torah', 'תורה') : nameOf(item.key);
      const title = ref(item.c, item.v);
      const source = `<a href="${esc(item.url.href)}" target="_blank" rel="noopener">${bi(
        esc(`${name.en} · ${S.L.en} ${title.en}`), esc(`${name.he} · ${S.L.he} ${title.he}`))}</a>`;
      const quoteText = lang => {
        const excerpt = answerExcerpt(item[lang], item.matches);
        const lemma = item.lemma[lang];
        return lemma && excerpt.startsWith(lemma) ? `<b>${esc(lemma)}</b>${esc(excerpt.slice(lemma.length))}` : esc(excerpt);
      };
      const quote = item.de ? `<blockquote><p lang="de" dir="ltr">${quoteText('de')}</p></blockquote>`
        : `<blockquote>${item.en ? `<p class="l-en" lang="en" dir="ltr">${quoteText('en')}</p>` : ''}
          ${item.he ? `<p class="${item.en ? 'l-he' : 'lh-he-only'}" lang="he" dir="rtl">${quoteText('he')}</p>` : ''}</blockquote>`;
      return `<div class="lh-source"><p>${source}</p>${quote}</div>`;
    }).join('');
    const names = missing?.length && listNames(missing);
    const note = names && T(`No matching passage from ${names.en} in the texts used here.`, `לא נמצא קטע מתאים מאת ${names.he} במקורות המשמשים כאן.`);
    message('guide', bi(esc(role.en), esc(role.he)), `<p>${bi(esc(intro.en), esc(intro.he))}</p>${blocks}
      ${hits.length && note ? `<p>${bi(esc(note.en), esc(note.he))}</p>` : ''}`, { voiceKey: 'guide', mark: role.mark });
    const replies = hits.flatMap(item => item.de ? [{ lang: 'de', text: answerExcerpt(item.de, item.matches) }]
      : readParts(answerExcerpt(item.en, item.matches), answerExcerpt(item.he, item.matches)));
    return speak([...readParts(intro.en, intro.he, { guideLine: true }), ...replies]);
  }

  // ------------------------------------------------------------------ learner actions
  function askVoice(i, key) {
    learner(line('learnerVoice', { name: nameOf(key) }));
    interject([() => sayVoice(i, key, say('pickReact', { name: nameOf(key) }))]);
  }
  function askWord(node, word) {
    const msg = node.closest('.lh-torah');
    if (!msg) return;
    const i = +msg.dataset.verse;
    const v = S.L.verses[i];
    const lang = word.closest('[data-lh-lang]').dataset.lhLang;
    const index = Math.floor(+word.dataset.i / 2);
    const clean = word.textContent.replace(/[֑-ֽ֯׀׃]/g, '').replace(/[.,;:׃]+$/, '');
    learner(line('learnerWord', { word: clean }));
    const hits = Object.entries(v.ranges || {}).filter(([, list]) => list.some(r => r[lang] && index >= r[lang][0] && index <= r[lang][1])).map(([k]) => k);
    if (!hits.length) return interject([() => guide('wordNone', { word: clean })]);
    interject([() => {
      const text = line('wordHit', { word: clean, names: listNames(hits) });
      const role = V.roles[S.role];
      message('guide', bi(esc(role.en), esc(role.he)), `<p>${bi(esc(text.en), esc(text.he))}</p><div class="lh-chips">`
        + hits.map(k => `<button type="button" class="lh-chip" data-lh-voice="${k}" data-lh-verse="${i}">${bi(esc(nameOf(k).en), esc(nameOf(k).he))}</button>`).join('') + '</div>', { voiceKey: 'guide', mark: role.mark });
      return speak(readParts(text.en, text.he, { guideLine: true }));
    }]);
  }
  function jump(pos) {
    const i = S.unit.verses[pos];
    const v = S.L.verses[i];
    learner(line('learnerJump', { ref: ref(v.c, v.v) }));
    S.queue = [];
    interject(planVerse(pos, () => say('jumpAck', { ref: ref(v.c, v.v) })));
  }
  const noteForm = $('[data-lh-noteform]');
  const noteText = noteForm.querySelector('textarea');
  let notePause = null;
  function showNoteForm(open) {
    noteForm.hidden = !open;
    actions.inert = log.inert = $('[data-lh-jump]').disabled = $('[data-lh-repeat]').disabled = $('[data-lh-note]').disabled = open;
    if (open) { noteText.value = ''; noteText.focus(); }
  }
  function openNote(step = false) {
    stopSpeech();
    clearTimeout(S.timer);
    S.run++;
    notePause = { step, wasWaiting: S.waiting };
    S.waiting = true;
    showNoteForm(true);
    return 'wait';
  }
  async function finishNote(text, kind) {
    const session = S;
    const pause = notePause;
    if (!session || !pause) return;
    notePause = null;
    showNoteForm(false);
    actions.querySelector('button')?.focus({ preventScroll: true });
    const run = ++S.run;
    S.waiting = pause.wasWaiting;
    if (text) {
      const v = S.L.verses[S.unit.verses[Math.max(0, S.pos)]];
      const data = load();
      data.notes = data.notes || {};
      const note = { ref: `${v.c}:${v.v}`, text, kind, unit: unitKey(S.unit), date: new Date().toISOString().slice(0, 10) };
      (data.notes[S.L.slug] = data.notes[S.L.slug] || []).push(note);
      save(data);
      S.notes.push(note);
      message('you', bi('You', 'אתם'), `<p dir="auto">${esc(text)}</p>`, { voiceKey: 'you' });
      await (kind === 'question' ? answerQuestion(text, v) : guide('noteAck'));
    }
    if (pause.step && S === session && S.run === run) next();
  }
  noteForm.addEventListener('submit', event => {
    event.preventDefault();
    const text = noteText.value.trim();
    if (text) finishNote(text, event.submitter?.value || 'question');
  });
  $('[data-lh-note-cancel]').addEventListener('click', () => finishNote(''));
  $('[data-lh-note]').addEventListener('click', () => { if (S && !S.done && noteForm.hidden) openNote(false); });
  $('[data-lh-repeat]').addEventListener('click', () => {
    const active = log.querySelector('.lh-msg.is-active') || log.lastElementChild;
    if (!active) return;
    const he = [...active.querySelectorAll('.l-he, .lh-he-only, .lh-verse-he')].map(n => n.textContent).join(' ');
    const en = [...active.querySelectorAll('.lh-txt .l-en:not(.lh-he-note)')].map(n => n.textContent).join(' ');
    const de = [...active.querySelectorAll('[lang="de"]')].map(n => n.textContent).join(' ');
    speak(de ? [{ lang: 'de', text: de }] : readParts(en, he, { guideLine: active.classList.contains('lh-guide') }));
  });
  $('[data-lh-jump]').addEventListener('change', event => { if (S) jump(+event.target.value); });
  log.addEventListener('click', event => {
    if (!S) return;
    const chip = event.target.closest('[data-lh-voice]');
    if (chip) return askVoice(+chip.dataset.lhVerse, chip.dataset.lhVoice);
    const word = event.target.closest('.lh-w');
    if (word) askWord(word, word);
  });
  log.addEventListener('keydown', event => {
    const word = event.target.closest?.('.lh-w');
    if (word && (event.key === 'Enter' || event.key === ' ')) { event.preventDefault(); askWord(word, word); }
  });

  // ------------------------------------------------------------------ prayers, end
  function prayer(which, lead = []) {
    const p = V.prayers[which];
    message('prayer', bi(esc(p.title[0]), esc(p.title[1])),
      `<p class="l-he lh-prayer-he" lang="he" dir="rtl">${esc(p.he)}</p><p class="l-en" lang="en" dir="ltr">${esc(p.en)}</p>`
      + `<p class="lh-credit">${bi(esc(V.prayers.source[0]), esc(V.prayers.source[1]))}</p>`, { voiceKey: 'prayer', mark: which === 'enter' ? 'יה״ר' : 'מודה' });
    return speak([...lead, ...readParts(p.en, p.he)]);
  }
  function planEnd() {
    const notes = S.notes;
    return [
      () => {
        S.pos = S.unit.verses.length - 1; progress(1);
        const parts = say('summary', { unit: S.unit.label, count: S.unit.verses.length });
        if (Object.keys(S.count).length) parts.push(...say('voicesHeard', { voices: listNames(topVoices(7)) }));
        return speak(parts);
      },
      () => {
        if (!notes.length) return 'skip';
        const text = line('notesBack', {});
        const role = V.roles[S.role];
        message('guide', bi(esc(role.en), esc(role.he)), `<p>${bi(esc(text.en), esc(text.he))}</p>${notesHTML(notes)}`, { voiceKey: 'guide', mark: role.mark });
        return speak(readParts(text.en, text.he, { guideLine: true }));
      },
      () => {
        const links = furtherLinks();
        if (!links) return 'skip';
        const text = line('further', {});
        const role = V.roles[S.role];
        message('guide', bi(esc(role.en), esc(role.he)), `<p>${bi(esc(text.en), esc(text.he))}</p>${links}`, { voiceKey: 'guide', mark: role.mark });
        return speak(readParts(text.en, text.he, { guideLine: true }));
      },
      () => prayer('leave', say('hodaahIntro')),
      () => { S.done = true; complete(); const spoken = guide('farewell'); endActions(); return spoken.then(() => 'wait'); }
    ];
  }
  function furtherLinks() {
    const items = [];
    const link = (href, label, external) => `<li><a href="${esc(new URL(href, S.L.base).href)}" target="_blank" rel="noopener">${label}${external ? ' ↗' : ''}</a></li>`;
    if (S.L.hirsch) items.push(link('#hirsch', bi('Rav Hirsch on the whole Parashah (German)', 'רש״ר הירש על כל הפרשה (גרמנית)')));
    for (const b of S.L.bih || []) items.push(link(b.href, bi(`Ben Ish Chai · ${esc(b.en)}`, `בן איש חי · ${esc(b.he)}`)));
    for (const s of (S.L.sichos || []).slice(0, 3)) items.push(link(s.url, `Likkutei Sichos · ${esc(s.title)}`, true));
    return items.length ? `<ul class="lh-further">${items.join('')}</ul>` : '';
  }
  function endActions() {
    const buttons = [{ label: T('Close', 'סגירה'), run: close, primary: true }];
    if (S.unit.type === 'aliyah' && S.unit.n < S.L.aliyot.length) {
      const n = S.unit.n + 1;
      buttons.push({ label: T(`Next: Aliyah ${n}`, `הבא: עלייה ${ORD_HE[n]}`), run: () => begin(S.L, { type: 'aliyah', n }, { chained: true }) });
    }
    setActions(buttons);
  }

  // ------------------------------------------------------------------ progress
  function unitKey(unit) { return unit.type === 'all' ? 'all' : `${unit.type}-${unit.n}`; }
  function remember() {
    const data = load();
    const pos = Math.max(0, S.pos);
    const v = S.L.verses[S.unit.verses[pos]];
    data.progress = data.progress || {};
    (data.progress[S.L.slug] = data.progress[S.L.slug] || {})[unitKey(S.unit)] = { pos, ref: `${v.c}:${v.v}`, ts: Date.now() };
    save(data);
  }
  function complete() {
    const data = load();
    if (data.progress?.[S.L.slug]) delete data.progress[S.L.slug][unitKey(S.unit)];
    data.done = data.done || {};
    (data.done[S.L.slug] = data.done[S.L.slug] || {})[unitKey(S.unit)] = new Date().toISOString().slice(0, 10);
    save(data);
  }
  function progress(fraction) {
    const bar = $('.lh-progress span');
    const f = fraction ?? (S.unit.verses.length ? (S.pos + 1) / S.unit.verses.length : 0);
    bar.style.width = `${Math.round(f * 100)}%`;
    const jumpSelect = $('[data-lh-jump]');
    if (+jumpSelect.value !== S.pos) jumpSelect.value = String(S.pos);
  }

  function notesHTML(notes) {
    return `<ul class="lh-notes">${notes.map(n => `<li><b>${esc(n.ref)}</b>
      ${n.kind === 'question' ? bi('Question', 'שאלה') + ' · ' : ''}<span dir="auto">${esc(n.text)}</span></li>`).join('')}</ul>`;
  }

  // A single, versioned backup covers all Parashot and can be restored on another browser.
  const slugKey = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
  const validUnit = /^(?:all|aliyah-[1-7]|chapter-[1-9]\d?)$/;
  const validRef = /^[1-9]\d{0,2}:[1-9]\d{0,2}$/;
  const validDate = /^\d{4}-\d{2}-\d{2}$/;
  const modes = ['en', 'he', 'parallel'];
  function validateBackup(input) {
    const assert = valid => { if (!valid) throw new Error('Invalid learning backup'); };
    const map = (object, keyPattern, transform) => {
      assert(isRecord(object));
      return Object.fromEntries(Object.entries(object).map(([key, value]) => {
        assert(key.length <= 64 && keyPattern.test(key));
        return [key, transform(value)];
      }));
    };
    assert(isRecord(input) && input.format === BACKUP && input.version === 1 && isRecord(input.data));
    const { settings, progress, done, notes, mode: readingMode } = input.data;
    assert(modes.includes(readingMode) && isRecord(settings) && Object.hasOwn(V.roles, settings.role));
    assert([settings.speak, settings.auto, settings.hirsch].every(value => typeof value === 'boolean'));
    assert([0.8, 0.9, 1, 1.15, 1.3].includes(settings.rate));
    return {
      data: {
        settings: { role: settings.role, speak: settings.speak, auto: settings.auto, hirsch: settings.hirsch, rate: settings.rate },
        progress: map(progress, slugKey, units => map(units, validUnit, point => {
          assert(isRecord(point) && Number.isSafeInteger(point.pos) && point.pos >= 0
            && Number.isSafeInteger(point.ts) && point.ts >= 0 && (point.ref === undefined || validRef.test(point.ref)));
          return { pos: point.pos, ts: point.ts, ...(point.ref ? { ref: point.ref } : {}) };
        })),
        done: map(done, slugKey, units => map(units, validUnit, date => {
          assert(typeof date === 'string' && validDate.test(date));
          return date;
        })),
        notes: map(notes, slugKey, entries => {
          assert(Array.isArray(entries));
          return entries.map(note => {
            assert(isRecord(note) && typeof note.text === 'string' && note.text.trim() && note.text.length <= MAX_NOTE
              && typeof note.ref === 'string' && validRef.test(note.ref) && typeof note.date === 'string' && validDate.test(note.date)
              && (note.unit === undefined || (typeof note.unit === 'string' && validUnit.test(note.unit)))
              && (note.kind === undefined || ['note', 'question'].includes(note.kind)));
            return { ref: note.ref, text: note.text, date: note.date, ...(note.unit ? { unit: note.unit } : {}), kind: note.kind || 'note' };
          });
        })
      },
      readingMode
    };
  }
  const statusBox = $('[data-lh-backup-status]');
  const fileInput = $('[data-lh-file]');
  const backupStatus = (en, he) => { statusBox.innerHTML = bi(esc(en), esc(he)); };
  function exportLearning() {
    const data = load();
    const snapshot = {
      format: BACKUP,
      version: 1,
      exportedAt: new Date().toISOString(),
      data: { settings: { ...settingsDefaults, ...data.settings }, progress: data.progress || {},
        done: data.done || {}, notes: data.notes || {}, mode: mode() }
    };
    const blob = new Blob([JSON.stringify(snapshot, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `Shiurim-Lehrhaus-${snapshot.exportedAt.slice(0, 10)}.json`;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    backupStatus('Learning backup downloaded.', 'גיבוי הלימוד הורד.');
  }
  async function importLearning(file) {
    const request = openCount;
    let snapshot;
    try {
      if (file.size > 8 * 1024 * 1024) throw new Error('Backup too large');
      snapshot = validateBackup(JSON.parse(await file.text()));
    } catch (_) {
      if (request === openCount) backupStatus('This file is not a valid Shiurim learning backup.', 'הקובץ אינו גיבוי לימוד תקין של שיעורים.');
      return;
    }
    if (request !== openCount) return;
    if (Object.keys(load()).length || !noteForm.hidden) {
      const confirmed = window.confirm(mode() === 'he'
        ? 'טעינת הגיבוי תחליף את מצב הלימוד השמור בדפדפן. להמשיך?'
        : 'Loading this backup will replace the learning state in this browser. Continue?');
      if (!confirmed) return;
    }
    if (!save(snapshot.data, { restore: true })) {
      backupStatus('This browser could not save the backup. Your current session is still open.', 'הדפדפן לא הצליח לשמור את הגיבוי. הלימוד הנוכחי עדיין פתוח.');
      return;
    }
    setMode(snapshot.readingMode);
    resetSession();
    if (openedLesson) setup(openedLesson);
    backupStatus('Learning state restored.', 'מצב הלימוד שוחזר.');
  }
  $('[data-lh-export]').addEventListener('click', exportLearning);
  $('[data-lh-import]').addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', () => {
    const file = fileInput.files[0];
    fileInput.value = '';
    if (file) importLearning(file);
  });

  // ------------------------------------------------------------------ units
  function units(L) {
    const index = (c, v) => L.verses.findIndex(x => x.c === c && x.v === v);
    const range = (from, to) => { const a = index(...from); const b = index(...to); return a < 0 || b < 0 ? [] : L.verses.slice(a, b + 1).map((_, k) => a + k); };
    const label = (from, to) => T(`${from[0]}:${from[1]}–${to[0]}:${to[1]}`, `${gem(from[0])}:${gem(from[1])}–${gem(to[0])}:${gem(to[1])}`);
    const list = [];
    (L.aliyot || []).forEach(([from, to], k) => list.push({ type: 'aliyah', n: k + 1, verses: range(from, to), range: label(from, to),
      label: T(`the ${ORD_EN[k + 1]} Aliyah`, `העלייה ה${ORD_HE[k + 1]}`), short: T(`Aliyah ${k + 1}`, `עלייה ${ORD_HE[k + 1]}`) }));
    const chapters = [...new Set(L.verses.map(v => v.c))];
    for (const c of chapters) {
      const verses = L.verses.map((v, k) => [v, k]).filter(([v]) => v.c === c).map(([, k]) => k);
      const first = L.verses[verses[0]]; const last = L.verses[verses[verses.length - 1]];
      list.push({ type: 'chapter', n: c, verses, range: label([first.c, first.v], [last.c, last.v]), label: T(`chapter ${c}`, `פרק ${gem(c)}`), short: T(`Chapter ${c}`, `פרק ${gem(c)}`) });
    }
    const first = L.verses[0]; const last = L.verses[L.verses.length - 1];
    list.push({ type: 'all', n: 0, verses: L.verses.map((_, k) => k), range: label([first.c, first.v], [last.c, last.v]), label: T(`Parashat ${L.en}`, `פרשת ${L.he}`), short: T('The whole Parashah', 'כל הפרשה') });
    return list.filter(u => u.verses.length);
  }

  // ------------------------------------------------------------------ setup screen
  function setup(L) {
    const data = load();
    const settings = { ...settingsDefaults, ...(data.settings || {}) };
    const list = units(L);
    const day = new Date().getDay();
    const today = Math.min(day + 1, 7);
    const done = data.done?.[L.slug] || {};
    const checkpoints = Object.entries(data.progress?.[L.slug] || {}).sort((a, b) => b[1].ts - a[1].ts);
    const [resumeUnit, point] = checkpoints.map(([key, saved]) => [list.find(u => unitKey(u) === key), saved])
      .find(([unit]) => unit) || [];
    const verseAt = u => L.verses[u];
    const exact = resumeUnit?.verses.findIndex(i => `${verseAt(i).c}:${verseAt(i).v}` === point.ref) ?? -1;
    const resumePos = resumeUnit ? (exact >= 0 ? exact : Math.min(point.pos, resumeUnit.verses.length - 1)) : 0;
    const resumeVerse = resumeUnit ? verseAt(resumeUnit.verses[resumePos]) : null;
    const latest = Object.entries(data.progress || {}).flatMap(([slug, entries]) =>
      slugKey.test(slug) ? Object.values(entries).map(entry => ({ slug, ts: entry.ts })) : []).sort((a, b) => b.ts - a.ts)[0];
    const otherParashah = latest && latest.slug !== L.slug ? new URL(`../${latest.slug}/#lehrhaus`, L.base) : null;
    const savedNotes = data.notes?.[L.slug] || [];
    const option = (u, checked, extra = '') => `<label class="lh-unit"><input type="radio" name="lh-unit" value="${unitKey(u)}"${checked ? ' checked' : ''}>`
      + `<span>${bi(esc(u.short.en), esc(u.short.he))} <small>${bi(esc(u.range.en), esc(u.range.he))}</small>${done[unitKey(u)] ? ' <em class="lh-done">✓</em>' : ''}${extra}</span></label>`;
    const aliyot = list.filter(u => u.type === 'aliyah');
    const todayUnit = aliyot.find(u => u.n === today) || aliyot[0] || list[0];
    const roleCards = Object.entries(V.roles).map(([key, r]) => `<label class="lh-role"><input type="radio" name="lh-role" value="${key}"${key === settings.role ? ' checked' : ''}>`
      + `<span class="lh-av" aria-hidden="true">${esc(r.mark)}</span><span><b>${bi(esc(r.en), esc(r.he))}</b><small>${bi(esc(r.blurb[0]), esc(r.blurb[1]))}</small></span></label>`).join('');
    const box = $('[data-lh-setup]');
    box.innerHTML = `
      <section><h3>${bi('What do we learn today?', 'מה נלמד היום?')}</h3>
        ${resumeVerse ? `<label class="lh-unit lh-resume"><input type="radio" name="lh-unit" value="resume" checked><span>${bi('Continue where you stopped', 'להמשיך מהמקום שעצרתם')} · ${bi(esc(resumeUnit.short.en), esc(resumeUnit.short.he))} · ${bi(ref(resumeVerse.c, resumeVerse.v).en, ref(resumeVerse.c, resumeVerse.v).he)}</span></label>` : ''}
        ${otherParashah ? `<p><a class="lh-resume-link" href="${esc(otherParashah.href)}">${bi('Open your last Parashah', 'לפתוח את הפרשה האחרונה שלמדתם')}</a></p>` : ''}
        ${todayUnit ? option(todayUnit, !resumeUnit, ` · <b class="lh-today">${bi(`Aliyah of the day (${DAYS[day][0]})`, `עליית היום (${DAYS[day][1]})`)}</b>`) : ''}
        <details class="lh-more-units"><summary>${bi('Other Aliyot, chapters, the whole Parashah', 'עליות אחרות, פרקים, כל הפרשה')}</summary>
          <div class="lh-unit-grid">${list.filter(u => u !== todayUnit).map(u => option(u, false)).join('')}</div></details>
      </section>
      <section><h3>${bi('Who learns with you?', 'מי לומד איתכם?')}</h3><div class="lh-roles">${roleCards}</div></section>
      <section class="lh-options"><h3>${bi('How', 'איך')}</h3>
        <label><input type="checkbox" name="speak"${settings.speak ? ' checked' : ''}${synth ? '' : ' disabled'}> ${bi('Read aloud', 'הקראה בקול')}${synth ? '' : ` <small>${bi('(not available in this browser)', '(לא זמין בדפדפן זה)')}</small>`}</label>
        <label><input type="checkbox" name="auto"${settings.auto ? ' checked' : ''}> ${bi('Continue automatically after each step', 'המשך אוטומטי אחרי כל שלב')}</label>
        ${L.hirsch ? `<label><input type="checkbox" name="hirsch"${settings.hirsch ? ' checked' : ''}> ${bi('Include Rav Hirsch (German)', 'לכלול את רש״ר הירש (גרמנית)')}</label>` : ''}
      </section>
      ${savedNotes.length ? `<details class="lh-saved-notes"><summary>${bi('Saved notes and questions', 'הערות ושאלות שמורות')}</summary>${notesHTML(savedNotes)}</details>` : ''}
      <p class="lh-begin"><button type="button" class="lh-primary" data-lh-begin>${bi('Begin with the prayer ▸', '◂ נפתח בתפילה')}</button></p>`;
    box.querySelector('[data-lh-begin]').addEventListener('click', () => {
      const value = box.querySelector('input[name="lh-unit"]:checked')?.value;
      const chosen = { ...settings,
        role: box.querySelector('input[name="lh-role"]:checked')?.value || settings.role,
        speak: !!box.querySelector('input[name="speak"]')?.checked,
        auto: !!box.querySelector('input[name="auto"]')?.checked,
        hirsch: box.querySelector('input[name="hirsch"]') ? box.querySelector('input[name="hirsch"]').checked : settings.hirsch };
      const all = load(); all.settings = chosen; save(all);
      if (value === 'resume') begin(L, resumeUnit, { resume: resumePos });
      else begin(L, list.find(u => unitKey(u) === value) || todayUnit);
    });
    box.hidden = false;
    log.hidden = true;
    $('[data-lh-bar]').hidden = true;
  }

  // ------------------------------------------------------------------ begin, open, close
  function daypart() {
    const now = new Date();
    if (now.getDay() === 6) return T('Shabbat shalom', 'שבת שלום');
    const h = now.getHours();
    return h < 12 ? T('Good morning', 'בוקר טוב') : h < 17 ? T('Good afternoon', 'צהריים טובים') : T('Good evening', 'ערב טוב');
  }
  function begin(L, unitDef, { resume = null, chained = false } = {}) {
    const data = load();
    const settings = { ...settingsDefaults, ...(data.settings || {}) };
    const unit = units(L).find(u => unitKey(u) === unitKey(unitDef)) || unitDef;
    stopSpeech();
    if (S) clearTimeout(S.timer);
    const prayed = chained && S?.prayed;
    const refs = new Set(unit.verses.map(i => `${L.verses[i].c}:${L.verses[i].v}`));
    const notes = (data.notes?.[L.slug] || []).filter(note => note.unit ? note.unit === unitKey(unit) : refs.has(note.ref));
    S = { L, unit, settings, role: settings.role, rng: mulberry(hash(`${L.slug}|${unitKey(unit)}|${new Date().toDateString()}|${settings.role}|${Date.now() % 9973}`)),
      recent: {}, queue: [], pos: resume ?? -1, step: 0, run: 0, heard: {}, count: {}, last: {}, notes, verseNode: new Map(),
      sinceReflect: 0, recapEvery: 0, silentAt: -9, waiting: false, busy: false, done: false, prayed: !!prayed, timer: 0 };
    S.recapEvery = 6 + Math.floor(S.rng() * 4);
    $('[data-lh-setup]').hidden = true;
    log.hidden = false;
    $('[data-lh-bar]').hidden = false;
    if (!chained) log.replaceChildren();
    $('[data-lh-sub]').innerHTML = bi(`${esc(unit.short.en)} · ${esc(unit.range.en)} · ${esc(V.roles[S.role].en)}`, `${esc(unit.short.he)} · ${esc(unit.range.he)} · ${esc(V.roles[S.role].he)}`);
    $('[data-lh-speak]').setAttribute('aria-pressed', String(settings.speak));
    $('[data-lh-auto]').setAttribute('aria-pressed', String(settings.auto));
    $('[data-lh-rate]').value = String(settings.rate);
    $('[data-lh-jump]').innerHTML = unit.verses.map((i, pos) => `<option value="${pos}">${L.verses[i].c}:${L.verses[i].v}</option>`).join('');
    const vars = { parashah: T(L.en, L.he), daypart: daypart(), unit: unit.label, range: unit.range, count: unit.verses.length };
    if (resume !== null) {
      const v = L.verses[unit.verses[resume]];
      S.queue.push(() => prayer('enter', [...say('resume', { ref: ref(v.c, v.v) }), ...say('prayerIntro')]),
        ...planVerse(resume, () => { S.prayed = true; return say('afterPrayer'); }));
    } else if (chained && S.prayed) {
      S.queue.push(...planVerse(0, () => say('unit', vars)));
    } else {
      S.queue.push(() => speak([...say('greet', vars), ...say('unit', vars)]),
        () => prayer('enter', say('prayerIntro')),
        ...planVerse(0, () => { S.prayed = true; return say('afterPrayer'); }));
    }
    progress(0);
    remember();
    next();
  }
  let opener = null;
  let openedLesson = null;
  let openCount = 0;
  const lessonCache = new Map();
  async function open(button) {
    const request = ++openCount;
    opener = button;
    openedLesson = null;
    const panel = button.closest('.pa') || (button.dataset.lhRoot ? document.querySelector('.pa') : null);
    let slug = button.dataset.lhStart;
    if (panel) slug = panel.querySelector('.pa-switch [aria-pressed="true"]')?.dataset.paSlug || (panel.dataset.pa || '').split(' ')[0];
    const src = button.dataset.lhSrc || `${button.dataset.lhRoot}${slug}/`;
    dlg.hidden = false;
    $('[data-lh-backup]').open = false;
    statusBox.replaceChildren();
    root.classList.add('lh-open');
    syncMode();
    $('#lh-title').innerHTML = bi('Begin learning', 'בואו נלמד');
    $('[data-lh-sub]').textContent = '';
    const box = $('[data-lh-setup]');
    box.hidden = false; log.hidden = true; $('[data-lh-bar]').hidden = true;
    box.innerHTML = `<p class="lh-loading">${bi('Opening the books…', 'פותחים את הספרים…')}</p>`;
    $('[data-lh-close]').focus({ preventScroll: true });
    try {
      if (!lessonCache.has(src)) lessonCache.set(src, readLesson(src));
      const L = await lessonCache.get(src);
      if (request !== openCount) return;
      openedLesson = L;
      $('#lh-title').innerHTML = bi(`Parashat ${esc(L.en)}`, `פרשת ${esc(L.he)}`);
      setup(L);
    } catch (error) {
      lessonCache.delete(src);
      if (request !== openCount) return;
      box.innerHTML = `<p class="lh-loading">${bi('The texts could not be loaded. Please try again.', 'לא ניתן היה לטעון את הטקסטים. נסו שוב.')}</p>`;
    }
  }
  function resetSession() {
    stopSpeech();
    if (S) { clearTimeout(S.timer); S.run++; }
    notePause = null;
    showNoteForm(false);
    log.replaceChildren();
    actions.replaceChildren();
    $('.lh-progress span').style.width = '0%';
    $('[data-lh-sub]').textContent = '';
    S = null;
  }
  function close() {
    const at = S && S.pos >= 0 ? S.L.verses[S.unit.verses[S.pos]] : null;
    const slug = S?.L.slug;
    ++openCount;
    resetSession();
    dlg.hidden = true;
    root.classList.remove('lh-open');
    // On the Parashah page itself, return the reader to the verse where the session stopped.
    if (at && document.body.classList.contains('pa-standalone')) document.getElementById(`${slug}-v-${at.c}-${at.v}`)?.scrollIntoView({ block: 'center' });
    opener?.focus({ preventScroll: true });
  }
  $('[data-lh-close]').addEventListener('click', close);
  dlg.addEventListener('keydown', event => {
    if (event.key === 'Escape') { event.preventDefault(); close(); }
    if ((event.key === 'Enter' || event.key === ' ') && S && !S.waiting && !S.done && !event.target.closest('button, a, input, select, textarea, summary, .lh-w')) { event.preventDefault(); next(); }
  });
  $('[data-lh-speak]').addEventListener('click', event => {
    if (!S) return;
    S.settings.speak = !S.settings.speak;
    event.currentTarget.setAttribute('aria-pressed', String(S.settings.speak));
    if (!S.settings.speak) stopSpeech();
    const data = load(); data.settings = { ...(data.settings || {}), speak: S.settings.speak }; save(data);
  });
  $('[data-lh-auto]').addEventListener('click', event => {
    if (!S) return;
    S.settings.auto = !S.settings.auto;
    event.currentTarget.setAttribute('aria-pressed', String(S.settings.auto));
    const data = load(); data.settings = { ...(data.settings || {}), auto: S.settings.auto }; save(data);
    if (S.settings.auto && !S.waiting && !S.done) next();
  });
  $('[data-lh-rate]').addEventListener('change', event => {
    if (!S) return;
    S.settings.rate = +event.target.value;
    const data = load(); data.settings = { ...(data.settings || {}), rate: S.settings.rate }; save(data);
  });
  starts.forEach(button => {
    button.hidden = false;
    button.addEventListener('click', event => { event.preventDefault(); open(button); });
  });
  if (location.hash === '#lehrhaus') {
    const button = starts.find(item => item.dataset.lhSrc === './');
    if (button) open(button);
  }
})();
