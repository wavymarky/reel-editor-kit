/* Effects library for brand-mode reels (UGC mode adds effects/ugc/ugc.js on top).
   Every effect is a function (tl, opts, ctx) that creates its DOM inside #fx and adds
   tweens to the reel's paused GSAP timeline. Times are seconds on the CUT timeline.
   Common opts: at (start), until (end). See effects/README.md for each effect's options. */
(function () {
  // Brand tokens (brand-kit/tokens.css, inlined into the composition by `reel.py build`). tok() reads a CSS custom
  // property off :root and falls back to `dflt` when the token is missing or empty.
  function tok(name, dflt) {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || dflt;
  }
  // Durations in seconds from "120ms" / "0.12s" token values.
  function secs(name, dflt) {
    const m = /^(-?[\d.]+)\s*(ms|s)?$/.exec(tok(name, ""));
    if (!m) return dflt;
    return m[2] === "s" ? parseFloat(m[1]) : parseFloat(m[1]) / 1000;
  }
  // Motion tokens: --dur-fast, --dur-base, --dur-slow, --dur-reveal.
  const DUR = { fast: secs("--dur-fast", 0.12), base: secs("--dur-base", 0.2), slow: secs("--dur-slow", 0.32), reveal: secs("--dur-reveal", 0.48) };
  // Colour tokens, resolved to plain values (GSAP can't tween var() strings).
  const COLOR = {
    accent: () => tok("--accent", "#5CC8FF"),
    accent2: () => tok("--accent-2", "#FF5C8A"),
    ink: () => tok("--ink", "#121316"),
    paper: () => tok("--paper", "#F4F4F1"),
    slate: () => tok("--slate", "#2C3540"),
  };

  // cubic-bezier() as a GSAP ease function (GSAP core has no CSS-bezier parser).
  function bezier(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const sx = (t) => ((ax * t + bx) * t + cx) * t;
    const sy = (t) => ((ay * t + by) * t + cy) * t;
    const dx = (t) => (3 * ax * t + 2 * bx) * t + cx;
    return function (x) {
      if (x <= 0) return 0;
      if (x >= 1) return 1;
      let t = x;
      for (let i = 0; i < 8; i++) {
        const err = sx(t) - x, d = dx(t);
        if (Math.abs(err) < 1e-6 || Math.abs(d) < 1e-6) break;
        t -= err / d;
      }
      let lo = 0, hi = 1;
      for (let i = 0; i < 20 && Math.abs(sx(t) - x) > 1e-6; i++) {
        if (sx(t) < x) lo = t; else hi = t;
        t = (lo + hi) / 2;
      }
      return sy(t);
    };
  }
  // Easing tokens: --ease-standard/out/in/settle as cubic-bezier(); anything else keeps the default curve.
  function easeTok(name, dflt) {
    const m = /^cubic-bezier\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)$/.exec(tok(name, ""));
    return bezier(...(m ? m.slice(1).map(Number) : dflt));
  }
  const EASE = {
    standard: easeTok("--ease-standard", [0.2, 0, 0, 1]),
    out: easeTok("--ease-out", [0.16, 1, 0.3, 1]),
    in: easeTok("--ease-in", [0.4, 0, 1, 1]),
    settle: easeTok("--ease-settle", [0.34, 1.36, 0.64, 1]),
  };

  function node(tag, cls, parent, text) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    if (parent) parent.appendChild(n);
    return n;
  }
  const fx = () => document.getElementById("fx");

  // Shrink a single-line element's font until it fits maxWidth (run after fonts load).
  function fitWidth(el, maxWidth, minPx) {
    let size = parseFloat(getComputedStyle(el).fontSize);
    while (el.scrollWidth > maxWidth && size > minPx) {
      size -= 2;
      el.style.fontSize = size + "px";
    }
    return size;
  }

  // Echo shadow in --accent-2: 3px per 70px of type, no blur.
  function echo(el, sizePx) {
    const o = Math.max(2, Math.round((sizePx * 3) / 70));
    el.style.textShadow = `${o}px ${o}px 0 ${COLOR.accent2()}`;
  }

  // Standard enter/exit for a node. enter: "rise" | "pop" | "fade" | "cut".
  function inOut(tl, el, o, enter = "rise") {
    const at = o.at, until = o.until;
    // Nodes start hidden in CSS. A hide-at-0 plus show-at-0 pair cancels out in GSAP, so only
    // add the explicit hide when the effect starts later.
    if (at > 0) tl.set(el, { autoAlpha: 0 }, 0);
    if (enter === "cut") {
      tl.set(el, { autoAlpha: 1 }, at);
    } else if (enter === "pop") {
      tl.fromTo(el, { autoAlpha: 0, scale: 0.86 }, { autoAlpha: 1, scale: 1, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, at);
    } else if (enter === "fade") {
      tl.fromTo(el, { autoAlpha: 0 }, { autoAlpha: 1, duration: DUR.base, ease: EASE.standard, immediateRender: false }, at);
    } else {
      tl.fromTo(el, { autoAlpha: 0, y: 40 }, { autoAlpha: 1, y: 0, duration: DUR.reveal, ease: EASE.out, immediateRender: false }, at);
    }
    if (until != null) {
      if (o.exit === "cut") tl.set(el, { autoAlpha: 0 }, until);
      else tl.to(el, { autoAlpha: 0, duration: DUR.base, ease: EASE.in }, Math.max(at, until - DUR.base));
    }
  }

  const FX = {};

  /* captions: simple word-timed captions (no box), spoken word highlighted in the accent.
     opts: words [{text,start,end}], maxWords=4, maxChars=26, y=1400 (px, or a CSS length like "62%"), size=50 (px),
     highlight (default --accent; false = none), color (default --paper: base color restored after a word), hide [[a,b],...],
     emphasis [wordIndex,...], lag=0 (s, delays every word), lowerFirst=false, keepCase [...],
     style="classic"|"word"|"yellow"|"sleek"|"sleek-word" (see CAP_STYLES; explicit opts still win) */
  // Caption styles, picked per reel by mood (use one per reel). "word" and "yellow" are the UGC one-word and the
  // yellow TikTok formats in a minimal body-font look (no outline, no caps) instead of the heavy TikTok font.
  const CAP_STYLES = {
    classic: {},
    word: { maxWords: 1, size: 68, y: 1370, highlight: false, cls: "wm-cap-min wm-cap-one" },
    yellow: { maxWords: 3, size: 54, y: 1370, highlight: "#FFE81A", cls: "wm-cap-min" },
    // UGC influencer looks (ugc.css): sentence case, no outline, soft shadow. "sleek" = 3-word line that fills
    // dim -> white as each word is spoken; "sleek-word" = one clean word at a time.
    sleek: { maxWords: 3, maxChars: 22, size: 60, highlight: "#FFFFFF", color: "#FFFFFF", cls: "ugc-cap-sleek" },
    "sleek-word": { maxWords: 1, size: 72, highlight: false, cls: "ugc-cap-sleek ugc-cap-one" },
  };
  FX.captions = function (tl, o) {
    o = Object.assign({}, CAP_STYLES[o.style || "classic"] || {}, o);
    // lag: seconds to delay every caption word after its transcribed start (whisper starts run a little early,
    // and a one-word caption landing exactly on the onset reads as ahead of the voice).
    const lag = o.lag || 0;
    const words = (o.words || []).map((w) => Object.assign({}, w, { start: w.start + lag, end: w.end + lag }));
    const maxWords = o.maxWords || 4, maxChars = o.maxChars || 26;
    const hide = o.hide || [];
    const emph = new Set(o.emphasis || []);
    const clean0 = (t) => t.replace(/[.,](?!\d)|(?<!\d)[.,]|[;"“”]+|:(?!\d)/g, "").trim();  // keeps "$2.93" and "$10,000" intact
    // lowerFirst: true (config "lowercase_first_letter") gives captions a casual all-lowercase-start look ("thats",
    // not "Thats"): each word's first letter is lowercased, except "I"/"I'm"…, words with other capitals (2PM, ChatGPT)
    // and names in `keepCase` (brand names). Off by default.
    const keep = new Set((o.keepCase || []).map((k) => k.toLowerCase()));
    const lowerFirst = (t) => (o.lowerFirst !== true || /^I($|['’])/.test(t) || /.[A-Z]/.test(t) || keep.has(t.toLowerCase()))
      ? t : t.charAt(0).toLowerCase() + t.slice(1);
    const clean = (t) => lowerFirst(clean0(t));

    const chunks = [];
    let cur = [];
    const flush = () => { if (cur.length) chunks.push(cur); cur = []; };
    words.forEach((w, i) => {
      const txt = clean(w.text);
      if (!txt) return;
      const chars = cur.reduce((n, c) => n + c.txt.length + 1, 0) + txt.length;
      const prev = cur[cur.length - 1];
      const gap = prev ? w.start - prev.w.end : 0;
      if (cur.length && (cur.length >= maxWords || chars > maxChars || gap > 0.45)) flush();
      cur.push({ w, i, txt });
      if (/[.?!]$/.test(w.text.trim())) flush();
    });
    flush();

    chunks.forEach((c, ci) => {
      const start = c[0].w.start;
      const lastEnd = c[c.length - 1].w.end;
      const next = chunks[ci + 1];
      let end = next ? Math.min(next[0].w.start, lastEnd + 0.6) : lastEnd + 0.4;
      // A hide range (full-frame card) cuts a caption short instead of dropping it, unless the caption starts inside it.
      const cutBy = hide.find(([h0, h1]) => start < h1 && end > h0);
      if (cutBy) {
        if (start >= cutBy[0] - 0.05) return;
        end = cutBy[0];
      }

      const row = node("div", "wm-node wm-cap" + (o.cls ? " " + o.cls : ""), fx());
      // yAt: [[t0, t1, y], ...] moves captions that start inside a range (e.g. lower during a punch-in, so the
      // word sits between chin and product on every framing).
      const yr = (o.yAt || []).find(([a, b]) => start >= a && start < b);
      const cy = yr ? yr[2] : o.y;
      if (cy != null) row.style.setProperty("--wm-cap-y", typeof cy === "number" ? cy + "px" : cy);
      const box = node("div", "wm-cap-box", row);
      if (o.size) box.style.fontSize = o.size + "px";
      c.forEach((k, j) => {
        const span = node("span", "wm-cap-word" + (emph.has(k.i) ? " wm-em" : ""), box, k.txt);
        const off = j + 1 < c.length ? c[j + 1].w.start : end;
        if (!emph.has(k.i)) {
          // highlight: spoken-word color (--accent by default); false = no per-word highlight.
          if (o.highlight !== false) {
            tl.set(span, { color: o.highlight || COLOR.accent() }, k.w.start);
            tl.set(span, { color: o.color || COLOR.paper() }, off);
          }
        } else {
          tl.fromTo(span, { scale: 1 }, { scale: 1.06, duration: DUR.fast, ease: EASE.out, yoyo: true, repeat: 1, immediateRender: false }, k.w.start);
        }
      });
      if (start > 0) tl.set(row, { autoAlpha: 0 }, 0);
      tl.fromTo(box, { scale: 0.94 }, { scale: 1, duration: DUR.fast, ease: EASE.out, immediateRender: false }, start);
      tl.set(row, { autoAlpha: 1 }, start);
      tl.set(row, { autoAlpha: 0 }, end);
    });
  };

  /* title: display-font line in the accent with an accent-2 echo, optional Lobster word and serif intro label.
     opts: text, script (one Lobster word/short phrase), label, y=420, size=150, card=false|"slate"|"ink", enter */
  function title(tl, o, isCard) {
    const parent = fx();
    let bg = null;
    if (isCard) {
      bg = node("div", "wm-node wm-card-bg" + (o.card === "ink" ? " ink" : ""), parent);
      inOut(tl, bg, { at: o.at, until: o.until, exit: o.exit }, "cut");
    }
    const wrap = node("div", "wm-node wm-title", parent);
    wrap.style.top = (o.y != null ? o.y : isCard ? 700 : 420) + "px";
    if (o.label) node("div", "wm-label", wrap, o.label);
    let scriptEl = null;
    if (o.script) {
      scriptEl = node("div", "wm-script", wrap, o.script);
      if (o.scriptSize) scriptEl.style.fontSize = o.scriptSize + "px";
    }
    const lines = String(o.text || "").split("\n");
    const antons = lines.map((line) => {
      const a = node("div", "wm-anton", wrap, line);
      if (o.size) a.style.fontSize = o.size + "px";
      return a;
    });
    // Fit each title line to the safe width, then size the echo to the final type.
    const maxW = 1080 - 2 * 90;
    antons.forEach((a) => echo(a, fitWidth(a, maxW, 64)));
    if (scriptEl) echo(scriptEl, parseFloat(getComputedStyle(scriptEl).fontSize));

    if (o.at > 0) tl.set(wrap, { autoAlpha: 0 }, 0);
    tl.set(wrap, { autoAlpha: 1 }, o.at);
    const parts = [...wrap.children];
    parts.forEach((p, i) => {
      tl.fromTo(p, { autoAlpha: 0, y: 36 }, { autoAlpha: 1, y: 0, duration: DUR.reveal, ease: EASE.out, immediateRender: false }, o.at + i * 0.08);
    });
    if (o.until != null) {
      tl.to(wrap, { autoAlpha: 0, duration: DUR.base, ease: EASE.in }, Math.max(o.at, o.until - DUR.base));
    }
  }
  FX["label-title"] = (tl, o) => title(tl, o, false);
  FX["title-card"] = (tl, o) => title(tl, Object.assign({ card: "slate" }, o), true);

  /* setup-payoff: one sentence split into a small setup line, one big payoff word or number, and an optional
     small aside ("one got" / "7× more views" / "can you see why?"). Words blur in one at a time.
     font: "helv" (default; a good all-round choice for hooks and mid-video titles) | "serif" (--font-serif) | "sans" (--font-display, sentence case) |
     "helv" (Helvetica Neue Bold + Instrument Serif Italic *word*) | "interblack" (Inter Black + Cormorant Garamond
     Light Italic *word*, stand-in for Apple Garamond Light Italic) | "playmont" (line 1 Playfair Display with italic
     *word*, line 2 Montserrat ExtraBold caps) |
     "pair" (Fredoka caps pill setup + Fraunces Italic payoff) | "pairmix" (Fredoka caps payoff, *word* in Fraunces Italic) | "display" (Playfair Display) |
     "brand" (--font-display caps in the accent, accent-2 echo). accent "text"|"marker"|"swipe"|"italic", color (default --accent).
     Wrap a payoff word in *stars* to colour it with the accent. opts: setup, payoff ("\n" for a second line), aside, font, y=420,
     size=150 (payoff px), reveal="blur"|"rise", stagger=0.07 (s between setup words), payoffAt, asideAt */
  FX["setup-payoff"] = function (tl, o) {
    const font = o.font || "helv";
    // accent: how the *starred* word is coloured. "text" (coloured type) | "marker" (colour block behind it) | "swipe" (tilted highlighter stroke) |
    // "italic" (Playfair Display italic in the colour). color: accent colour (default --accent).
    // Plain coloured word by default; keep the highlighter swipe for one power word (e.g. in the hook) so it stays special.
    const accent = o.accent || "text";
    const wrap = node("div", "wm-node wm-sp wm-sp-" + font + " wm-sp-acc-" + accent, fx());
    wrap.style.top = (o.y != null ? o.y : 420) + "px";
    if (o.color) wrap.style.setProperty("--wm-sp-acc", o.color);
    if (o.keyBold) wrap.classList.add("wm-sp-keybold");  // the *starred* word in upright Helvetica Bold (no italic serif)
    const stag = o.stagger != null ? o.stagger : 0.07;
    // bg: "paper" | "ink" | "glass" puts a TikTok-style block behind each line. _word_ = colour pop (`pop`, default green).
    if (o.bg) wrap.classList.add("wm-sp-bg", "wm-sp-bg-" + o.bg);
    if (o.pop) wrap.style.setProperty("--wm-sp-pop", o.pop);
    if (o.markerInk) wrap.style.setProperty("--wm-sp-mink", o.markerInk);  // text colour of the "marker" word
    const words = (el, text) => String(text || "").split(/\s+/).filter(Boolean).map((t) => {
      const acc = /^\*.+\*[.,!?]?$/.test(t);
      const pop = /^_.+_[.,!?]?$/.test(t);
      const w = node("span", "wm-sp-word" + (acc ? " acc" : "") + (pop ? " pop" : ""), el, t.replace(/[*_]/g, ""));
      el.appendChild(document.createTextNode(" "));
      return w;
    });
    const setup = o.setup ? words(node("div", "wm-sp-setup", wrap), o.setup) : [];
    if (o.setupSize && setup.length) setup[0].parentNode.style.fontSize = o.setupSize + "px";
    // payoff: "\n" splits it into lines; each line shrinks on its own to the safe width.
    const pay = [];
    String(o.payoff || "").split("\n").forEach((line, li) => {
      const payEl = node("div", "wm-sp-payoff wm-sp-l" + (li + 1), wrap);
      pay.push(...words(payEl, font === "brand" ? line.toUpperCase() : line));
      if (o.size) payEl.style.fontSize = o.size + "px";
      const size = fitWidth(payEl, 1080 - 2 * 90, 64);
      if (font === "brand") echo(payEl, size);
    });
    const aside = o.aside ? words(node("div", "wm-sp-aside", wrap), o.aside) : [];

    // Each word fades up out of a blur; the payoff lands a beat after the setup, the aside after that.
    const blur = o.reveal !== "rise";
    const show = (w, t, big) => tl.fromTo(w,
      { autoAlpha: 0, y: big ? 24 : 14, filter: blur ? `blur(${big ? 18 : 10}px)` : "blur(0px)" },
      { autoAlpha: 1, y: 0, filter: "blur(0px)", duration: DUR.reveal, ease: EASE.out, immediateRender: false }, t);
    setup.forEach((w, i) => show(w, o.at + i * stag, false));
    const payAt = o.payoffAt != null ? o.payoffAt : o.at + setup.length * stag + (setup.length ? 0.18 : 0);
    pay.forEach((w, i) => show(w, payAt + i * stag * 1.6, true));
    const asideAt = o.asideAt != null ? o.asideAt : payAt + pay.length * stag * 1.6 + 0.3;
    aside.forEach((w, i) => show(w, asideAt + i * stag, false));
    [...setup, ...pay, ...aside].forEach((w) => tl.set(w, { autoAlpha: 0 }, 0));
    // bg: each line's block pops in with its first word, so no empty block shows ahead of the text.
    if (o.bg) {
      const firstAt = new Map();
      setup.forEach((w, i) => firstAt.has(w.parentNode) || firstAt.set(w.parentNode, o.at + i * stag));
      pay.forEach((w, i) => firstAt.has(w.parentNode) || firstAt.set(w.parentNode, payAt + i * stag * 1.6));
      aside.forEach((w, i) => firstAt.has(w.parentNode) || firstAt.set(w.parentNode, asideAt + i * stag));
      firstAt.forEach((t, line) => {
        tl.set(line, { autoAlpha: 0 }, 0);
        tl.fromTo(line, { autoAlpha: 0, scaleX: 0.85 }, { autoAlpha: 1, scaleX: 1, duration: DUR.base, ease: EASE.out, immediateRender: false }, t);
      });
    }
    inOut(tl, wrap, o, "cut");
  };

  /* timecode: running counter HH:MM:SS:FF (or a custom count) that ticks with the reel.
     opts: y=660, from=0 (seconds shown at `at`), rate=1, fps=30, label */
  FX.timecode = function (tl, o) {
    const el = node("div", "wm-node wm-timecode", fx());
    el.style.top = (o.y != null ? o.y : 660) + "px";
    const fps = o.fps || 30, rate = o.rate || 1, from = o.from || 0;
    const pad = (n) => String(n).padStart(2, "0");
    const fmt = (s) => {
      const f = Math.floor((s % 1) * fps), t = Math.floor(s);
      return `${pad(Math.floor(t / 3600))}:${pad(Math.floor(t / 60) % 60)}:<b>${pad(t % 60)}:${pad(f)}</b>`;
    };
    const span = (o.until != null ? o.until : o.at + 5) - o.at;
    const state = { v: from };
    el.innerHTML = (o.label ? o.label + " " : "") + fmt(from);
    tl.to(state, {
      v: from + span * rate, duration: span, ease: "none",
      onUpdate: () => { el.innerHTML = (o.label ? o.label + " " : "") + fmt(state.v); },
    }, o.at);
    inOut(tl, el, o, "fade");
  };

  /* struck-icon: app icon tiles that get an accent-2 strike-through.
     opts: icons [{name, src?, letters?}], y=520, strikeAt (default at+0.35), stagger=0.12 */
  FX["struck-icon"] = function (tl, o) {
    const row = node("div", "wm-node wm-icons", fx());
    row.style.top = (o.y != null ? o.y : 520) + "px";
    const strikeAt = o.strikeAt != null ? o.strikeAt : o.at + 0.35;
    const stag = o.stagger != null ? o.stagger : 0.12;
    (o.icons || []).forEach((ic, i) => {
      const box = node("div", "wm-icon", row);
      const tile = node("div", "wm-icon-tile", box);
      if (ic.src) { const img = node("img", null, tile); img.src = ic.src; }
      else node("div", "wm-icon-letters", tile, ic.letters || (ic.name || "?").slice(0, 2));
      if (ic.name) node("div", "wm-icon-name", box, ic.name);
      const strike = node("div", "wm-strike", box);
      tl.fromTo(box, { autoAlpha: 0, scale: 0.8 }, { autoAlpha: 1, scale: 1, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, o.at + i * stag);
      tl.fromTo(strike, { scaleX: 0, rotation: -18 }, { scaleX: 1, rotation: -18, duration: DUR.base, ease: EASE.out, immediateRender: false }, strikeAt + i * stag);
      tl.set(box, { autoAlpha: 0 }, 0);
      tl.set(strike, { scaleX: 0, rotation: -18 }, 0);
    });
    inOut(tl, row, Object.assign({}, o), "cut");
  };

  /* comment-card: Instagram-style comment bubble.
     opts: user, text, ago="2h", likes, avatar (img src) or initial, y=860 (clear of the caption band) */
  FX["comment-card"] = function (tl, o) {
    const card = node("div", "wm-node wm-comment", fx());
    card.style.top = (o.y != null ? o.y : 860) + "px";
    if (o.zoom) card.style.zoom = o.zoom;  // bigger card without touching the transform GSAP animates
    const av = node("div", "wm-avatar", card);
    if (o.avatar) { const img = node("img", null, av); img.src = o.avatar; }
    else av.textContent = (o.initial || o.user || "?").replace(/^@/, "").slice(0, 1).toUpperCase();
    const body = node("div", "wm-comment-body", card);
    const user = node("div", "wm-comment-user", body, o.user || "");
    node("span", null, user, o.ago || "2h");
    node("div", "wm-comment-text", body, o.text || "");
    node("div", "wm-comment-meta", body, "Reply");
    const heart = node("div", "wm-heart", card);
    heart.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 21s-7.5-4.6-9.3-9.2C1.4 8.4 3.6 5 7 5c2 0 3.3 1.1 5 3 1.7-1.9 3-3 5-3 3.4 0 5.6 3.4 4.3 6.8C19.5 16.4 12 21 12 21z"/></svg>';
    if (o.likes != null) node("div", null, heart, String(o.likes));
    inOut(tl, card, o, "rise");
  };

  /* growth-chart: glowing bar chart on a dark-blue grid panel; bars grow left to right while a green arrow line climbs
     over them (the "stats skyrocketing" look). opts: y=300, width=860, height=820, bars=9, drawAt=at+0.2, drawDur=1.8 */
  FX["growth-chart"] = function (tl, o) {
    const W = o.width || 860, H = o.height || 820, n = o.bars || 9;
    const row = node("div", "wm-node wm-growth-row", fx());
    row.style.top = (o.y != null ? o.y : 300) + "px";
    const panel = node("div", "wm-growth", row);
    panel.style.width = W + "px"; panel.style.height = H + "px";
    const pad = 70, gw = W - pad * 2, gh = H - pad * 2, bw = gw / n * 0.62;
    let grid = "", bars = "", pts = [];
    for (let i = 1; i <= 8; i++) grid += `<line x1="${pad}" x2="${W - pad}" y1="${pad + gh * i / 8}" y2="${pad + gh * i / 8}"/>`;
    for (let i = 0; i < n; i++) {
      const h = gh * (0.12 + 0.83 * Math.pow((i + 1) / n, 1.7));
      const x = pad + (i + 0.5) * gw / n - bw / 2;
      bars += `<rect class="b" x="${x}" y="${pad + gh - h}" width="${bw}" height="${h}" rx="3"/>`;
      pts.push([pad + (i + 0.5) * gw / n, Math.max(pad * 0.9, pad + gh - h - 40 - i * 6)]);
    }
    const d = "M" + pts.map((p) => p.join(",")).join(" L");
    const [ex, ey] = pts[n - 1], [px, py] = pts[n - 2];
    const ang = Math.atan2(ey - py, ex - px) * 180 / Math.PI;
    panel.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">
      <g class="grid">${grid}<line class="axis" x1="${pad}" x2="${pad}" y1="${pad}" y2="${pad + gh}"/></g>
      <g class="bars">${bars}</g>
      <path class="line" d="${d}"/>
      <polygon class="head" points="0,-22 34,0 0,22" transform="translate(${ex},${ey}) rotate(${ang})"/></svg>`;
    const drawAt = o.drawAt != null ? o.drawAt : o.at + 0.2, dd = o.drawDur || 1.8;
    panel.querySelectorAll("rect.b").forEach((r, i) => {
      tl.fromTo(r, { scaleY: 0, transformOrigin: "50% 100%" }, { scaleY: 1, duration: 0.35, ease: EASE.out, immediateRender: true }, drawAt + i * dd / n);
    });
    const line = panel.querySelector("path.line"), len = line.getTotalLength ? line.getTotalLength() : 1600;
    tl.fromTo(line, { strokeDasharray: len, strokeDashoffset: len }, { strokeDashoffset: 0, duration: dd, ease: "power1.in", immediateRender: true }, drawAt + 0.15);
    const head = panel.querySelector(".head");
    tl.fromTo(head, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.12, immediateRender: true }, drawAt + 0.15 + dd);
    inOut(tl, row, o, "pop");
  };

  /* flag-pop: a round bubble (a flag, a logo, an emoji) that pops in with an overshoot and a ring burst.
     opts: src (image filled into the circle, e.g. a flag SVG/PNG; reel.py links it into media/) or text (emoji or
     1-3 characters on an --accent fill), x=540 (centre), y=520 (centre), size=300 */
  FX["flag-pop"] = function (tl, o) {
    const S = o.size || 300;
    const el = node("div", "wm-node wm-flag", fx());
    el.style.left = (o.x != null ? o.x : 540) - S / 2 + "px";
    el.style.top = (o.y != null ? o.y : 520) - S / 2 + "px";
    el.style.width = el.style.height = S + "px";
    const disc = node("div", "wm-flag-disc", el);
    if (o.src) { const img = node("img", null, disc); img.src = o.src; img.alt = ""; }
    else { disc.style.background = o.color || COLOR.accent(); node("span", null, disc, o.text || "★").style.fontSize = Math.round(S * 0.46) + "px"; }
    node("div", "ring", el);
    tl.set(el, { autoAlpha: 0 }, 0);
    tl.fromTo(el, { autoAlpha: 0, scale: 0.2 }, { autoAlpha: 1, scale: 1, duration: 0.45, ease: "back.out(2.2)", immediateRender: false }, o.at);
    const ring = el.querySelector(".ring");
    tl.fromTo(ring, { scale: 0.9, opacity: 0.9 }, { scale: 1.6, opacity: 0, duration: 0.5, ease: EASE.out, immediateRender: false }, o.at + 0.05);
    if (o.until != null) tl.to(el, { autoAlpha: 0, scale: 0.6, duration: DUR.base, ease: EASE.in }, o.until - DUR.base);
  };

  /* gift-pop: wrapped gift boxes pop in one after another with a bounce and a few confetti bits (gifting season).
     opts: y=560, label (small line under the boxes), stagger=0.18, colors [[box, ribbon], ...] */
  FX["gift-pop"] = function (tl, o) {
    const row = node("div", "wm-node wm-gifts", fx());
    row.style.top = (o.y != null ? o.y : 560) + "px";
    const line = node("div", "wm-gifts-row", row);
    const cols = o.colors || [["#E63946", "#FFD166"], ["#2A9D8F", "#F1FAEE"], ["#F4A261", "#E63946"]];
    const sizes = [190, 240, 170];
    const boxes = cols.map((c, i) => {
      const b = node("div", "wm-gift", line);
      const w = sizes[i % sizes.length];
      b.style.width = w + "px"; b.style.height = w + "px";
      b.innerHTML = `<svg viewBox="0 0 100 100"><rect x="8" y="34" width="84" height="62" rx="4" fill="${c[0]}"/>
        <rect x="4" y="24" width="92" height="18" rx="3" fill="${c[0]}" stroke="rgba(0,0,0,.12)" stroke-width="2"/>
        <rect x="44" y="24" width="12" height="72" fill="${c[1]}"/><rect x="4" y="30" width="92" height="7" fill="${c[1]}" opacity=".0"/>
        <path d="M50 24 C38 4 18 10 30 22 C36 27 46 25 50 24 C54 25 64 27 70 22 C82 10 62 4 50 24Z" fill="${c[1]}"/></svg>`;
      return b;
    });
    const label = o.label ? node("div", "wm-gifts-label", row, o.label) : null;
    const st = o.stagger != null ? o.stagger : 0.18;
    boxes.forEach((b, i) => {
      tl.set(b, { autoAlpha: 0 }, 0);
      tl.fromTo(b, { autoAlpha: 0, scale: 0.2, y: 60, rotation: (i - 1) * 14 }, { autoAlpha: 1, scale: 1, y: 0, rotation: (i - 1) * 6, duration: 0.45, ease: "back.out(2.4)", immediateRender: false }, o.at + i * st);
      tl.to(b, { y: -10, duration: 0.35, ease: "sine.inOut", yoyo: true, repeat: 3, immediateRender: false }, o.at + i * st + 0.45);
    });
    if (label) { tl.set(label, { autoAlpha: 0 }, 0); tl.fromTo(label, { autoAlpha: 0, y: 14 }, { autoAlpha: 1, y: 0, duration: DUR.reveal, ease: EASE.out, immediateRender: false }, o.at + boxes.length * st + 0.1); }
    inOut(tl, row, o, "cut");
  };

  /* money-rain: green dollar bills fall through the frame (sales "raining in"). Deterministic: a seeded generator
     places every bill, so renders match previews.
     opts: count=26, dur=2.6 (seconds each bill takes to fall), spread (seconds over which bills start; default until-at-dur) */
  FX["money-rain"] = function (tl, o) {
    const wrap = node("div", "wm-node wm-rain", fx());
    let seed = 7;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
    const n = o.count || 26, dur = o.dur || 2.6;
    const spread = o.spread != null ? o.spread : Math.max(0.3, (o.until - o.at) - dur);
    for (let i = 0; i < n; i++) {
      const bill = node("div", "wm-bill" + (o.src ? " img" : ""), wrap);
      if (o.src) { const im = node("img", null, bill); im.src = o.src; im.alt = ""; } else node("span", null, bill, "$");
      // x: spread evenly across the width
      const x = ((i * 7) % n) / n * 1000 + rnd() * 120 - 100, w = 150 + rnd() * 70, start = o.at + (i / n) * spread + rnd() * 0.15;
      bill.style.left = x + "px";
      bill.style.width = w + "px";
      bill.style.height = w * (o.src ? 0.415 : 0.46) + "px";
      const r0 = rnd() * 80 - 40, r1 = r0 + (rnd() * 160 - 80);
      tl.set(bill, { autoAlpha: 0 }, 0);
      tl.fromTo(bill, { y: -260, rotation: r0, rotationX: rnd() * 60, autoAlpha: 1 },
        { y: 2150, rotation: r1, rotationX: 300 + rnd() * 200, duration: dur * (0.8 + rnd() * 0.4), ease: "none", immediateRender: false }, start);
    }
    inOut(tl, wrap, o, "cut");
  };

  /* card-pop: pops in a floating B-roll card (a reel.json broll item with "card": true) on its start, and out at its end.
     opts: target (the broll wrap id, e.g. "broll-0-wrap") */
  FX["card-pop"] = function (tl, o) {
    const el = document.getElementById(o.target);
    if (!el) return;
    tl.set(el, { autoAlpha: 0 }, 0);
    tl.fromTo(el, { autoAlpha: 0, scale: 0.82, y: 40 }, { autoAlpha: 1, scale: 1, y: 0, duration: DUR.slow, ease: EASE.settle || EASE.out, immediateRender: false }, o.at);
    if (o.until != null) tl.to(el, { autoAlpha: 0, scale: 0.9, duration: DUR.base, ease: EASE.in }, o.until - DUR.base);
  };

  /* image-card: product still on a paper card with a 2px accent-2 border and a body-font caption line.
     opts: src, caption, y=380, width=640 (px), bare (transparent PNG, no frame), clean (rounded screenshot, soft shadow) */
  FX["image-card"] = function (tl, o) {
    const row = node("div", "wm-node wm-image-row", fx());
    row.style.top = (o.y != null ? o.y : 380) + "px";
    const card = node("div", "wm-image-card" + (o.bare ? " bare" : "") + (o.clean ? " clean" : ""), row);  // bare: transparent PNG, no card frame; clean: rounded screenshot, soft shadow
    card.style.width = (o.width || 640) + "px";
    const img = node("img", null, card);
    img.src = o.src;
    img.alt = "";
    if (o.caption) node("div", "wm-image-caption", card, o.caption);
    inOut(tl, row, o, "pop");
  };

  /* cta-card: end-of-reel call to action, e.g. Comment "EDIT" and I'll send you the walkthrough.
     opts: keyword, text (use {keyword} where the keyword goes), y=360 */
  FX["cta-card"] = function (tl, o) {
    const row = node("div", "wm-node wm-cta", fx());
    row.style.top = (o.y != null ? o.y : 360) + "px";
    const box = node("div", "wm-cta-box" + (o.plain ? " plain" : ""), row);  // plain: no box, keyword in yellow
    const kw = (o.keyword || "").toUpperCase();
    const text = o.text || 'Comment {keyword} and I’ll send it to you';
    const [pre, post] = text.split("{keyword}");
    box.append(document.createTextNode(pre || ""));
    node("b", null, box, `“${kw}”`);
    box.append(document.createTextNode(post || ""));
    inOut(tl, row, o, "pop");
  };

  /* punch: camera punch-in on the talking head (hard cut by default, like a second angle).
     opts: scale=1.18, origin="50% 35%" (eyes), smooth=false, push (s: slow push-in over this long, hard cut back),
     pull (s: hold `scale` from `at`, then ease out to 1 over this long, landing on `until`: an animated zoom-out reveal),
     out (s: zoom out from `scale` to 1 starting on the first frame, decelerating; a strong UGC opener) */
  FX.punch = function (tl, o) {
    const cam = document.getElementById("cam");
    const s = o.scale || 1.18, origin = o.origin || "50% 35%";
    if (o.out) {  // zoom-out that starts on its first frame and slows as it lands
      tl.fromTo(cam, { scale: s, transformOrigin: origin }, { scale: 1, duration: o.out, ease: "power2.out" }, o.at);
    } else if (o.pull) {
      // fromTo, not set + to: a zero-length set at t=0 never fires when the renderer seeks, so the hold is the
      // tween's own start value (rendered immediately) and the ease-out keeps it until `until - pull`.
      tl.fromTo(cam, { scale: s, transformOrigin: origin }, { scale: s, duration: Math.max(0.001, o.until - o.pull - o.at), ease: "none" }, o.at);
      tl.to(cam, { scale: 1, duration: o.pull, ease: "power2.inOut" }, o.until - o.pull);
    } else if (o.push) {
      tl.set(cam, { scale: 1, transformOrigin: origin }, o.at);
      tl.to(cam, { scale: s, duration: o.push, ease: "none" }, o.at);
      tl.set(cam, { scale: 1 }, o.until);
    } else if (o.smooth) {
      tl.to(cam, { scale: s, transformOrigin: origin, duration: DUR.slow, ease: EASE.standard }, o.at);
      tl.to(cam, { scale: 1, duration: DUR.slow, ease: EASE.standard }, o.until);
    } else {
      tl.set(cam, { scale: s, transformOrigin: origin }, o.at);
      tl.set(cam, { scale: 1 }, o.until);
    }
  };

  /* focus: the shot dims and blurs behind whatever graphic is on screen, then comes back. Pair it with a title or
     stat over the same window. opts: blur=14 (px), dim=0.45 (brightness), fade=DUR.slow */
  FX.focus = function (tl, o) {
    const cam = document.getElementById("cam");
    const blur = o.blur != null ? o.blur : 14, dim = o.dim != null ? o.dim : 0.45, fade = o.fade || DUR.slow;
    tl.set(cam, { filter: "blur(0px) brightness(1)" }, 0);
    tl.to(cam, { filter: `blur(${blur}px) brightness(${dim})`, duration: fade, ease: EASE.standard }, o.at);
    if (o.until != null) tl.to(cam, { filter: "blur(0px) brightness(1)", duration: fade, ease: EASE.standard }, o.until - fade);
  };

  /* stat: a number that counts up on its word, with an optional prefix/suffix and a label that lands after it.
     Helvetica Neue Bold number, suffix in Instrument Serif Italic in the accent, small Helvetica label.
     opts: value, from=0, decimals=0, prefix, suffix (e.g. "K+"), label, countAt=at, countDur=0.9, labelAt, y=640, size=240 */
  FX.stat = function (tl, o) {
    const wrap = node("div", "wm-node wm-stat", fx());
    wrap.style.top = (o.y != null ? o.y : 640) + "px";
    const row = node("div", "wm-stat-row", wrap);
    if (o.size) row.style.fontSize = o.size + "px";
    if (o.money) row.classList.add("money");  // looser tracking for dollar amounts
    if (o.glow) row.style.textShadow = `0 0 18px ${o.color || "#fff"}, 0 0 42px ${o.color || "#fff"}`;  // neon look
    if (o.color) row.style.color = o.color;  // e.g. money green "#3DDC84", red "#FF4B4B" for a $0
    if (o.icon === "eye") {  // a views counter: eye icon before the number
      const ic = node("span", "wm-stat-icon", row);
      ic.innerHTML = '<svg viewBox="0 0 64 40"><path d="M2 20 Q32 -6 62 20 Q32 46 2 20Z" fill="none" stroke="currentColor" stroke-width="5"/><circle cx="32" cy="20" r="9" fill="currentColor"/></svg>';
    }
    if (o.prefix) node("span", "wm-stat-fix", row, o.prefix);
    const num = node("span", "wm-stat-num", row);
    if (o.suffix) node("span", "wm-stat-suffix" + (o.suffixPlain ? " plain" : ""), row, o.suffix);
    const label = o.label ? node("div", "wm-stat-label", wrap, o.label) : null;
    const from = o.from || 0, to = o.value || 0, dec = o.decimals || 0;
    const fmt = (v) => v.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec });
    const state = { v: from };
    num.textContent = fmt(from);
    const countAt = o.countAt != null ? o.countAt : o.at;
    tl.to(state, { v: to, duration: o.countDur || 0.9, ease: EASE.out, onUpdate: () => { num.textContent = fmt(state.v); } }, countAt);
    tl.fromTo(row, { autoAlpha: 0, y: 30, filter: "blur(14px)" },
      { autoAlpha: 1, y: 0, filter: "blur(0px)", duration: DUR.reveal, ease: EASE.out, immediateRender: false }, o.at);
    if (label) {
      tl.set(label, { autoAlpha: 0 }, 0);
      tl.fromTo(label, { autoAlpha: 0, y: 16 }, { autoAlpha: 1, y: 0, duration: DUR.reveal, ease: EASE.out, immediateRender: false },
        o.labelAt != null ? o.labelAt : countAt + 0.6);
    }
    if (o.pop) {  // a small bounce when the count lands
      const end = countAt + (o.countDur || 0.9);
      tl.fromTo(row, { scale: 1 }, { scale: 1.12, duration: 0.12, ease: EASE.out, yoyo: true, repeat: 1, immediateRender: false }, end);
    }
    if (o.at > 0) tl.set(row, { autoAlpha: 0 }, 0);
    inOut(tl, wrap, o, "cut");
  };

  /* scene: a "mood picture" beat without generated images (the AE-folder cutaways): the shot is graded to an emotion
     colour, pushed in slowly, and dressed with light (spotlight rays, orbit lines, stars, light leak, grain). List it
     BEFORE the kinetic/stat on top of it (DOM order = stacking). Don't overlap it with `focus` (both use the camera filter).
     look: "blue" (grind, focus) | "green" (easy, calm) | "red" (hard, pain) | "mono" (alone, lost) | "warm" (win; "gold" is an alias) |
     "cold" (sad, teal haze). decor: any of "rays", "orbit", "stars", "leak", "grain" (default per look).
     opts: look, decor, push=1.08 (slow zoom over the beat), flash=true (a 2-frame white flash on the cut) */
  const LOOKS = {
    blue: { filter: "grayscale(1) contrast(1.35) brightness(0.95)", tint: "#1F4DFF", decor: ["orbit", "stars"] },
    green: { filter: "grayscale(1) contrast(1.2) brightness(1.05)", tint: "#2FBF4A", decor: ["stars", "leak"] },
    red: { filter: "grayscale(1) contrast(1.5) brightness(0.7)", tint: null, decor: ["rays", "grain"] },
    mono: { filter: "grayscale(1) contrast(1.45) brightness(0.75)", tint: null, decor: ["rays", "grain"] },
    warm: { filter: "sepia(0.6) saturate(1.4) contrast(1.15) brightness(0.9)", tint: null, decor: ["leak", "grain"] },
    cold: { filter: "grayscale(0.6) contrast(1.2) brightness(0.85) hue-rotate(160deg) saturate(1.6)", tint: null, decor: ["leak", "grain"] },
  };
  FX.scene = function (tl, o) {
    const name = o.look === "gold" ? "warm" : (o.look || "blue");
    const look = LOOKS[name] || LOOKS.blue;
    const cam = document.getElementById("cam");
    const wrap = node("div", "wm-node wm-scene look-" + name, fx());
    if (look.tint) node("div", "wm-scene-tint", wrap).style.background = look.tint;
    (o.decor || look.decor).forEach((d) => {
      const el = node("div", "wm-scene-" + d, wrap);
      if (d === "orbit") {
        el.innerHTML = '<svg viewBox="0 0 1080 1920"><circle cx="540" cy="1180" r="520"/><circle cx="540" cy="1180" r="360"/>' +
          '<line x1="540" y1="660" x2="1080" y2="0"/><line x1="20" y1="1180" x2="0" y2="1920"/></svg>';
        tl.fromTo(el, { rotation: -6 }, { rotation: 4, duration: o.until - o.at, ease: "none", immediateRender: false }, o.at);
      }
      if (d === "stars") {
        [[180, 420], [860, 360], [760, 900], [260, 1050], [940, 1320], [120, 1500], [620, 260]].forEach(([x, y], i) => {
          const s = node("i", null, el);
          s.style.left = x + "px"; s.style.top = y + "px";
          tl.fromTo(s, { opacity: 0.2, scale: 0.6 }, { opacity: 1, scale: 1.2, duration: 0.5, yoyo: true, repeat: 3, ease: "sine.inOut", immediateRender: false }, o.at + i * 0.13);
        });
      }
      if (d === "leak") tl.fromTo(el, { xPercent: -30, opacity: 0.35 }, { xPercent: 25, opacity: 0.7, duration: o.until - o.at, ease: "none", immediateRender: false }, o.at);
      if (d === "rays") tl.fromTo(el, { opacity: 0.55 }, { opacity: 0.9, duration: (o.until - o.at) / 2, yoyo: true, repeat: 1, ease: "sine.inOut", immediateRender: false }, o.at);
    });
    // Grade the camera for the beat (hard cut in and out) and push in slowly.
    tl.set(cam, { filter: "none" }, 0);
    tl.set(cam, { filter: look.filter }, o.at);
    tl.set(cam, { filter: "none" }, o.until);
    const push = o.push != null ? o.push : 1.08;
    if (push !== 1) {
      tl.fromTo(cam, { scale: 1 }, { scale: push, duration: o.until - o.at, ease: "none", immediateRender: false }, o.at);
      tl.set(cam, { scale: 1 }, o.until);
    }
    if (o.flash !== false) {
      const f = node("div", "wm-node wm-scene-flash", fx());
      tl.set(f, { autoAlpha: 0 }, 0);
      tl.fromTo(f, { autoAlpha: 0.85 }, { autoAlpha: 0, duration: 0.12, ease: "none", immediateRender: false }, o.at);
    }
    inOut(tl, wrap, o, "cut");
  };

  /* kinetic: a spoken phrase laid out like a poster (the "AE folder" look). Small Helvetica Neue for the filler words,
     *word* = big Instrument Serif Italic, #WORD# = big Helvetica Neue Bold caps; both glow in the emotion colour.
     "\n" breaks lines. Each word blurs in when it's spoken: words are matched in order to the transcript inside
     [at, until] (unmatched words follow the previous one by `stagger`).
     opts: text, color (default --accent; an emotion colour, e.g. red #FF4B4B hard, green #6CFF7A easy, blue #3D7BFF grind),
     y=640, small=46, big=150, glow=true, ink (dark small words, for bright shots), tilt (deg, 3D lean of the whole block), stagger=0.12 */
  FX.kinetic = function (tl, o) {
    const wrap = node("div", "wm-node wm-kin" + (o.glow === false ? "" : " glow") + (o.ink ? " ink" : ""), fx());
    wrap.style.top = (o.y != null ? o.y : 640) + "px";
    if (o.color) wrap.style.setProperty("--kin-c", o.color);
    if (o.small) wrap.style.setProperty("--kin-small", o.small + "px");
    if (o.big) wrap.style.setProperty("--kin-big", o.big + "px");
    const inner = node("div", "wm-kin-inner", wrap);
    if (o.tilt) inner.style.transform = `perspective(1200px) rotateY(${o.tilt}deg) rotateX(${o.tilt / 3}deg)`;
    const norm = (t) => String(t).toLowerCase().replace(/[^a-z0-9']/g, "");
    const spoken = WORDS.filter((w) => w.start >= o.at - 0.3 && w.start < (o.until != null ? o.until : o.at + 5));
    let k = 0, last = o.at - (o.stagger || 0.12);
    const els = [];
    String(o.text || "").split("\n").forEach((line) => {
      const row = node("div", "wm-kin-line", inner);
      line.split(/\s+/).filter(Boolean).forEach((tok) => {
        let cls = "wm-kin-w", txt = tok;
        if (/^\*.+\*[.,!?]?$/.test(tok)) { cls += " big"; txt = tok.replace(/\*/g, ""); }
        else if (/^#.+#[.,!?]?$/.test(tok)) { cls += " caps"; txt = tok.replace(/#/g, ""); }
        const el = node("span", cls, row, txt);
        // Find this word in the transcript (in order); fall back to a short stagger after the previous word.
        let t = null;
        for (let j = k; j < spoken.length; j++) {
          if (norm(spoken[j].text) === norm(txt)) { t = spoken[j].start; k = j + 1; break; }
        }
        if (t == null) t = last + (o.stagger || 0.12);
        last = t;
        els.push([el, t, cls.includes("big") || cls.includes("caps")]);
      });
      fitWidth(row, 1080 - 2 * 90, 24);
    });
    els.forEach(([el, t, big]) => {
      // Letter spacing stays fixed (tweening it reflows text and stutters in frame-by-frame renders); a small scale settles instead.
      if (big) el.style.letterSpacing = "-0.01em";
      tl.set(el, { autoAlpha: 0 }, 0);
      tl.fromTo(el, { autoAlpha: 0, y: big ? 26 : 14, scale: big ? 1.06 : 1, filter: `blur(${big ? 12 : 8}px)` },
        { autoAlpha: 1, y: 0, scale: 1, filter: "blur(0px)", duration: big ? DUR.slow : DUR.reveal, ease: EASE.out, immediateRender: false }, t);  // big words land fast so they read
    });
    inOut(tl, wrap, o, "cut");
  };

  /* acronym: vertical letter stack (e.g. B / D / S / M) that fills in one letter at a time. Unlit letters
     are outline-only slots; at its time a letter fills with the accent and its accent-2 echo, its word flashes beside it
     in Anton, then settles into a small label that stays.
     opts: items [{letter, word, at, label?}], y=330, size=124, hold=1.4 (s the Anton word stays), allAt (pulse every letter) */
  FX.acronym = function (tl, o) {
    const stack = node("div", "wm-node wm-acro", fx());
    stack.style.top = (o.y != null ? o.y : 330) + "px";
    const size = o.size || 124, hold = o.hold != null ? o.hold : 1.4;
    const letters = [];
    (o.items || []).forEach((it, i) => {
      const row = node("div", "wm-acro-row", stack);
      row.style.height = Math.round(size * 1.08) + "px";
      const letter = node("div", "wm-acro-letter", row, it.letter);
      letter.style.fontSize = size + "px";
      letter.style.width = Math.round(size * 0.62) + "px";
      const slot = node("div", "wm-acro-slot", row);
      const big = node("div", "wm-acro-word", slot, String(it.word).toUpperCase());
      big.style.fontSize = Math.round(size * 0.68) + "px";
      const label = node("div", "wm-acro-label", slot, it.label || it.word);
      // The slot spans from the letter to the right action rail.
      const maxW = 1080 - 150 - 90 - Math.round(size * 0.62) - 22;
      echo(big, fitWidth(big, maxW, 44));
      letters.push(letter);

      tl.fromTo(row, { autoAlpha: 0, x: -30 }, { autoAlpha: 1, x: 0, duration: DUR.slow, ease: EASE.out, immediateRender: false }, o.at + i * 0.06);
      tl.set(row, { autoAlpha: 0 }, 0);
      tl.set(big, { autoAlpha: 0 }, 0);
      tl.set(label, { autoAlpha: 0 }, 0);
      if (it.at != null) {
        // Light the letter: outline -> solid accent with echo, with a settle pop.
        tl.set(letter, { attr: { class: "wm-acro-letter lit" } }, it.at);
        tl.fromTo(letter, { scale: 1.32 }, { scale: 1, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, it.at);
        tl.fromTo(big, { autoAlpha: 0, x: -24 }, { autoAlpha: 1, x: 0, duration: DUR.base, ease: EASE.out, immediateRender: false }, it.at);
        tl.to(big, { autoAlpha: 0, duration: DUR.base, ease: EASE.in }, it.at + hold);
        tl.fromTo(label, { autoAlpha: 0, y: 10 }, { autoAlpha: 1, y: 0, duration: DUR.base, ease: EASE.out, immediateRender: false }, it.at + hold + 0.1);
      }
    });
    if (o.allAt != null) {
      letters.forEach((l, i) => {
        tl.set(l, { attr: { class: "wm-acro-letter lit" } }, o.allAt);
        tl.fromTo(l, { scale: 1 }, { scale: 1.18, duration: DUR.fast, ease: EASE.out, yoyo: true, repeat: 1, immediateRender: false }, o.allAt + i * 0.08);
      });
    }
    inOut(tl, stack, { at: o.at, until: o.until }, "cut");
  };

  /* split: tier-list layout. The camera fills the top part (shifted so the face sits there) and every B-roll
     clip plays in the bottom part, under a thin seam. Static layout, set once at build; punch-ins still scale #cam
     and the bottom clip covers anything that spills below the seam.
     opts: y=960 (seam), camShift=-640 (px the camera moves up), seam=true */
  FX.split = function (tl, o) {
    const y = o.y != null ? o.y : 960;
    const cam = document.getElementById("cam");
    cam.style.top = (o.camShift != null ? o.camShift : -640) + "px";
    cam.style.bottom = "auto";
    cam.style.height = "1920px";
    document.querySelectorAll(".wm-broll").forEach((b) => {
      b.style.top = y + "px";
      b.style.height = 1920 - y + "px";
      b.style.bottom = "auto";
    });
    if (o.seam !== false) {
      const seam = node("div", "wm-node wm-seam", fx());
      seam.style.top = y - 3 + "px";
      inOut(tl, seam, { at: o.at || 0, until: o.until }, "cut");
    }
  };

  /* tier-board: S-to-F tier list (the classic row colors) that rises over the bottom of the frame, takes a product
     tile into a row on its word, and drops back. Placed tiles stay for the rest of the video.
     opts: icons [{src, tier, at, name?, hit?, sticker?}] (sticker: true = transparent cutout with a white outline, no white tile) (hit: "slam" for a hot take), shows [[a,b]] (b null = stays to the end),
     y=1000, x (left edge px, default centered), width=760, row=84, rows ["S","A","B","C","D","E","F"], title (header shown from titleAt), titleAt */
  FX["tier-board"] = function (tl, o) {
    const COLORS = { S: "#FF7F7F", A: "#FFBF7F", B: "#FFFF7F", C: "#7FFF7F", D: "#7FBFFF", E: "#7F7FFF", F: "#FF7FFF" };  // the classic tier-maker rows
    const tiers = o.rows || ["S", "A", "B", "C", "D", "E", "F"];
    const rowH = o.row || 84;
    const board = node("div", "wm-node wm-tier", fx());
    board.style.top = (o.y != null ? o.y : 1000) + "px";
    board.style.width = (o.width || 760) + "px";
    board.style.left = (o.x != null ? o.x : (1080 - (o.width || 760)) / 2) + "px";  // x: left edge in px (default centered)
    let head = null;
    if (o.title) head = node("div", "wm-tier-head", board, o.title);
    const lanes = {};
    tiers.forEach((t) => {
      const row = node("div", "wm-tier-row", board);
      row.style.height = rowH + "px";
      const lab = node("div", "wm-tier-label", row, t);
      lab.style.width = rowH + "px";
      lab.style.background = COLORS[t] || "#ccc";
      lanes[t] = node("div", "wm-tier-lane", row);
    });
    (o.icons || []).forEach((ic) => {
      const tile = node("div", "wm-tier-tile", lanes[ic.tier] || lanes[tiers[tiers.length - 1]]);
      tile.style.width = tile.style.height = rowH - 6 + "px";
      if (ic.sticker) tile.classList.add("sticker");  // product cutout with a white outline instead of a white tile
      const img = node("img", null, tile);
      img.src = ic.src;
      img.alt = ic.name || "";
      tl.set(tile, { autoAlpha: 0 }, 0);
      if (ic.hit === "slam") {
        tl.fromTo(tile, { autoAlpha: 1, scale: 2.4, y: -160, rotation: -8 },
          { scale: 1, y: 0, rotation: 0, duration: DUR.base, ease: EASE.in, immediateRender: false }, ic.at);
        tl.fromTo(board, { x: 0 }, { x: 10, duration: 0.05, yoyo: true, repeat: 3, ease: "none", immediateRender: false }, ic.at + DUR.base);
      } else {
        tl.fromTo(tile, { autoAlpha: 0, scale: 1.7, y: -70 },
          { autoAlpha: 1, scale: 1, y: 0, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, ic.at);
      }
    });
    if (head) {
      tl.set(head, { display: "none" }, 0);
      tl.set(head, { display: "flex" }, o.titleAt != null ? o.titleAt : 0);
      tl.fromTo(head, { autoAlpha: 0, y: 20 }, { autoAlpha: 1, y: 0, duration: DUR.reveal, ease: EASE.out, immediateRender: false }, o.titleAt || 0);
    }
    tl.set(board, { autoAlpha: 0 }, 0);
    (o.shows || []).forEach(([a, b]) => {
      tl.fromTo(board, { autoAlpha: 0, y: 120 }, { autoAlpha: 1, y: 0, duration: DUR.slow, ease: EASE.out, immediateRender: false }, a);
      if (b != null) tl.to(board, { autoAlpha: 0, y: 120, duration: DUR.base, ease: EASE.in }, b - DUR.base);
    });
  };

  /* color-chip: the color's name in --font-display caps on a pill filled with that color (ink flips dark on light
     fills). Pops in with a small tilt, centered on y.
     opts: text, color (default --accent), ink (auto: --ink or --paper), y=960, tilt=-3 */
  FX["color-chip"] = function (tl, o) {
    const row = node("div", "wm-node wm-chip-row", fx());
    const chip = node("div", "wm-chip", row, String(o.text || "").toUpperCase());
    chip.style.background = o.color || COLOR.accent();
    // Any CSS colour: read it back as rgb() to pick dark or light text.
    const [r, g, b] = (getComputedStyle(chip).backgroundColor.match(/[\d.]+/g) || [0, 0, 0]).map(Number);
    const light = 0.299 * r + 0.587 * g + 0.114 * b > 150;
    chip.style.color = o.ink || (light ? COLOR.ink() : COLOR.paper());
    row.style.top = (o.y != null ? o.y : 960) - 52 + "px";
    if (o.at > 0) tl.set(row, { autoAlpha: 0 }, 0);
    tl.fromTo(row, { autoAlpha: 0, scale: 0.6, rotation: 0 },
      { autoAlpha: 1, scale: 1, rotation: o.tilt != null ? o.tilt : -3, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, o.at);
    if (o.until != null) tl.to(row, { autoAlpha: 0, scale: 0.9, duration: DUR.base, ease: EASE.in }, Math.max(o.at, o.until - DUR.base));
  };

  /* Build every effect listed in the reel spec, in order. */
  let WORDS = [];  // the cut's word timings, for effects that time themselves to speech (kinetic)
  function build(tl, reel, words) {
    WORDS = words || [];
    tl.set("#cam", { scale: 1, transformOrigin: "50% 35%" }, 0);
    if (reel.captions !== false) {
      FX.captions(tl, Object.assign({ words }, reel.captions || {}));
    }
    (reel.effects || []).forEach((e) => {
      const f = FX[e.type];
      if (!f) throw new Error("Unknown effect type: " + e.type);
      f(tl, e);
    });
  }

  // Helpers are exported so style packs (effects/ugc/ugc.js) can add their own effects.
  window.WM = { FX, EASE, DUR, COLOR, tok, build, node, inOut, fitWidth, fx };
})();
