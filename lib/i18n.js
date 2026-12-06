// ═══════════════════════════════════════════════════════════════════
//  IMMUNE QUEST — i18n.js: the game's words in the player's language.
//
//  Load it in <head>, before any other script:
//    <script src="lib/i18n.js?cachebust=…"></script>
//  It then loads locales/en.js (always: the fallback) and the chosen
//  language's file, synchronously, so every later script can use t().
//
//  Using it
//    t('menu.about')                       → "About"
//    t('log.turnGrowth', { turn: 3, n: 5 }) → fills {turn} and {n}
//    A string can be { one: '…', other: '…' } for plurals: the form is
//    picked from params.n with the language's own plural rules.
//
//    In HTML:  <div data-i18n="menu.about">About</div>   (innerHTML)
//              data-i18n-title / -placeholder / -aria-label / -alt="key"
//              data-i18n-logo="app.name"  → IMMUNE<span>QUEST</span>
//              data-i18n-args='{"version":"0.27"}' for {placeholders}
//    I18N.apply(root) fills those in. Call it before scripts change any
//    of that text; it also runs on DOMContentLoaded for anything missed.
//
//  Languages
//    LANGUAGES below lists the finished ones: add a line here and a
//    locales/<code>.js file. The choice is saved in localStorage
//    (iq_lang) and can be forced with ?lang=<code> in the address.
//    ?lang=xx is a test language: every string from the files shows in
//    accented brackets, ~30% longer, so leftover English stands out.
// ═══════════════════════════════════════════════════════════════════

(function () {
  const LANGUAGES = {
    en: { name: 'English', dir: 'ltr', flag: 'gb' },
    nl: { name: 'Nederlands', dir: 'ltr', flag: 'nl' },
    // es: { name: 'Español', dir: 'ltr', flag: 'es' },
  };

  // Small flags drawn inline (flag emoji show as letters on Windows).
  const FLAGS = {
    gb: '<svg viewBox="0 0 60 30" aria-hidden="true"><clipPath id="iqf-gb-c"><path d="M0 0v30h60V0z"/></clipPath><clipPath id="iqf-gb-t"><path d="M30 15h30v15zv15H0zH0V0zV0h30z"/></clipPath><g clip-path="url(#iqf-gb-c)"><path d="M0 0v30h60V0z" fill="#012169"/><path d="M0 0l60 30m0-30L0 30" stroke="#fff" stroke-width="6"/><path d="M0 0l60 30m0-30L0 30" clip-path="url(#iqf-gb-t)" stroke="#C8102E" stroke-width="4"/><path d="M30 0v30M0 15h60" stroke="#fff" stroke-width="10"/><path d="M30 0v30M0 15h60" stroke="#C8102E" stroke-width="6"/></g></svg>',
    nl: '<svg viewBox="0 0 9 6" aria-hidden="true"><path fill="#21468B" d="M0 0h9v6H0z"/><path fill="#fff" d="M0 0h9v4H0z"/><path fill="#AE1C28" d="M0 0h9v2H0z"/></svg>',
  };
  const flagSvg = code => FLAGS[(LANGUAGES[code] || {}).flag] || '';
  const TEST_LANG = 'xx';
  const STORE_KEY = 'iq_lang';

  const me = document.currentScript;
  const ROOT = me ? me.src.replace(/lib\/i18n\.js.*$/, '') : '';
  const cachebust = me && /\?(.*)$/.exec(me.src) ? '?' + /\?(.*)$/.exec(me.src)[1] : '';

  function storedLang() {
    try { return localStorage.getItem(STORE_KEY); } catch (e) { return null; }
  }
  function chooseLang() {
    const fromUrl = new URLSearchParams(location.search).get('lang');
    if (fromUrl && (LANGUAGES[fromUrl] || fromUrl === TEST_LANG)) return fromUrl;
    const saved = storedLang();
    if (saved && LANGUAGES[saved]) return saved;
    for (const l of navigator.languages || [navigator.language || 'en']) {
      const code = String(l).toLowerCase().split('-')[0];
      if (LANGUAGES[code]) return code;
    }
    return 'en';
  }

  const lang = chooseLang();
  window.IQ_STRINGS = window.IQ_STRINGS || {};
  // Parser-inserted, so they run before the next script in the page.
  document.write(`<script src="${ROOT}locales/en.js${cachebust}"><\/script>`);
  if (lang !== 'en' && lang !== TEST_LANG) {
    document.write(`<script src="${ROOT}locales/${lang}.js${cachebust}"><\/script>`);
  }

  const dir = (LANGUAGES[lang] && LANGUAGES[lang].dir) || 'ltr';
  document.documentElement.lang = lang === TEST_LANG ? 'en' : lang;
  document.documentElement.dir = dir;

  // ── Test language: accented, bracketed, padded ────────────────────
  const ACCENTS = { a: 'á', e: 'é', i: 'í', o: 'ö', u: 'ü', A: 'Å', E: 'É', I: 'Î', O: 'Ø', U: 'Ü', c: 'ç', n: 'ñ', y: 'ý' };
  function pseudo(s) {
    // Leave {placeholders}, <tags> and &entities; alone.
    const out = s.split(/(\{[^}]+\}|<[^>]+>|&\w+;)/).map((part, i) =>
      i % 2 ? part : part.replace(/[aeiouAEIOUcny]/g, ch => ACCENTS[ch])).join('');
    const pad = '~'.repeat(Math.ceil(s.replace(/<[^>]+>|\{[^}]+\}/g, '').length * 0.3));
    return `⟦${out}${pad}⟧`;
  }

  function raw(key) {
    const table = window.IQ_STRINGS[lang];
    if (table && key in table) return table[key];
    const en = window.IQ_STRINGS.en;
    if (en && key in en) return lang === TEST_LANG ? mapEntry(en[key], pseudo) : en[key];
    console.warn('[i18n] missing string:', key);
    return '⟦' + key + '⟧';
  }
  function mapEntry(entry, fn) {
    if (typeof entry === 'string') return fn(entry);
    const o = {};
    for (const k in entry) o[k] = fn(entry[k]);
    return o;
  }

  let pluralRules;
  function pluralForm(entry, n) {
    if (!pluralRules) {
      try { pluralRules = new Intl.PluralRules(lang === TEST_LANG ? 'en' : lang); }
      catch (e) { pluralRules = new Intl.PluralRules('en'); }
    }
    const cat = n === 0 && 'zero' in entry ? 'zero' : pluralRules.select(n);
    return entry[cat] ?? entry.other ?? Object.values(entry)[0];
  }

  // t(key, params): the string in the player's language, {name} filled
  // from params. Missing params are left as {name} so they're visible.
  function t(key, params) {
    let s = raw(key);
    if (typeof s === 'object') s = pluralForm(s, params && params.n != null ? Number(params.n) : 1);
    if (!params) return s;
    return s.replace(/\{(\w+)\}/g, (m, name) => (name in params ? params[name] : m));
  }

  // A logo from a name: "Stealth Mission" → STEALTH<span>MISSION</span>
  // (the span is the second colour), so logos need no translating of
  // their own.
  function logo(key) {
    const [first, ...rest] = t(key).toLocaleUpperCase(document.documentElement.lang).split(' ');
    return rest.length ? `${first}<span>${rest.join(' ')}</span>` : first;
  }

  const ATTRS = ['title', 'placeholder', 'aria-label', 'alt'];
  function apply(root) {
    root = root || document;
    const args = el => {
      const a = el.getAttribute('data-i18n-args');
      if (!a) return undefined;
      try { return JSON.parse(a); } catch (e) { return undefined; }
    };
    root.querySelectorAll('[data-i18n]').forEach(el => {
      if (el.__i18nDone) return;
      el.innerHTML = t(el.getAttribute('data-i18n'), args(el));
      el.__i18nDone = true;
    });
    root.querySelectorAll('[data-i18n-logo]').forEach(el => {
      el.innerHTML = logo(el.getAttribute('data-i18n-logo'));
    });
    ATTRS.forEach(attr => {
      root.querySelectorAll(`[data-i18n-${attr}]`).forEach(el => {
        el.setAttribute(attr, t(el.getAttribute(`data-i18n-${attr}`), args(el)));
      });
    });
  }
  document.addEventListener('DOMContentLoaded', () => apply(document));

  // Switches language by saving the choice and reloading, so every text
  // (built when the page loads) is in the new language. A page can hook in:
  //   I18N.confirmLeave = () => …   return false to cancel (a game asks
  //                                 before abandoning a running mission)
  //   I18N.beforeReload = () => …   e.g. the platform remembers the open
  //                                 game, so it reopens after the reload
  // A game inside the platform's game window asks the platform to reload,
  // so the platform's own text changes too.
  function setLanguage(code) {
    document.querySelectorAll('.lang-menu').forEach(menu => { menu.hidden = true; });
    if (!LANGUAGES[code] || code === lang) return;
    if (I18N.confirmLeave && !I18N.confirmLeave()) return;
    if (window.parent !== window) {
      const ownOrigin = location.protocol === 'file:' ? '*' : location.origin;
      window.parent.postMessage({ type: 'iq_set_language', code }, ownOrigin);
      return;
    }
    try { localStorage.setItem(STORE_KEY, code); } catch (e) {}
    if (I18N.beforeReload) I18N.beforeReload();
    const url = new URL(location.href);
    url.searchParams.delete('lang');
    location.href = url.toString();
  }

  // A <select> of the finished languages, or '' when there is only one.
  function pickerHtml() {
    const codes = Object.keys(LANGUAGES);
    if (codes.length < 2) return '';
    // A dropdown of our own (not a <select>, whose options can't show the
    // flag pictures): each language with its flag. Same list as the
    // header flag button's.
    const cur = LANGUAGES[lang] ? lang : 'en';
    const items = codes.map(c =>
      `<button type="button" class="lang-option${c === cur ? ' current' : ''}" onclick="I18N.setLanguage('${c}')" lang="${c}">` +
      `<span class="lang-flag">${flagSvg(c)}</span>${LANGUAGES[c].name}</button>`).join('');
    return `<div class="lang-switch lang-picker"><button type="button" class="language-select" ` +
      `onclick="I18N.toggleFlagMenu(event)" aria-label="${t('settings.language')}" aria-haspopup="true" aria-expanded="false">` +
      `<span class="lang-flag">${flagSvg(cur)}</span>${LANGUAGES[cur].name}</button>` +
      `<div class="lang-menu" role="menu" hidden>${items}</div></div>`;
  }

  // Header button: the current language's flag. It opens a small list of
  // the languages.
  function flagButtonHtml() {
    const codes = Object.keys(LANGUAGES);
    if (codes.length < 2) return '';
    const cur = LANGUAGES[lang] ? lang : 'en';
    const label = t('settings.language') + ': ' + LANGUAGES[cur].name;
    const items = codes.map(c =>
      `<button type="button" class="lang-option${c === cur ? ' current' : ''}" onclick="I18N.setLanguage('${c}')" lang="${c}">` +
      `<span class="lang-flag">${flagSvg(c)}</span>${LANGUAGES[c].name}</button>`).join('');
    return `<div class="lang-switch"><button type="button" class="menu-btn icon-only lang-btn" id="lang-trigger" ` +
      `onclick="I18N.toggleFlagMenu(event)" title="${label}" aria-label="${label}" aria-haspopup="true" aria-expanded="false">` +
      `<span class="lang-flag">${flagSvg(cur)}</span></button><div class="lang-menu" role="menu" hidden>${items}</div></div>`;
  }
  function toggleFlagMenu(ev) {
    ev.stopPropagation();
    const btn = ev.currentTarget, menu = btn.nextElementSibling;
    const open = menu.hidden;
    menu.hidden = !open;
    btn.setAttribute('aria-expanded', String(open));
    if (open) {
      const close = e => {
        if (menu.contains(e.target)) return;
        menu.hidden = true; btn.setAttribute('aria-expanded', 'false');
        document.removeEventListener('click', close, true);
      };
      document.addEventListener('click', close, true);
    }
  }

  window.I18N = { lang, languages: LANGUAGES, t, logo, apply, setLanguage, pickerHtml, flagButtonHtml, toggleFlagMenu };
  window.t = t;
})();
