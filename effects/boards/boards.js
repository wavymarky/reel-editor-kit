/* Boards pack (experimental): a "graphics that pop out" kit. Full-screen paper boards with one
   accent colour and Helvetica Neue + Instrument Serif Italic type, plus small pieces that sit over the
   face shot. Loaded only when a reel uses a `board-*` effect; it adds to WM.FX and changes nothing else.
   Every piece takes at/until (seconds on the cut timeline). Times inside a piece (items[].at, tapAt…) are absolute too.
   Catalog and options: effects/boards/README.md */
(function () {
  const { FX, EASE, DUR, node, inOut, fx } = window.WM;
  const px = (v, d) => (v == null ? d : typeof v === "number" ? v + "px" : v);
  const hide0 = (tl, el, at) => { if (at > 0) tl.set(el, { autoAlpha: 0 }, 0); };
  const pop = (tl, el, at, from) => {
    tl.set(el, { autoAlpha: 0 }, 0);
    tl.fromTo(el, Object.assign({ autoAlpha: 0, scale: 0.86, y: 18, filter: "blur(8px)" }, from || {}),
      { autoAlpha: 1, scale: 1, y: 0, filter: "blur(0px)", duration: DUR.reveal, ease: EASE.settle, immediateRender: false }, at);
  };
  const rise = (tl, el, at) => {
    tl.set(el, { autoAlpha: 0 }, 0);
    tl.fromTo(el, { autoAlpha: 0, y: 16, filter: "blur(10px)" },
      { autoAlpha: 1, y: 0, filter: "blur(0px)", duration: DUR.reveal, ease: EASE.out, immediateRender: false }, at);
  };
  // "*word*" -> accent italic serif span; everything else plain.
  function rich(el, text) {
    String(text || "").split(/(\*[^*]+\*)/).forEach((part) => {
      if (!part) return;
      if (/^\*.+\*$/.test(part)) node("em", "bd-em", el, part.slice(1, -1));
      else el.appendChild(document.createTextNode(part));
    });
    return el;
  }
  function counter(tl, el, o) {
    const dec = o.decimals || 0, pre = o.prefix || "", suf = o.suffix || "";
    const fmt = (v) => pre + v.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec }) + suf;
    const st = { v: o.from || 0 };
    el.textContent = fmt(st.v);
    tl.to(st, { v: o.value, duration: o.countDur || 1.0, ease: EASE.out, onUpdate: () => { el.textContent = fmt(st.v); } }, o.countAt != null ? o.countAt : o.at + 0.2);
  }
  // A mouse cursor that glides to (x, y) inside `parent` and taps at `at`.
  function cursor(tl, parent, x, y, at) {
    const c = node("div", "bd-cursor", parent);
    c.innerHTML = '<svg viewBox="0 0 24 24"><path d="M4 2l15 9-7 1.6L8.6 20z"/></svg>';
    tl.set(c, { autoAlpha: 0, x: x + 140, y: y + 160 }, 0);
    tl.to(c, { autoAlpha: 1, x, y, duration: 0.5, ease: EASE.out }, at - 0.55);
    tl.to(c, { scale: 0.82, duration: 0.08, yoyo: true, repeat: 1, ease: "none" }, at);
    return c;
  }
  function title(parent, o, cls) {
    if (!o.title && !o.kicker) return null;
    const t = node("div", "bd-title " + (cls || ""), parent);
    if (o.kicker) node("div", "bd-kicker", t, o.kicker);
    if (o.title) rich(node("div", "bd-title-line", t), o.title);
    return t;
  }

  /* board-paper: full-screen paper background that covers the camera. opts: tone "paper"|"ink", grid=false */
  FX["board-paper"] = function (tl, o) {
    const el = node("div", "wm-node bd-paper" + (o.tone === "ink" ? " ink" : "") + (o.grid ? " grid" : ""), fx());
    tl.set(el, { autoAlpha: 0 }, 0);
    tl.fromTo(el, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.14, ease: "none", immediateRender: false }, o.at);
    // Hard cut out by default (a fade lets the face show through on the way to the next scene); fadeOut: true to fade.
    if (o.until != null) {
      if (o.fadeOut) tl.to(el, { autoAlpha: 0, duration: 0.14, ease: "none" }, o.until - 0.14);
      else tl.set(el, { autoAlpha: 0 }, o.until);
    }
  };

  /* board-roadmap: numbered diamonds joined by a line, zig-zagging down, each with a label; optional title.
     opts: items [{label, at}], title, kicker, active (1-based, highlighted), y=560 */
  FX["board-roadmap"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-roadmap", fx());
    wrap.style.top = px(o.y, "520px");
    const t = title(wrap, o);
    if (t) rise(tl, t, o.at);
    const map = node("div", "bd-road", wrap);
    const items = o.items || [];
    const pts = items.map((_, i) => [i % 2 ? 640 : 300, 70 + i * 190]);
    const svg = node("div", "bd-road-lines", map);
    svg.innerHTML = '<svg width="900" height="' + (pts.length * 190 + 40) + '">' +
      pts.slice(1).map((p, i) => `<line x1="${pts[i][0]}" y1="${pts[i][1]}" x2="${p[0]}" y2="${p[1]}"/>`).join("") + "</svg>";
    svg.querySelectorAll("line").forEach((ln, i) => {
      const len = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
      ln.style.strokeDasharray = len; ln.style.strokeDashoffset = len;
      tl.to(ln, { strokeDashoffset: 0, duration: 0.35, ease: EASE.standard }, (items[i + 1].at != null ? items[i + 1].at : o.at + (i + 1) * 0.4) - 0.3);
    });
    items.forEach((it, i) => {
      const n = node("div", "bd-road-node" + (o.active === i + 1 ? " active" : ""), map);
      n.style.left = pts[i][0] - 44 + "px"; n.style.top = pts[i][1] - 44 + "px";
      node("div", "bd-diamond", n, String(i + 1));
      rich(node("div", "bd-road-label" + (i % 2 ? " left" : ""), n), it.label);
      pop(tl, n, it.at != null ? it.at : o.at + i * 0.4);
    });
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");  // boards cut out hard, never fade over the face
  };

  /* board-chapter: pill on the face shot. With `n`: diamond number + "Principle 1" + label (list videos). Without `n`:
     an icon (moon by default) + kicker + label, e.g. "Designed for / *heavy* sleepers". center: true puts it mid-frame.
     opts: n, kicker="Principle", label, icon "moon"|"none", center, y=1240 */
  const ICONS = { moon: '<svg viewBox="0 0 24 24"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/></svg>' };
  FX["board-chapter"] = function (tl, o) {
    const row = node("div", "wm-node bd-chapter-row" + (o.center ? " center" : ""), fx());
    row.style.top = px(o.y, "1240px");
    const el = node("div", "bd-chapter", row);
    if (o.n != null) node("div", "bd-diamond sm", el, String(o.n));
    else if (o.icon !== "none") node("div", "bd-chapter-icon", el).innerHTML = ICONS[o.icon || "moon"] || ICONS.moon;
    const txt = node("div", "bd-chapter-txt", el);
    node("div", "bd-chapter-kicker", txt, (o.kicker || "Principle") + (o.n != null ? " " + o.n : ""));
    rich(node("div", "bd-chapter-label", txt), o.label);
    hide0(tl, row, o.at);
    tl.set(row, { autoAlpha: 1 }, o.at);
    tl.fromTo(el, o.center ? { autoAlpha: 0, y: 24, scale: 0.9, filter: "blur(8px)" } : { autoAlpha: 0, x: -30, filter: "blur(8px)" },
      { autoAlpha: 1, x: 0, y: 0, scale: 1, filter: "blur(0px)", duration: DUR.reveal, ease: o.center ? EASE.settle : EASE.out, immediateRender: false }, o.at);
    if (o.until != null) tl.to(row, { autoAlpha: 0, duration: DUR.base }, o.until - DUR.base);
  };

  /* board-nope: things you DON'T need, as app-style tiles (phone, app grid, cable, charger…) that pop in on their
     words and get a red strike, with a label under each and an optional line above.
     opts: title, items [{icon: "phone"|"app"|"cable"|"wifi", label, at}], y=820 */
  const NOPE = {
    phone: '<svg viewBox="0 0 48 48"><rect x="13" y="4" width="22" height="40" rx="5"/><line x1="21" y1="38" x2="27" y2="38"/></svg>',
    app: '<svg viewBox="0 0 48 48"><rect x="7" y="7" width="14" height="14" rx="4"/><rect x="27" y="7" width="14" height="14" rx="4"/><rect x="7" y="27" width="14" height="14" rx="4"/><rect x="27" y="27" width="14" height="14" rx="4"/></svg>',
    wifi: '<svg viewBox="0 0 48 48"><path d="M6 18a26 26 0 0 1 36 0M12 25a17 17 0 0 1 24 0M18 32a8 8 0 0 1 12 0"/><circle cx="24" cy="38" r="2"/></svg>',
    cable: '<svg viewBox="0 0 48 48"><path d="M24 4v10M18 14h12v8a6 6 0 0 1-12 0zM24 28v16"/></svg>',
  };
  FX["board-nope"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-nope", fx());
    wrap.style.top = px(o.y, "820px");
    if (o.title) rise(tl, rich(node("div", "bd-nope-title", wrap), o.title), o.titleAt != null ? o.titleAt : o.at);
    const row = node("div", "bd-nope-row", wrap);
    (o.items || []).forEach((it, i) => {
      const cell = node("div", "bd-nope-cell", row);
      const tile = node("div", "bd-nope-tile", cell);
      tile.innerHTML = NOPE[it.icon] || NOPE.app;
      const strike = node("div", "bd-nope-strike", tile);
      rich(node("div", "bd-nope-label", cell), it.label || "");
      const at = it.at != null ? it.at : o.at + 0.3 + i * 0.4;
      pop(tl, cell, at, { y: 40, scale: 0.6 });
      tl.set(strike, { rotation: -42, scaleX: 0 }, 0);
      tl.to(strike, { scaleX: 1, duration: 0.22, ease: EASE.out }, at + 0.28);
      tl.fromTo(tile, { x: 0 }, { x: 10, duration: 0.05, yoyo: true, repeat: 3, ease: "none", immediateRender: false }, at + 0.5);
    });
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");
  };

  /* board-ring: progress ring that fills and counts to a percent, with a label. Works on paper or over the face.
     opts: value (0-100), label, countAt, countDur=1.1, y=760, size=420 */
  FX["board-ring"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-ring", fx());
    wrap.style.top = px(o.y, "760px");
    const size = o.size || 420, r = size / 2 - 22, c = 2 * Math.PI * r;
    const box = node("div", "bd-ring-box", wrap);
    box.style.width = box.style.height = size + "px";
    box.innerHTML = `<svg width="${size}" height="${size}"><circle class="trk" cx="${size / 2}" cy="${size / 2}" r="${r}"/>` +
      `<circle class="bar" cx="${size / 2}" cy="${size / 2}" r="${r}" stroke-dasharray="${c}" stroke-dashoffset="${c}"/></svg>`;
    const num = node("div", "bd-ring-num", box);
    const countAt = o.countAt != null ? o.countAt : o.at + 0.2;
    counter(tl, num, { value: o.value, suffix: "%", countAt, countDur: o.countDur || 1.1, at: o.at });
    tl.to(box.querySelector(".bar"), { strokeDashoffset: c * (1 - o.value / 100), duration: o.countDur || 1.1, ease: EASE.out }, countAt);
    pop(tl, box, o.at);
    if (o.label) rise(tl, rich(node("div", "bd-ring-label", wrap), o.label), countAt + 0.4);
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");  // boards cut out hard, never fade over the face
  };

  /* board-widget: an app-style card with a number that counts up (bank balance, followers, orders) and buttons;
     a cursor can tap one. opts: kicker="Total balance", value, from, prefix, suffix, decimals, countAt, countDur,
     buttons ["Withdraw","Add money"], tapAt (taps the first button), y=1100, steps [{value, at}] (count in jumps) */
  FX["board-widget"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-widget-wrap", fx());
    wrap.style.top = px(o.y, "1100px");
    const card = node("div", "bd-widget", wrap);
    node("div", "bd-widget-kicker", card, o.kicker || "Total balance");
    const num = node("div", "bd-widget-num", card);
    const st = { v: o.from || 0 }, dec = o.decimals || 0;
    const fmt = (v) => (o.prefix || "") + v.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec });
    const unit = o.unit ? '<span class="bd-widget-unit">' + o.unit + "</span>" : "";
    num.innerHTML = fmt(st.v) + unit;
    const steps = o.steps || [{ value: o.value, at: o.countAt != null ? o.countAt : o.at + 0.2 }];
    steps.forEach((s) => tl.to(st, { v: s.value, duration: o.countDur || 0.8, ease: EASE.out,
      onUpdate: () => { num.innerHTML = fmt(st.v) + unit; } }, s.at));
    const row = node("div", "bd-widget-btns", card);
    (o.buttons || ["Withdraw", "Add money", "Request"]).forEach((b, i) => node("div", "bd-btn" + (i === 0 ? " primary" : ""), row, b));
    pop(tl, card, o.at);
    if (o.tapAt != null) {
      const btn = row.firstChild;
      cursor(tl, card, 70, 230, o.tapAt);
      tl.to(btn, { scale: 0.92, duration: 0.08, yoyo: true, repeat: 1 }, o.tapAt);
    }
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");  // boards cut out hard, never fade over the face
  };

  /* board-bigword: small setup line, one huge heavy word (accent), small italic aside, optional sparkle.
     opts: setup, word, aside, y=720, size=230, sparkle=true, wordAt, asideAt */
  FX["board-bigword"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-bigword", fx());
    wrap.style.top = px(o.y, "720px");
    if (o.setup) rise(tl, rich(node("div", "bd-big-setup", wrap), o.setup), o.at);
    const w = node("div", "bd-big-word", wrap, o.word || "");
    if (o.size) w.style.fontSize = o.size + "px";
    WM.fitWidth(w, 1080 - 2 * 80, 80);
    pop(tl, w, o.wordAt != null ? o.wordAt : o.at + 0.35, { scale: 1.12 });
    if (o.aside) rise(tl, rich(node("div", "bd-big-aside", wrap), o.aside), o.asideAt != null ? o.asideAt : (o.wordAt || o.at + 0.35) + 0.5);
    if (o.sparkle !== false) {
      const s = node("div", "bd-sparkle", fx());
      s.innerHTML = '<svg viewBox="0 0 40 40"><path d="M20 0C21 13 27 19 40 20 27 21 21 27 20 40 19 27 13 21 0 20 13 19 19 13 20 0Z"/></svg>';
      hide0(tl, s, o.at);
      tl.fromTo(s, { autoAlpha: 0, scale: 0.2, rotation: -40 }, { autoAlpha: 1, scale: 1, rotation: 0, duration: DUR.reveal, ease: EASE.settle, immediateRender: false }, o.at + 0.2);
      tl.to(s, { rotation: 25, duration: (o.until || o.at + 3) - o.at, ease: "none" }, o.at + 0.6);
      tl.set(s, { autoAlpha: 0 }, o.until != null ? o.until : o.at + 3);
    }
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");  // boards cut out hard, never fade over the face
  };

  /* board-check: title + checklist lines ticking in on their words.
     opts: title, kicker, items [{text, at}], y=560 */
  FX["board-check"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-check", fx());
    wrap.style.top = px(o.y, "560px");
    const t = title(wrap, o);
    if (t) rise(tl, t, o.at);
    const list = node("div", "bd-check-list", wrap);
    (o.items || []).forEach((it, i) => {
      const row = node("div", "bd-check-row", list);
      const tick = node("div", "bd-tick", row);
      tick.innerHTML = '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
      rich(node("div", "bd-check-text", row), it.text);
      const at = it.at != null ? it.at : o.at + 0.4 + i * 0.45;
      rise(tl, row, at);
      const path = tick.querySelector("path");
      tl.fromTo(path, { strokeDashoffset: 24 }, { strokeDashoffset: 0, duration: 0.3, ease: EASE.out, immediateRender: false }, at + 0.12);
      tl.fromTo(tick, { scale: 0.6 }, { scale: 1, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, at);
    });
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");  // boards cut out hard, never fade over the face
  };

  /* board-compare: two cards side by side (or one after the other), each a photo or a big label, a caption and a
     value that counts. The second card lands later and wins (accent value).
     opts: title, cards [{src?, text?, label, value, prefix, suffix, at}], y=620 */
  FX["board-compare"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-compare", fx());
    wrap.style.top = px(o.y, "620px");
    const t = title(wrap, o);
    if (t) rise(tl, t, o.at);
    const row = node("div", "bd-compare-row", wrap);
    (o.cards || []).forEach((cd, i) => {
      const card = node("div", "bd-cmp-card" + (i === (o.cards.length - 1) ? " win" : ""), row);
      const pic = node("div", "bd-cmp-pic", card);
      if (cd.src) { const im = node("img", null, pic); im.src = cd.src; if (cd.position) im.style.objectPosition = cd.position; }
      else rich(node("div", "bd-cmp-text", pic), cd.text || "");
      rich(node("div", "bd-cmp-label", card), cd.label || "");
      const at = cd.at != null ? cd.at : o.at + 0.3 + i * 0.8;
      if (cd.value != null) {
        const v = node("div", "bd-cmp-value", card);
        counter(tl, v, { value: cd.value, prefix: cd.prefix, suffix: cd.suffix, countAt: at + 0.3, countDur: 0.8 });
      }
      pop(tl, card, at, { y: 40 });
    });
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");  // boards cut out hard, never fade over the face
  };

  /* board-bubbles: a centre circle (image or text) with labelled bubbles popping in around it.
     opts: center {src?|text}, items [{text, at}], title, y=520 */
  FX["board-bubbles"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-bubbles", fx());
    wrap.style.top = px(o.y, "520px");
    const t = title(wrap, o);
    if (t) rise(tl, t, o.at);
    const field = node("div", "bd-bub-field", wrap);
    const mid = node("div", "bd-bub-center", field);
    if (o.center && o.center.src) { const im = node("img", null, mid); im.src = o.center.src; }
    else rich(node("div", "bd-bub-ctext", mid), (o.center && o.center.text) || "");
    pop(tl, mid, o.at + 0.1);
    const spots = [[-300, -230], [300, -120], [-260, 250], [280, 300], [0, -380], [0, 400]];
    (o.items || []).forEach((it, i) => {
      const ring = node("div", "bd-bub-ring", field);
      const [dx, dy] = spots[i % spots.length];
      ring.style.transform = `translate(${dx}px, ${dy}px)`;
      const b = node("div", "bd-bub", ring);
      rich(node("div", "bd-bub-text", b), it.text);
      tl.set(ring, { autoAlpha: 0 }, 0);
      tl.to(ring, { autoAlpha: 1, duration: 0.2 }, o.at + 0.2 + i * 0.1);
      const at = it.at != null ? it.at : o.at + 0.5 + i * 0.4;
      tl.set(b, { autoAlpha: 0 }, 0);
      tl.fromTo(b, { autoAlpha: 0, scale: 0.3 }, { autoAlpha: 1, scale: 1, duration: DUR.reveal, ease: EASE.settle, immediateRender: false }, at);
    });
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");  // boards cut out hard, never fade over the face
  };

  /* board-chart: a curve that draws upward with a tag at the peak and a caption.
     opts: title, label (tag at the peak), caption, drawAt, drawDur=1.4, y=560, shape "rise"|"steps" */
  FX["board-chart"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-chart", fx());
    wrap.style.top = px(o.y, "560px");
    const t = title(wrap, o);
    if (t) rise(tl, t, o.at);
    const W = 820, H = 560;
    const d = o.shape === "steps"
      ? `M20 ${H - 30} L220 ${H - 30} L220 ${H - 190} L420 ${H - 190} L420 ${H - 340} L620 ${H - 340} L620 ${H - 500} L${W - 20} ${H - 500}`
      : `M20 ${H - 30} C ${W * 0.45} ${H - 40}, ${W * 0.7} ${H - 200}, ${W - 30} 40`;
    const box = node("div", "bd-chart-box", wrap);
    box.innerHTML = `<svg width="${W}" height="${H}"><defs><linearGradient id="bdg" x1="0" y1="0" x2="0" y2="1">` +
      `<stop offset="0" stop-color="var(--bd-accent)" stop-opacity="0.35"/><stop offset="1" stop-color="var(--bd-accent)" stop-opacity="0"/></linearGradient></defs>` +
      `<line class="axis" x1="20" y1="${H - 30}" x2="${W - 20}" y2="${H - 30}"/>` +
      `<path class="area" d="${d} L${W - 30} ${H - 30} L20 ${H - 30} Z"/><path class="line" d="${d}"/><circle class="dot" cx="${W - 30}" cy="40" r="14"/></svg>`;
    const line = box.querySelector(".line"), area = box.querySelector(".area"), dot = box.querySelector(".dot");
    const len = line.getTotalLength();
    line.style.strokeDasharray = len; line.style.strokeDashoffset = len;
    const drawAt = o.drawAt != null ? o.drawAt : o.at + 0.3, dur = o.drawDur || 1.4;
    tl.to(line, { strokeDashoffset: 0, duration: dur, ease: EASE.standard }, drawAt);
    tl.set(area, { opacity: 0 }, 0); tl.to(area, { opacity: 1, duration: dur, ease: "none" }, drawAt);
    tl.set(dot, { opacity: 0 }, 0); tl.to(dot, { opacity: 1, duration: 0.2 }, drawAt + dur - 0.1);
    pop(tl, box, o.at);
    if (o.label) {
      const tag = node("div", "bd-chart-tag", box, o.label);
      pop(tl, tag, drawAt + dur);
    }
    if (o.caption) rise(tl, rich(node("div", "bd-chart-caption", wrap), o.caption), drawAt + dur + 0.2);
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");  // boards cut out hard, never fade over the face
  };

  /* board-smash: a twin-bell alarm clock that rings (shakes) over the shot, a hammer swings in, and the clock shatters
     into pieces at `smashAt`. Sits over the face (no paper needed): put it in the lower half.
     opts: smashAt, y=1080 (top of the clock), size=440, hammer=true */
  const CLOCK = '<svg viewBox="0 0 200 200"><g stroke="#171A1F" stroke-width="6" stroke-linejoin="round" stroke-linecap="round">' +
    '<path d="M48 40 a26 26 0 0 1 38 -6 z" fill="#FFB817"/><path d="M152 40 a26 26 0 0 0 -38 -6 z" fill="#FFB817"/>' +
    '<line x1="58" y1="168" x2="44" y2="188"/><line x1="142" y1="168" x2="156" y2="188"/>' +
    '<circle cx="100" cy="108" r="68" fill="#FFB817"/><circle cx="100" cy="108" r="52" fill="#FFF8E8"/>' +
    '<line x1="100" y1="108" x2="100" y2="74"/><line x1="100" y1="108" x2="124" y2="118"/>' +
    '<line x1="100" y1="62" x2="100" y2="68"/><line x1="100" y1="148" x2="100" y2="154"/><line x1="54" y1="108" x2="60" y2="108"/><line x1="140" y1="108" x2="146" y2="108"/>' +
    '<rect x="92" y="28" width="16" height="12" rx="3" fill="#171A1F"/></g><circle cx="100" cy="108" r="6" fill="#171A1F"/></svg>';
  const SHARDS = ["0 0,52 0,40 38,0 30", "52 0,100 0,100 28,40 38", "0 30,40 38,30 70,0 64", "40 38,100 28,100 60,58 66,30 70",
    "0 64,30 70,26 100,0 100", "30 70,58 66,64 100,26 100", "58 66,100 60,100 100,64 100"];
  FX["board-smash"] = function (tl, o) {
    const size = o.size || 440, smashAt = o.smashAt != null ? o.smashAt : o.at + 1.2;
    const wrap = node("div", "wm-node bd-smash", fx());
    wrap.style.top = px(o.y, "1080px");
    const stage = node("div", "bd-smash-stage", wrap);
    stage.style.width = stage.style.height = size + "px";
    const whole = node("div", "bd-smash-clock", stage);
    whole.innerHTML = CLOCK;
    const rings = node("div", "bd-smash-rings", stage);
    rings.innerHTML = '<svg viewBox="0 0 200 200"><path d="M22 30 q-10 14 0 28 M8 22 q-16 22 0 44 M178 30 q10 14 0 28 M192 22 q16 22 0 44"/></svg>';
    // Appear, then ring: fast shake until the hammer lands.
    pop(tl, stage, o.at, { y: 60 });
    tl.set(whole, { rotation: 0 }, 0);
    tl.fromTo(whole, { rotation: -7 }, { rotation: 7, duration: 0.06, ease: "none", yoyo: true, repeat: Math.max(1, Math.floor((smashAt - o.at - 0.35) / 0.06)), immediateRender: false }, o.at + 0.3);
    tl.set(rings, { autoAlpha: 0 }, 0);
    tl.fromTo(rings, { autoAlpha: 0.2, scale: 0.9 }, { autoAlpha: 1, scale: 1.08, duration: 0.12, yoyo: true, repeat: Math.max(1, Math.floor((smashAt - o.at - 0.35) / 0.12)), ease: "none", immediateRender: false }, o.at + 0.3);
    tl.set(rings, { autoAlpha: 0 }, smashAt);
    if (o.hammer !== false) {
      const h = node("div", "bd-smash-hammer", stage);
      h.innerHTML = '<svg viewBox="0 0 200 200"><g stroke="#171A1F" stroke-width="6" stroke-linejoin="round"><rect x="92" y="60" width="16" height="130" rx="6" fill="#8A5A34"/><rect x="50" y="20" width="100" height="48" rx="8" fill="#C9CED6"/></g></svg>';
      tl.set(h, { autoAlpha: 0, rotation: -75, x: size * 0.55, y: -size * 0.55 }, 0);
      tl.to(h, { autoAlpha: 1, duration: 0.1 }, smashAt - 0.45);
      tl.to(h, { rotation: 10, x: size * 0.18, y: -size * 0.2, duration: 0.3, ease: EASE.in }, smashAt - 0.3);
      tl.to(h, { rotation: -20, x: size * 0.4, y: -size * 0.45, autoAlpha: 0, duration: 0.45, ease: EASE.out }, smashAt + 0.05);
    }
    // Shatter: the clock hides, pieces (clip-path copies) fly out with spin and fall.
    tl.set(whole, { autoAlpha: 0 }, smashAt);
    SHARDS.forEach((poly, i) => {
      const pc = node("div", "bd-smash-piece", stage);
      pc.innerHTML = CLOCK;
      pc.style.clipPath = "polygon(" + poly.split(",").map((p) => p.trim().split(" ").map((v) => v + "%").join(" ")).join(",") + ")";
      const pts = poly.split(",").map((p) => p.trim().split(" ").map(Number));
      const cx = pts.reduce((a, p) => a + p[0], 0) / pts.length - 50, cy = pts.reduce((a, p) => a + p[1], 0) / pts.length - 50;
      tl.set(pc, { autoAlpha: 0, x: 0, y: 0, rotation: 0 }, 0);
      tl.set(pc, { autoAlpha: 1 }, smashAt);
      tl.to(pc, { x: cx * size * 0.05, y: cy * size * 0.04 + size * 0.9, rotation: (i % 2 ? 1 : -1) * (60 + i * 25), duration: 1.4, ease: EASE.in }, smashAt);
      tl.to(pc, { autoAlpha: 0, duration: 0.4 }, smashAt + 1.1);
    });
    const burst = node("div", "bd-smash-burst", stage);
    tl.set(burst, { autoAlpha: 0, scale: 0.3 }, 0);
    tl.to(burst, { autoAlpha: 1, scale: 1, duration: 0.12, ease: EASE.out }, smashAt);
    tl.to(burst, { autoAlpha: 0, scale: 1.5, duration: 0.35, ease: EASE.out }, smashAt + 0.12);
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");  // boards cut out hard, never fade over the face
  };

  /* board-germs: a gritty gym-floor mat with your things lying on it (keys, AirPods, phone, bottle) while cartoon
     germs pop up and multiply around them; at liftAt everything rises off the floor and the germs are left behind.
     opts: title, items [{icon: "keys"|"airpods"|"phone"|"bottle", at}], germsAt, liftAt, tag, tagSource, tagKicker, tagKickerColor, tagAt, scale, y=420 */
  const FLOOR_ICONS = {
    keys: '<svg viewBox="0 0 64 64"><circle cx="20" cy="22" r="11"/><path d="M28 30l22 22M42 44l5-5M47 49l5-5"/></svg>',
    airpods: '<svg viewBox="0 0 64 64"><rect x="10" y="16" width="44" height="32" rx="14"/><line x1="10" y1="28" x2="54" y2="28"/><circle cx="32" cy="38" r="2"/></svg>',
    phone: '<svg viewBox="0 0 64 64"><rect x="18" y="6" width="28" height="52" rx="6"/><line x1="28" y1="50" x2="36" y2="50"/></svg>',
    bottle: '<svg viewBox="0 0 64 64"><rect x="24" y="4" width="16" height="8" rx="2"/><path d="M22 14h20v42a4 4 0 0 1-4 4H26a4 4 0 0 1-4-4z"/></svg>',
  };
  FX["board-germs"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-germs", fx());
    wrap.style.top = px(o.y, "420px");
    if (o.scale) { wrap.style.transformOrigin = "50% 0"; wrap.style.scale = String(o.scale); }  // CSS scale, so GSAP's transforms stay free
    if (o.title) rise(tl, rich(node("div", "bd-germs-title", wrap), o.title), o.titleAt != null ? o.titleAt : o.at);
    const mat = node("div", "bd-germs-mat", wrap);
    const spots = [[150, 120], [470, 90], [260, 330], [560, 300]];
    const items = (o.items || []).map((it, i) => {
      const el = node("div", "bd-germs-item", mat);
      el.innerHTML = FLOOR_ICONS[it.icon] || FLOOR_ICONS.keys;
      const [x, y] = spots[i % spots.length];
      el.style.left = x + "px"; el.style.top = y + "px";
      el.style.setProperty("--r", ((i * 37) % 50 - 25) + "deg");
      pop(tl, el, it.at != null ? it.at : o.at + 0.2 + i * 0.3, { y: -40, scale: 1.2 });
      return el;
    });
    // Germs: fixed positions (deterministic), staggered pop, then a slow wobble.
    const germsAt = o.germsAt != null ? o.germsAt : o.at + 0.8;
    for (let g = 0; g < 16; g++) {
      const gm = node("div", "bd-germ", mat);
      // Golden-ratio scatter: even coverage of the mat, same layout every render.
      gm.style.left = Math.round(30 + ((g * 0.61803) % 1) * 660) + "px";
      gm.style.top = Math.round(30 + ((g * 0.75488) % 1) * 470) + "px";
      const s = 0.6 + ((g * 13) % 7) / 10;
      gm.style.setProperty("--s", s);
      node("i", null, gm); node("i", null, gm);
      tl.set(gm, { autoAlpha: 0, scale: 0 }, 0);
      tl.to(gm, { autoAlpha: 1, scale: s, duration: 0.3, ease: EASE.settle }, germsAt + g * 0.07);
      tl.to(gm, { rotation: g % 2 ? 12 : -12, duration: 0.35, yoyo: true, repeat: 7, ease: "sine.inOut" }, germsAt + g * 0.07 + 0.3);
    }
    // tag: a stat pill that slams onto the mat (e.g. "362× dirtier than a toilet seat"), with a small source line.
    if (o.tag) {
      const t = node("div", "bd-germs-stat", mat);
      rich(node("div", "bd-germs-stat-main", t), o.tag);
      if (o.tagSource) node("div", "bd-germs-stat-src", t, o.tagSource);
      // tagKicker: a lead-in ("Did you know?") that sits above the pill and bleeds onto the mat. tagKickerColor.
      if (o.tagKicker) {
        const k = node("div", "bd-germs-kicker", t, o.tagKicker);
        if (o.tagKickerColor) k.style.color = o.tagKickerColor;
      }
      tl.set(t, { autoAlpha: 0 }, 0);
      tl.fromTo(t, { autoAlpha: 0, scale: 1.6, rotation: -4 }, { autoAlpha: 1, scale: 1, rotation: -2, duration: DUR.slow, ease: EASE.settle, immediateRender: false },
        o.tagAt != null ? o.tagAt : o.at + 1);
    }
    if (o.liftAt != null) {
      items.forEach((el, i) => tl.to(el, { y: -520, rotation: 0, duration: 0.7, ease: EASE.in }, o.liftAt + i * 0.08));
      const tag = node("div", "bd-germs-tag", mat, o.liftLabel || "off the floor");
      tl.set(tag, { autoAlpha: 0 }, 0);
      tl.fromTo(tag, { autoAlpha: 0, scale: 0.7 }, { autoAlpha: 1, scale: 1, duration: DUR.reveal, ease: EASE.settle, immediateRender: false }, o.liftAt + 0.35);
    }
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");
  };

  /* board-reviews: real customer review cards (photo, name, Verified, 5 stars, quote) that pop in one at a time,
     slightly offset like a stack. Works over the blurred face (with `focus`) or on paper.
     opts: cards [{src, name, text, at}] (src linked by the build), y=760, gap=24 */
  FX["board-reviews"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-reviews", fx());
    wrap.style.top = px(o.y, "760px");
    wrap.style.gap = (o.gap != null ? o.gap : 24) + "px";
    (o.cards || []).forEach((cd, i) => {
      const c = node("div", "bd-rev" + (i % 2 ? " right" : ""), wrap);
      const pic = node("div", "bd-rev-pic", c);
      if (cd.src) { const im = node("img", null, pic); im.src = cd.src; }
      const body = node("div", "bd-rev-body", c);
      const top = node("div", "bd-rev-top", body);
      node("span", "bd-rev-name", top, cd.name || "");
      node("span", "bd-rev-ver", top, "✓ Verified");
      node("div", "bd-rev-stars", body, "★★★★★");
      node("div", "bd-rev-text", body, "“" + (cd.text || "") + "”");
      const at = cd.at != null ? cd.at : o.at + 0.3 + i * 0.5;
      tl.set(c, { autoAlpha: 0 }, 0);
      tl.fromTo(c, { autoAlpha: 0, y: 50, scale: 0.92, rotation: i % 2 ? 2.5 : -2.5, filter: "blur(8px)" },
        { autoAlpha: 1, y: 0, scale: 1, rotation: i % 2 ? 1 : -1, filter: "blur(0px)", duration: DUR.reveal, ease: EASE.settle, immediateRender: false }, at);
    });
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");
  };

  /* board-phone: a phone with a simple app screen: a header, rows that can switch on (toggles) at their times, an
     optional notification banner and a button the cursor taps.
     opts: header, rows [{text, sub?, on?, at?}], notify {text, sub, at}, button {text, tapAt}, y=360 */
  FX["board-phone"] = function (tl, o) {
    const wrap = node("div", "wm-node bd-phone-wrap", fx());
    wrap.style.top = px(o.y, "360px");
    const ph = node("div", "bd-phone", wrap);
    node("div", "bd-phone-notch", ph);
    if (o.header) node("div", "bd-phone-header", ph, o.header);
    const list = node("div", "bd-phone-rows", ph);
    (o.rows || []).forEach((r, i) => {
      const row = node("div", "bd-phone-row", list);
      const txt = node("div", "bd-phone-txt", row);
      node("div", "bd-phone-main", txt, r.text);
      if (r.sub) node("div", "bd-phone-sub", txt, r.sub);
      const tg = node("div", "bd-toggle", row);
      node("i", null, tg);
      const at = r.at != null ? r.at : o.at + 0.3 + i * 0.25;
      rise(tl, row, o.at + 0.15 + i * 0.08);
      if (r.on !== false) {
        tl.set(tg.firstChild, { x: 0 }, 0);
        tl.set(tg, { backgroundColor: "#D9D4CA" }, 0);
        tl.to(tg.firstChild, { x: 40, duration: 0.18, ease: EASE.out }, at);
        tl.to(tg, { backgroundColor: o.accent || "#FFB817", duration: 0.18 }, at);
      }
    });
    if (o.button) {
      const b = node("div", "bd-phone-btn", ph, o.button.text);
      if (o.button.tapAt != null) {
        cursor(tl, ph, 330, 1010, o.button.tapAt);
        tl.to(b, { scale: 0.94, duration: 0.08, yoyo: true, repeat: 1 }, o.button.tapAt);
      }
    }
    pop(tl, ph, o.at, { y: 80 });
    if (o.notify) {
      const n = node("div", "bd-notify", ph);  // inside the phone screen, so it never sticks out the sides
      node("div", "bd-notify-icon", n, "!");
      const nt = node("div", null, n);
      node("div", "bd-notify-title", nt, o.notify.text);
      if (o.notify.sub) node("div", "bd-notify-sub", nt, o.notify.sub);
      tl.set(n, { autoAlpha: 0 }, 0);
      tl.fromTo(n, { autoAlpha: 0, y: -60 }, { autoAlpha: 1, y: 0, duration: DUR.reveal, ease: EASE.settle, immediateRender: false }, o.notify.at);
    }
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");  // boards cut out hard, never fade over the face
  };
})();
