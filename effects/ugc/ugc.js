/* UGC style pack effects. Loaded after effects/effects.js (shared engine) when reel.style = "ugc".
   Defaults follow a native creator look: plain TikTok-style white text that
   just appears and disappears, no boxes. y accepts px or CSS lengths ("18%"); % survives aspect changes. */
(function () {
  const { FX, DUR, EASE, node, inOut, fx } = window.WM;
  // Never above the top safe line (Instagram's top UI), whatever y a reel asks for.
  const top = (el, o, def) => { const y = o.y == null ? def : typeof o.y === "number" ? o.y + "px" : o.y; el.style.top = `max(var(--safe-top, 0px), ${y})`; };

  // Native text line. box: true switches to TikTok's white text-box look. Enter/exit are hard cuts
  // by default, like text placed in the TikTok/IG editor; enter: "pop" | "fade" for a softer in.
  function say(tl, o, defY, extraCls) {
    const row = node("div", "wm-node ugc-row " + (extraCls || ""), fx());
    top(row, o, defY);
    // x: px where the text centers (default: the frame's middle), e.g. the free side of a green-screen layout with
    // the speaker's cutout in the other corner; xw = the column width it wraps in (default 520).
    if (o.x != null) { const hw = (o.xw || 520) / 2; row.style.left = (o.x - hw) + "px"; row.style.right = `calc(100% - ${o.x + hw}px)`; }
    // Trailing emoji: emojiLine puts it on its own line under the text (hooks);
    // otherwise keep it on the same line as the last word ("use 🎁", not a lone 🎁 line).
    const emo = / +(\p{Extended_Pictographic}[\p{Extended_Pictographic}\uFE0F\u200D ]*)$/u;
    const text = (o.text || "").replace(emo, o.emojiLine ? "\n$1" : "\u00A0$1");
    // shadow: true drops the black outline for a soft drop shadow (the Instagram editor text look).
    // box: "red" = the red title bar from viral reaction reels (white bold caps on red); box: true = TikTok's white box.
    const boxCls = o.box ? "ugc-box" + (typeof o.box === "string" ? " ugc-box-" + o.box : "") : "";
    // outline: true = solid thin black outline, no shadow (the "5 things worth your money" trend text).
    const say_ = node("div", boxCls || "ugc-say" + (o.outline ? " ugc-outline" : o.shadow ? " ugc-shadow" : ""), row, text);
    // *word* colors that word (o.mark, default red), e.g. "the most *unnecessary* gadget".
    if (/\*[^*]+\*/.test(text)) {
      say_.textContent = "";
      text.split(/\*([^*]+)\*/).forEach((part, i) => {
        if (!part) return;
        // o.marks: a list of colors used in turn, one per *word* (e.g. red then teal for a "red or teal?" hook).
        if (i % 2) node("span", "ugc-mark", say_, part).style.color =
          (o.marks && o.marks[((i - 1) / 2) % o.marks.length]) || o.mark || "#FF2D2D";
        else say_.appendChild(document.createTextNode(part));
      });
    }
    // box: "classic" = TikTok's Classic text with a white background (heavy serif caps, the box hugs each line),
    // the look of viral reaction-reel title cards.
    if (o.box === "classic") { const t = say_.textContent; say_.textContent = ""; node("span", "ugc-classic-line", say_, t); }
    // box: "sticker-wrap" = the brand sticker colour behind each line only, hugging the words.
    if (o.box === "sticker-wrap") {
      // emojiInline: true keeps the emoji inside the last red line, no separate square, so the red is continuous.
      const t = say_.textContent, m = o.emojiInline ? null : t.match(/\s*(\p{Extended_Pictographic}[\p{Extended_Pictographic}\uFE0F\u200D ]*)\s*$/u);
      say_.textContent = ""; node("span", "ugc-sticker-line", say_, m ? t.slice(0, m.index) : t);
      if (m) { say_.appendChild(document.createTextNode("\n")); node("span", "ugc-sticker-line ugc-sticker-emoji", say_, m[1].trim()); }   // emoji in its own small square under the lines
    }
    // boxColor / boxText: recolor a plain `box: true` block (e.g. a green "Limited Edition" tag).
    if (o.boxColor) say_.style.background = o.boxColor;
    if (o.boxText) say_.style.color = o.boxText;
    if (o.maxWidth) say_.style.maxWidth = o.maxWidth + "px"; // wider line, e.g. to keep a name on one line
    if (o.size) say_.style.fontSize = o.size + "px"; // smaller type for a long hook (default 74)
    if (o.weight) say_.style.fontWeight = o.weight; // bolder hook, e.g. 800
    // stroke: black outline thickness in px (paint-order hides half), for colored words over a same-colored product.
    if (o.stroke) { say_.style.webkitTextStroke = o.stroke + "px #000"; say_.style.textShadow = "none"; }
    // nativeStroke: TikTok-native outline that stays OUTSIDE the glyphs (paint-order stroke fill), so the white keeps its full weight on a
    // light background. px is the full stroke width (half shows). `strokeColor` default rgba(0,0,0,.7).
    if (o.nativeStroke) {
      say_.style.webkitTextStroke = o.nativeStroke + "px " + (o.strokeColor || "rgba(0,0,0,.7)");
      say_.style.paintOrder = "stroke fill";
      say_.style.textShadow = "0 2px 6px rgba(0,0,0,.3)";
    }
    if (o.textShadow) say_.style.textShadow = o.textShadow;  // custom CSS shadow, e.g. a dark heavy one
    inOut(tl, row, Object.assign({ exit: "cut" }, o), o.enter || "cut");
    return row;
  }

  /* ugc-hook: the hook line, first ~3s. opts: text, y="18%", box */
  // Hooks default to no outline + soft shadow (the Instagram editor look); shadow: false brings the outline back.
  // A trailing emoji sits on its own line under the hook; emojiLine: false keeps it inline.
  FX["ugc-hook"] = (tl, o) => say(tl, Object.assign({ shadow: true, emojiLine: true }, o), "18%", "ugc-hook");

  /* ugc-pop: a label or quip mid-video ("#2 the travel one", "no more tangled cables!!") or a key benefit.
     opts: text, y="22%", box, enter */
  FX["ugc-pop"] = (tl, o) => say(tl, o, "22%", "ugc-pop");

  /* ugc-cta: closing call to action (client briefs often ask for one).
     opts: text, y="20%", box */
  FX["ugc-cta"] = (tl, o) => say(tl, o, "20%", "ugc-cta");

  /* ugc-offer: price or offer callout, boxed for legibility.
     opts: kicker ("this week only"), price ("$29"), was ("$39"), sub ("code SAVE20"), y="24%" */
  FX["ugc-offer"] = function (tl, o) {
    const row = node("div", "wm-node ugc-row", fx());
    top(row, o, "24%");
    const box = node("div", "ugc-offer-box", row);
    if (o.kicker) node("div", "ugc-offer-kicker", box, o.kicker);
    const main = node("div", "ugc-offer-main", box);
    if (o.was) node("span", "ugc-offer-was", main, o.was);
    main.append(document.createTextNode(o.price || ""));
    if (o.sub) node("div", "ugc-offer-sub", box, o.sub);
    inOut(tl, row, o, "pop");
  };

  /* ugc-check: one checklist line ("✅ digestion") that pops in on its word. Stack several (one effect per line,
     same x, y stepping down, same until) to build a list that fills in one item at a time.
     opts: text, y="12%", x="20%" (left edge, so the lines align), check="✅" */
  FX["ugc-check"] = function (tl, o) {
    const row = node("div", "wm-node ugc-check", fx());
    top(row, o, "12%");
    row.style.left = o.x == null ? "20%" : typeof o.x === "number" ? o.x + "px" : o.x;
    node("span", "ugc-check-mark", row, o.check || "\u2705");
    node("span", "ugc-say ugc-check-text", row, o.text || "");
    inOut(tl, row, Object.assign({ exit: "cut" }, o), o.enter || "pop");
  };

  /* ugc-list: numbered list in native text, the "5 things worth your money" trend. The numbers ("1." … "5.") sit
     there from `at`; each item's text cuts in on its word and stays. One effect, so the rows always line up.
     opts: items [{text, at}], x="12%" (left edge), y="48%" (top), size=58 (px), step (row px, default size*1.22),
     outline true (solid black outline; false = the softer ugc-say stroke), exit "cut" */
  FX["ugc-list"] = function (tl, o) {
    const list = node("div", "wm-node ugc-list", fx());
    top(list, o, "48%");
    list.style.left = o.x == null ? "12%" : typeof o.x === "number" ? o.x + "px" : o.x;
    const size = o.size || 58, step = o.step || Math.round(size * 1.22);
    const cls = "ugc-say" + (o.outline === false ? "" : " ugc-outline");
    (o.items || []).forEach((it, i) => {
      const row = node("div", "ugc-list-row", list);
      row.style.height = step + "px";
      row.style.fontSize = size + "px";
      node("span", cls + " ugc-list-num", row, (i + 1) + ".");
      const txt = node("span", cls + " ugc-list-text", row, it.text || "");
      tl.set(txt, { autoAlpha: 0 }, 0);
      if (it.at != null) tl.set(txt, { autoAlpha: 1 }, it.at);
    });
    inOut(tl, list, Object.assign({ exit: "cut" }, o), o.enter || "cut");
  };

  /* ugc-acronym: letter stack in native text (B / D / S / M). The letters sit as hollow outlines from `at`;
     on its word each letter fills white and its line ("is for black") pops in beside it and stays.
     One font throughout (TikTok Sans), no boxes. opts: items [{letter, text, at}], y="15%", x="12%", step=118 (px),
     size=104 (letter px), allAt (pulse every letter) */
  FX["ugc-acronym"] = function (tl, o) {
    const stack = node("div", "wm-node ugc-acro", fx());
    top(stack, o, "15%");
    stack.style.left = o.x == null ? "12%" : typeof o.x === "number" ? o.x + "px" : o.x;
    const size = o.size || 104, step = o.step || 118;
    const letters = [];
    (o.items || []).forEach((it) => {
      const row = node("div", "ugc-acro-row", stack);
      row.style.height = step + "px";
      const letter = node("span", "ugc-acro-letter", row, it.letter);
      letter.style.fontSize = size + "px";
      letter.style.width = Math.round(size * 0.98) + "px";
      const line = node("span", "ugc-say ugc-acro-text", row, it.text || "");
      letters.push(letter);
      tl.set(line, { autoAlpha: 0 }, 0);
      if (it.at != null) {
        tl.set(letter, { attr: { class: "ugc-acro-letter lit" } }, it.at);
        tl.fromTo(letter, { scale: 1.35 }, { scale: 1, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, it.at);
        tl.fromTo(line, { autoAlpha: 0, scale: 0.86 }, { autoAlpha: 1, scale: 1, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, it.at);
      }
    });
    if (o.allAt != null) {
      letters.forEach((l, i) => {
        tl.fromTo(l, { scale: 1 }, { scale: 1.2, duration: DUR.fast, ease: EASE.out, yoyo: true, repeat: 1, immediateRender: false }, o.allAt + i * 0.08);
      });
    }
    inOut(tl, stack, Object.assign({ exit: "cut" }, o), "cut");
  };

  /* ugc-timer: running stopwatch in native text ("⏱️ 0:12.4") for speedrun demos. Counts from `from` to `to`
     seconds between `at` and `stop` (linear, so sped-up footage can show its real elapsed time), then freezes
     with a pop and holds until `until`. opts: from=0, to (s, required), stop, y="9%", icon="⏱️", tenths=true, size=88 */
  FX["ugc-timer"] = function (tl, o) {
    const row = node("div", "wm-node ugc-row ugc-timer-row", fx());
    top(row, o, "9%");
    const say_ = node("div", "ugc-say ugc-timer", row);
    if (o.size) say_.style.fontSize = o.size + "px";
    const icon = o.icon == null ? "\u23F1\uFE0F" : o.icon;
    const fmt = (v) => {
      const m = Math.floor(v / 60), s = v - m * 60;
      const ss = o.tenths === false ? String(Math.floor(s)).padStart(2, "0") : s.toFixed(1).padStart(4, "0");
      return (icon ? icon + " " : "") + m + ":" + ss;
    };
    const from = o.from || 0, stop = o.stop == null ? o.until : o.stop;
    const state = { v: from };
    say_.textContent = fmt(from);
    tl.to(state, { v: o.to, duration: Math.max(0.01, stop - o.at), ease: "none",
      onUpdate: () => { say_.textContent = fmt(state.v); } }, o.at);
    tl.fromTo(say_, { scale: 1.25 }, { scale: 1, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, stop);
    inOut(tl, row, Object.assign({ exit: "cut" }, o), o.enter || "cut");
  };

  /* ugc-text: small outlined line, e.g. a disclosure or legal line the brief requires.
     opts: text, y (default top safe), align="left"|"center" */
  FX["ugc-text"] = function (tl, o) {
    const el = node("div", "wm-node ugc-text", fx(), o.text || "");
    el.style.justifyContent = o.align === "center" ? "center" : "flex-start";
    top(el, o, "var(--safe-top)");
    inOut(tl, el, o, "fade");
  };
  /* ugc-image: a brand still (product shot, feature card) that pops in over the camera while the speaker keeps talking.
     The build links src into media/. opts: src, y="12%", width="82%" (of the text-safe column, ~760px in 9:16),
     clip (CSS inset to crop the still, e.g. "0 0 33% 0" drops the bottom third), radius=28.
     Card mode, when any of title/body/stats is set: the still sits in a dark card with live text under it,
     so a brand card's copy can be rewritten (or a baked-in line the brief bans left out).
     aspect ("1016 / 745") crops the still from the top; stats: [["3", "intensity levels"], ["99%", "wake rate"]]. */
  FX["ugc-image"] = function (tl, o) {
    const row = node("div", "wm-node ugc-row ugc-image-row", fx());
    top(row, o, "12%");
    const r = (o.radius == null ? 28 : o.radius) + "px";
    const card = o.title || o.body || o.stats;
    const holder = card ? node("div", "ugc-card", row) : row;
    const img = node("img", "ugc-image", holder);
    img.src = o.src;
    img.alt = "";
    if (card) {
      holder.style.width = o.width || "82%";
      holder.style.borderRadius = r;
      img.style.width = "100%";
      if (o.aspect) { img.style.aspectRatio = o.aspect; img.style.objectFit = "cover"; img.style.objectPosition = "top"; }
      if (o.title) node("div", "ugc-card-title", holder, o.title);
      if (o.body) node("div", "ugc-card-body", holder, o.body);
      if (o.stats) {
        const st = node("div", "ugc-card-stats", holder);
        o.stats.forEach(([v, l]) => { const c = node("div", "ugc-card-stat", st); node("b", "", c, v); node("span", "", c, l); });
      }
    } else {
      img.style.width = o.width || "82%";
      img.style.clipPath = `inset(${o.clip || "0"} round ${r})`;
    }
    // align "left"/"right": a cutout product (transparent PNG, radius 0) beside the speaker instead of centred over them.
    // rotate (deg) tilts it; sticker: true adds a white outline so it reads as a cutout sticker, not a floating object.
    if (o.align) row.style.justifyContent = o.align === "left" ? "flex-start" : "flex-end";
    if (o.rotate) img.style.rotate = o.rotate + "deg";
    if (o.x != null) img.style[o.align === "right" ? "marginRight" : "marginLeft"] = o.x + "px";  // nudge past the column edge
    if (o.sticker) img.classList.add("ugc-sticker-cut");
    inOut(tl, row, o, o.enter || "pop");
    // draw (s): wipes the image in left to right after it lands, e.g. a chart line drawing itself.
    if (o.draw && !card) {
      tl.fromTo(img, { clipPath: `inset(0% 100% 0% 0% round ${r})` },
        { clipPath: `inset(0% 0% 0% 0% round ${r})`, duration: o.draw, ease: "power1.inOut", immediateRender: false }, o.at + (o.drawDelay || 0));
      if (o.at > 0) tl.set(img, { clipPath: `inset(0% 100% 0% 0% round ${r})` }, 0);
    }
  };

  /* ugc-levels: "testosterone by age" style card. A row of people silhouettes, each filling bottom-up to its
     level in turn, an age under each. Modelled on a viral reel's red-figures chart.
     opts: title, sub, items [{label, level 0-1}], fillAt (s, first fill), step 0.16 (s between figures),
     fill "#F5C34B", empty "rgba(255,255,255,.16)", bg "#1f3a36", border "#F5C34B", titleColor, width 760 (px), y "12%" */
  FX["ugc-levels"] = function (tl, o) {
    const row = node("div", "wm-node ugc-row", fx());
    top(row, o, "12%");
    const card = node("div", "ugc-levels", row);
    card.style.width = (o.width || 760) + "px";
    card.style.background = o.bg || "#1f3a36";
    card.style.borderColor = o.border || "#F5C34B";
    if (o.title) node("div", "ugc-levels-title", card, o.title).style.color = o.titleColor || "";
    if (o.sub) node("div", "ugc-levels-sub", card, o.sub);
    const figs = node("div", "ugc-levels-row", card);
    const fill = o.fill || "#F5C34B", empty = o.empty || "rgba(255,255,255,.16)";
    const at = o.fillAt == null ? o.at + 0.3 : o.fillAt, step = o.step == null ? 0.16 : o.step;
    // One person in a 40x100 box: head, torso, arms, legs. Used as a clip so the fill rect reads as a body.
    const body = '<circle cx="20" cy="9" r="8"/><rect x="9" y="19" width="22" height="38" rx="7"/>' +
      '<rect x="2" y="20" width="6" height="34" rx="3"/><rect x="32" y="20" width="6" height="34" rx="3"/>' +
      '<rect x="10" y="50" width="9" height="49" rx="4"/><rect x="21" y="50" width="9" height="49" rx="4"/>';
    (o.items || []).forEach((it, i) => {
      const col = node("div", "ugc-levels-col", figs);
      const id = `lv${Math.round(o.at * 100)}_${i}`;
      col.innerHTML = `<svg viewBox="0 0 40 100" class="ugc-levels-fig"><defs><clipPath id="${id}">${body}</clipPath></defs>` +
        `<g clip-path="url(#${id})"><rect width="40" height="100" fill="${empty}"/>` +
        `<rect class="lv-fill" x="0" y="100" width="40" height="0" fill="${fill}"/></g></svg>`;
      node("div", "ugc-levels-label", col, it.label);
      const h = 100 * Math.max(0, Math.min(1, it.level));
      tl.fromTo(col.querySelector(".lv-fill"), { attr: { y: 100, height: 0 } },
        { attr: { y: 100 - h, height: h }, duration: 0.45, ease: EASE.out, immediateRender: false }, at + i * step);
    });
    inOut(tl, row, o, o.enter || "pop");
  };

  /* ugc-tag: TikTok color-block text. Each chip is a solid fill (e.g. the box's own color) with heavy
     condensed uppercase, popping in tilted with an overshoot. One chip for a label ("PINK 🩷"), or several
     for a title that builds word by word in different colors.
     opts: chips [{text, color, ink?, at?}] (or text + color for one chip; a chip's own `at` lands it on its word), y="20%", size=84 (px), stagger=0.09 (s),
     tilt=3 (deg; chips alternate left/right), maxWidth=900 (px) */
  FX["ugc-tag"] = function (tl, o) {
    const row = node("div", "wm-node ugc-row ugc-tagrow", fx());
    top(row, o, "20%");
    row.style.maxWidth = (o.maxWidth || 900) + "px";
    row.style.margin = "0 auto";
    // Dark ink on light fills (yellow, bamboo, pastel), white on the rest.
    const lum = (hex) => { const n = parseInt(hex.slice(1), 16); return (0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255; };
    const chips = o.chips || [{ text: o.text, color: o.color, ink: o.ink }];
    const tilt = o.tilt == null ? 3 : o.tilt;
    chips.forEach((c, i) => {
      const color = c.color || "#FFFFFF";
      const el = node("span", "ugc-tag", row, c.text);
      el.style.background = color;
      el.style.color = c.ink || (lum(color) > 0.62 ? "#111111" : "#FFFFFF");
      if (lum(color) < 0.12) el.style.boxShadow = "inset 0 0 0 4px #FFFFFF, 0 6px 0 rgba(0, 0, 0, 0.28), 0 10px 24px rgba(0, 0, 0, 0.25)"; // near-black fills get a white ring so they read on dark footage
      if (o.size) el.style.fontSize = o.size + "px";
      const rot = chips.length > 1 ? (i % 2 ? tilt : -tilt) : -tilt;
      const at = c.at != null ? c.at : o.at + i * (o.stagger == null ? 0.09 : o.stagger); // per-chip at: chips land on their words
      tl.fromTo(el, { autoAlpha: 0, scale: 0.4, rotation: rot * 3 }, { autoAlpha: 1, scale: 1, rotation: rot, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, at);
    });
    inOut(tl, row, Object.assign({ exit: "cut" }, o), "cut");
  };

  /* ugc-reply: TikTok's "Reply to @user's comment" sticker, the white bubble a video reply opens on.
     opts: user, text, initial (avatar letter), avatarColor="#9AA0A6", y="14%", width=760 (px) */
  FX["ugc-reply"] = function (tl, o) {
    const row = node("div", "wm-node ugc-row", fx());
    top(row, o, "14%");
    const card = node("div", "ugc-reply", row);
    if (o.width) card.style.maxWidth = o.width + "px";
    const av = node("div", "ugc-reply-av", card, (o.initial || (o.user || "?").replace(/^@/, "")[0] || "?").toUpperCase());
    if (o.avatarColor) av.style.background = o.avatarColor;
    const body = node("div", "ugc-reply-body", card);
    node("div", "ugc-reply-head", body, `Reply to ${o.user || "user"}'s comment`);
    node("div", "ugc-reply-text", body, o.text || "");
    inOut(tl, row, o, o.enter || "pop");
  };

  /* ugc-review: real customer review cards. White card, five gold stars, the quote word
     for word, "Verified buyer". Cards show one at a time in the same spot (each replaces the last; a stacked list
     reads as clutter), popping in with a small alternating tilt. An optional summary chip ("4.9★ · 300+ five-star
     reviews") sits above the card for the whole run.
     opts: items [{text, at, name="Verified buyer", stars=5, title}], summary, y="14%", width=820 (px), size=50 (quote px), tilt=2
     layout "stars" (clean, puts the five stars first): big gold stars centred on top,
     bold title, the review below in regular weight, name + check at the bottom. pile true: each card stays up and the
     next lands on top, offset and tilted (a burst of reviews popping up), all cut at `until`. */
  FX["ugc-review"] = function (tl, o) {
    const wrap = node("div", "wm-node ugc-row ugc-review-wrap", fx());
    top(wrap, o, "14%");
    if (o.summary) node("div", "ugc-review-sum", wrap, o.summary);
    const stage = node("div", "ugc-review-stage", wrap);
    const items = o.items || [];
    const tilt = o.tilt == null ? 2 : o.tilt;
    items.forEach((it, i) => {
      const card = node("div", "ugc-review" + (o.layout === "stars" ? " ugc-review--stars" : ""), stage);
      if (o.width) card.style.width = o.width + "px";
      let q;
      if (o.layout === "stars") {
        node("div", "ugc-review-bigstars", card, "\u2605".repeat(it.stars || 5));
        if (it.title) node("div", "ugc-review-title", card, it.title);
        if (it.text) q = node("div", "ugc-review-body", card, it.text);
        node("div", "ugc-review-who", card, (it.name || "Verified buyer") + " \u2714\uFE0E");
      } else {
        const head = node("div", "ugc-review-head", card);
        node("span", "ugc-review-stars", head, "\u2605".repeat(it.stars || 5));
        node("span", "ugc-review-name", head, it.name || "Verified buyer \u2714");
        q = node("div", "ugc-review-text", card, "\u201C" + (it.text || "") + "\u201D");
      }
      if (o.size && q) q.style.fontSize = o.size + "px";
      const at = it.at != null ? it.at : o.at + i * 1.2;
      const end = o.pile || i + 1 >= items.length ? o.until : (items[i + 1].at != null ? items[i + 1].at : o.at + (i + 1) * 1.2);
      const rot = o.pile ? [-5, 4, -2, 6][i % 4] : (i % 2 ? tilt : -tilt);
      if (o.pile) tl.set(card, { x: [-40, 50, -20, 30][i % 4], y: i * 60 }, 0);
      tl.set(card, { autoAlpha: 0 }, 0);
      tl.fromTo(card, { autoAlpha: 0, scale: 0.6, rotation: rot * 3 }, { autoAlpha: 1, scale: 1, rotation: rot, duration: DUR.fast || 0.18, ease: EASE.settle, immediateRender: false }, at);
      tl.set(card, { autoAlpha: 0 }, end);
    });
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), "cut");
  };

  /* ugc-streak: a week of day boxes. Starts from `start` (one char per day: x = ❌ skipped, v = ✅, - = empty),
     then from `fillAt` every box flips to ✅ one by one (`step` apart), e.g. "it makes it hard to take every day"
     -> "with this you can actually take it every day". opts: start="x-xvx--", fillAt, step=0.12,
     days=["M","T","W","T","F","S","S"], label (small line above), y="16%", size=96 (box px) */
  FX["ugc-streak"] = function (tl, o) {
    const wrap = node("div", "wm-node ugc-row ugc-streak-wrap", fx());
    top(wrap, o, "16%");
    const col = node("div", "ugc-streak-col", wrap);
    if (o.label) node("div", "ugc-say ugc-streak-label", col, o.label);
    const row = node("div", "ugc-streak", col);
    const days = o.days || ["M", "T", "W", "T", "F", "S", "S"];
    const start = (o.start || "x-xvx--").padEnd(days.length, "-");
    const glyph = (c) => (c === "x" ? "❌" : c === "v" ? "✅" : "");
    const size = o.size || 96, step = o.step == null ? 0.12 : o.step;
    days.forEach((d, i) => {
      const cell = node("div", "ugc-streak-cell", row);
      const box = node("div", "ugc-streak-box", cell);
      box.style.width = box.style.height = size + "px";
      box.style.fontSize = Math.round(size * 0.56) + "px";
      const mark = node("span", "ugc-streak-mark", box, glyph(start[i]));
      const done = node("span", "ugc-streak-mark", box, "\u2705");
      tl.set(done, { autoAlpha: 0 }, 0);
      node("div", "ugc-streak-day", cell, d);
      if (o.fillAt != null) {
        const t = o.fillAt + i * step;
        tl.set(mark, { autoAlpha: 0 }, t);
        tl.set(done, { autoAlpha: 1 }, t);
        tl.set(box, { attr: { class: "ugc-streak-box on" } }, t);
        tl.fromTo(box, { scale: 1.3 }, { scale: 1, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, t);
      }
    });
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), o.enter || "pop");
  };

  /* ugc-meter: a labelled slider ("grit level") whose knob slides between two ends and tints from green (left)
     to red (right). Not a measurement: a visual for something said ("you feel the grit" -> "tastes like nothing").
     opts: label, left="none", right="sand", value=0..1 (start), moves [{at, to}], y="16%", width=760 (px) */
  FX["ugc-meter"] = function (tl, o) {
    const wrap = node("div", "wm-node ugc-row", fx());
    top(wrap, o, "16%");
    const col = node("div", "ugc-meter", wrap);
    col.style.width = (o.width || 760) + "px";
    if (o.label) node("div", "ugc-say ugc-meter-label", col, o.label);
    const track = node("div", "ugc-meter-track", col);
    const fill = node("div", "ugc-meter-fill", track);
    const knob = node("div", "ugc-meter-knob", track);
    const ends = node("div", "ugc-meter-ends", col);
    node("span", "ugc-say ugc-meter-end", ends, o.left == null ? "none" : o.left);
    node("span", "ugc-say ugc-meter-end", ends, o.right == null ? "sand" : o.right);
    // green on the left end by default; good: "right" puts green on the right (trash ← → gas)
    const tint = (v) => `hsl(${Math.round(o.good === "right" ? 130 * v : 130 - 130 * v)}, 85%, 52%)`;
    const st = { v: o.value == null ? 0 : o.value };
    const paint = () => {
      const v = Math.min(1, Math.max(0, st.v)); // the settle ease overshoots; a negative width would be ignored
      const pct = (v * 100).toFixed(2) + "%";
      knob.style.left = pct; fill.style.width = pct;
      knob.style.background = tint(v); fill.style.background = tint(v);
    };
    paint();
    tl.set(st, { v: st.v, onUpdate: paint, onComplete: paint }, o.at);
    (o.moves || []).forEach((m) => {
      tl.to(st, { v: m.to, duration: m.dur || 0.55, ease: EASE.settle, onUpdate: paint }, m.at);
      tl.fromTo(knob, { scale: 1.35 }, { scale: 1, duration: DUR.reveal, ease: EASE.settle, immediateRender: false }, m.at);
    });
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), o.enter || "pop");
  };
  /* ugc-battery: a phone-style battery that drains (or charges) while the speaker talks, tinting green -> red as it drops.
     A visual for something said ("less energy overall"), not a measurement: no percentage shown. 
     opts: label (text above), from 0.9, to 0.12 (0..1), drainAt (s, default at + 0.3), dur 1.4 (s), width 420 (px), y "16%" */
  FX["ugc-battery"] = function (tl, o) {
    const wrap = node("div", "wm-node ugc-row", fx());
    top(wrap, o, "16%");
    const col = node("div", "ugc-battery-col", wrap);
    if (o.label) node("div", "ugc-say ugc-shadow ugc-battery-label", col, o.label);
    const bat = node("div", "ugc-battery", col);
    bat.style.width = (o.width || 420) + "px";
    const fill = node("div", "ugc-battery-fill", bat);
    const st = { v: o.from == null ? 0.9 : o.from };
    const paint = () => {
      const v = Math.min(1, Math.max(0, st.v));
      fill.style.width = (v * 100).toFixed(2) + "%";
      fill.style.background = `hsl(${Math.round(Math.max(0, (v - 0.1) / 0.8) * 120)}, 85%, 50%)`;
    };
    paint();
    tl.set(st, { v: st.v, onUpdate: paint, onComplete: paint }, o.at);
    const at = o.drainAt == null ? o.at + 0.3 : o.drainAt;
    tl.to(st, { v: o.to == null ? 0.12 : o.to, duration: o.dur || 1.4, ease: "power2.inOut", onUpdate: paint }, at);
    // low-battery blink once it bottoms out
    tl.fromTo(fill, { opacity: 1 }, { opacity: 0.35, duration: 0.18, yoyo: true, repeat: 3, ease: "none", immediateRender: false }, at + (o.dur || 1.4));
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), o.enter || "pop");
  };

  /* ugc-absorb: "carrier" animation. Mineral dots float above a wall, an amber carrier ring wraps each one
     (carryAt), then they pass through the wall into the body (passAt), which glows. Made for a supplement
     claim: a picture of "helps your body use the minerals", not a measurement.
     opts: title, sub, footer (text that lands with passAt), minerals [{sym, color}] (default Zn/Mg/B x2),
     carrier "#C8812A", carryAt, passAt, body "your body", width 760 (px), y "10%" */
  FX["ugc-absorb"] = function (tl, o) {
    const row = node("div", "wm-node ugc-row", fx());
    top(row, o, "10%");
    const card = node("div", "ugc-levels ugc-absorb", row);
    card.style.width = (o.width || 760) + "px";
    card.style.background = o.bg || "#000";
    card.style.borderColor = o.border || "#222";
    if (o.title) node("div", "ugc-levels-title", card, o.title).style.color = o.titleColor || "#F5C34B";
    if (o.sub) node("div", "ugc-levels-sub", card, o.sub);
    const ms = o.minerals || [["Zn", "#FFD400"], ["Mg", "#7AD7F0"], ["B", "#B9F27C"], ["Zn", "#FFD400"], ["Mg", "#7AD7F0"], ["B", "#B9F27C"]]
      .map((m) => Array.isArray(m) ? { sym: m[0], color: m[1] } : m);
    const W = 700, H = 330, wallY = 150, carrier = o.carrier || "#C8812A";
    const gap = W / (ms.length + 1);
    let svg = `<svg viewBox="0 0 ${W} ${H}" class="ugc-absorb-svg">` +
      `<rect class="ab-body" x="0" y="${wallY + 14}" width="${W}" height="${H - wallY - 14}" rx="22" fill="${carrier}" opacity="0.10"/>` +
      `<text x="${W / 2}" y="${H - 20}" text-anchor="middle" class="ab-body-label">${o.body || "your body"}</text>` +
      `<path d="M0 ${wallY} ${Array.from({ length: 14 }, (_, k) => `Q ${(k + 0.5) * W / 14} ${wallY + (k % 2 ? 12 : -12)} ${(k + 1) * W / 14} ${wallY}`).join(" ")}" ` +
      `stroke="rgba(255,255,255,.55)" stroke-width="6" stroke-dasharray="16 12" fill="none"/>`;
    ms.forEach((m, i) => {
      // outer g places the dot; GSAP moves the inner one (tweening y on the outer would drop its translate)
      svg += `<g transform="translate(${gap * (i + 1)} 70)"><g class="ab-dot">` +
        `<circle class="ab-ring" r="40" fill="none" stroke="${carrier}" stroke-width="9" opacity="0"/>` +
        `<circle r="28" fill="${m.color}"/><text y="10" text-anchor="middle" class="ab-sym">${m.sym}</text></g></g>`;
    });
    card.insertAdjacentHTML("beforeend", svg + "</svg>");
    const foot = o.footer ? node("div", "ugc-levels-sub ugc-absorb-foot", card, o.footer) : null;
    const dots = [...card.querySelectorAll(".ab-dot")];
    const carryAt = o.carryAt == null ? o.at + 0.4 : o.carryAt, passAt = o.passAt == null ? carryAt + 0.9 : o.passAt;
    // idle bob while they wait above the wall
    dots.forEach((d, i) => tl.fromTo(d, { y: 0 }, { y: -10, duration: 0.4, yoyo: true, repeat: 1, ease: "sine.inOut", immediateRender: false }, o.at + i * 0.07));
    dots.forEach((d, i) => tl.fromTo(d.querySelector(".ab-ring"), { opacity: 0, scale: 1.8, transformOrigin: "50% 50%" },
      { opacity: 1, scale: 1, duration: 0.35, ease: EASE.settle, immediateRender: false }, carryAt + i * 0.07));
    dots.forEach((d, i) => tl.fromTo(d, { y: 0 }, { y: 165, duration: 0.55, ease: "power2.in", immediateRender: false }, passAt + i * 0.09));
    tl.fromTo(card.querySelector(".ab-body"), { opacity: 0.10 }, { opacity: 0.45, duration: 0.5, ease: EASE.out, immediateRender: false }, passAt + 0.4);
    if (foot) { tl.set(foot, { autoAlpha: 0 }, 0); tl.fromTo(foot, { autoAlpha: 0, y: 12 }, { autoAlpha: 1, y: 0, duration: DUR.base, ease: EASE.out, immediateRender: false }, passAt + 0.3); }
    inOut(tl, row, o, o.enter || "pop");
  };

  /* ugc-body-absorb: a person silhouette with mineral dots floating either side. An amber carrier ring wraps each
     dot (carryAt), then they fly into the body one by one (passAt) and the body fills up gold as they land.
     A picture of the body absorbing the minerals, not a measurement.
     opts: title, sub, footer, minerals [{sym, color}] (default Zn/Mg/B x2), carrier "#C8812A", fill "#F5C34B",
     carryAt, passAt, step 0.09 (s between dots), level 0.9 (how full the body ends), width 760 (px), y "8%" */
  FX["ugc-body-absorb"] = function (tl, o) {
    const row = node("div", "wm-node ugc-row", fx());
    top(row, o, "8%");
    const card = node("div", "ugc-levels ugc-absorb", row);
    card.style.width = (o.width || 760) + "px";
    card.style.background = o.bg || "#000";
    card.style.borderColor = o.border || "#222";
    if (o.title) node("div", "ugc-levels-title", card, o.title).style.color = o.titleColor || "#F5C34B";
    if (o.sub) node("div", "ugc-levels-sub", card, o.sub);
    const ms = (o.minerals || [["Zn", "#FFD400"], ["Mg", "#7AD7F0"], ["B", "#B9F27C"], ["Zn", "#FFD400"], ["Mg", "#7AD7F0"], ["B", "#B9F27C"]])
      .map((m) => Array.isArray(m) ? { sym: m[0], color: m[1] } : m);
    const W = 700, H = 400, carrier = o.carrier || "#C8812A", fill = o.fill || "#F5C34B";
    const id = `ba${Math.round(o.at * 100)}`;
    // the ugc-levels person (40x100 box), scaled 3.3x and centred
    const body = '<circle cx="20" cy="9" r="8"/><rect x="9" y="19" width="22" height="38" rx="7"/>' +
      '<rect x="2" y="20" width="6" height="34" rx="3"/><rect x="32" y="20" width="6" height="34" rx="3"/>' +
      '<rect x="10" y="50" width="9" height="49" rx="4"/><rect x="21" y="50" width="9" height="49" rx="4"/>';
    const sc = 3.75, bx = W / 2 - 20 * sc, by = 10, bh = 100 * sc;
    let svg = `<svg viewBox="0 0 ${W} ${H}" class="ugc-absorb-svg"><defs><clipPath id="${id}" transform="translate(${bx} ${by}) scale(${sc})">${body}</clipPath></defs>` +
      `<g clip-path="url(#${id})"><rect x="0" y="0" width="${W}" height="${H}" fill="rgba(255,255,255,.22)"/>` +
      `<rect class="ba-fill" x="0" y="${by + bh}" width="${W}" height="0" fill="${fill}"/></g>` +
      `<g class="ba-glow" opacity="0"><g transform="translate(${bx} ${by}) scale(${sc})" fill="none" stroke="${fill}" stroke-width="1.6">${body}</g></g>`;
    const half = Math.ceil(ms.length / 2);
    const pos = ms.map((_, i) => { const left = i < half, k = left ? i : i - half; return [left ? 120 : W - 120, 70 + k * ((H - 130) / Math.max(1, half - 1))]; });
    ms.forEach((m, i) => {
      svg += `<g transform="translate(${pos[i][0]} ${pos[i][1]})"><g class="ab-dot">` +
        `<circle class="ab-ring" r="40" fill="none" stroke="${carrier}" stroke-width="9" opacity="0"/>` +
        `<circle r="28" fill="${m.color}"/><text y="10" text-anchor="middle" class="ab-sym">${m.sym}</text></g></g>`;
    });
    card.insertAdjacentHTML("beforeend", svg + "</svg>");
    const foot = o.footer ? node("div", "ugc-levels-sub ugc-absorb-foot", card, o.footer) : null;
    const dots = [...card.querySelectorAll(".ab-dot")];
    const carryAt = o.carryAt == null ? o.at + 0.4 : o.carryAt, passAt = o.passAt == null ? carryAt + 0.9 : o.passAt;
    const step = o.step == null ? 0.09 : o.step, fly = 0.35;
    dots.forEach((d, i) => tl.fromTo(d, { y: 0 }, { y: -10, duration: 0.4, yoyo: true, repeat: 1, ease: "sine.inOut", immediateRender: false }, o.at + i * 0.07));
    dots.forEach((d, i) => tl.fromTo(d.querySelector(".ab-ring"), { opacity: 0, scale: 1.8, transformOrigin: "50% 50%" },
      { opacity: 1, scale: 1, duration: 0.35, ease: EASE.settle, immediateRender: false }, carryAt + i * 0.07));
    // into the chest, shrinking as they're taken in
    const tx = W / 2, ty = by + 40 * sc;
    dots.forEach((d, i) => tl.fromTo(d, { x: 0, y: 0, scale: 1, autoAlpha: 1 },
      { x: tx - pos[i][0], y: ty - pos[i][1], scale: 0.3, autoAlpha: 0, duration: fly, ease: "power2.in", immediateRender: false }, passAt + i * step));
    const lv = bh * (o.level == null ? 0.9 : o.level);
    tl.fromTo(card.querySelector(".ba-fill"), { attr: { y: by + bh, height: 0 } },
      { attr: { y: by + bh - lv, height: lv }, duration: fly + step * (dots.length - 1), ease: "power1.inOut", immediateRender: false }, passAt + fly * 0.6);
    tl.fromTo(card.querySelector(".ba-glow"), { opacity: 0 }, { opacity: 1, duration: 0.25, yoyo: true, repeat: 1, ease: "none", immediateRender: false },
      passAt + fly + step * (dots.length - 1));
    if (foot) { tl.set(foot, { autoAlpha: 0 }, 0); tl.fromTo(foot, { autoAlpha: 0, y: 12 }, { autoAlpha: 1, y: 0, duration: DUR.base, ease: EASE.out, immediateRender: false }, passAt + 0.3); }
    inOut(tl, row, o, o.enter || "pop");
  };

  /* ugc-title: a stacked series title: small kicker line, big bubbly Fredoka title, emoji under it; each line pops
     in a beat after the one above, e.g. a "dessert series / gas or trash? / 🍰" hook.
     opts: kicker, text, emoji, words [{text, color}] (per-word fills instead of text), color "#FFD400", y "40%",
     size 132, tilt -3 */
  FX["ugc-title"] = function (tl, o) {
    const col = node("div", "wm-node ugc-title", fx());
    top(col, o, "40%");
    const parts = [];
    if (o.kicker) parts.push(node("div", "ugc-title-kicker", col, o.kicker));
    const main = node("div", "ugc-title-main", col);
    if (o.size) main.style.fontSize = o.size + "px";
    main.style.rotate = (o.tilt == null ? -3 : o.tilt) + "deg";
    (o.words || [{ text: o.text, color: o.color }]).forEach((w, i) => {
      if (i) main.append(document.createTextNode(" "));
      node("span", "", main, w.text).style.color = w.color || o.color || "#FFD400";
    });
    parts.push(main);
    if (o.emoji) parts.push(node("div", "ugc-title-emoji", col, o.emoji));
    parts.forEach((el, i) => {
      tl.fromTo(el, { autoAlpha: 0, scale: 0.3 }, { autoAlpha: 1, scale: 1, duration: DUR.slow, ease: "back.out(2.4)", immediateRender: false }, o.at + i * 0.14);
    });
    inOut(tl, col, Object.assign({ exit: "cut" }, o), "cut");
  };

  /* ugc-sticker: a big emoji (or a short word) slapped on like a TikTok sticker: pops in with an overshoot at a
     tilt, optionally wiggles while it's up, pops out. For emotion beats (😤 on a frustrating line, ✨ on the after).
     opts: text, x="70%" (centre), y="30%" (centre), size 150, rotate -12, wiggle false, exit "pop"|"cut" */
  FX["ugc-sticker"] = function (tl, o) {
    const el = node("div", "wm-node ugc-sticker", fx(), o.text || "");
    el.style.left = o.x || "70%";
    top(el, o, "30%");
    if (o.size) el.style.fontSize = o.size + "px";
    const rot = o.rotate == null ? -12 : o.rotate;
    tl.set(el, { autoAlpha: 0, scale: 0, rotation: rot - 25, xPercent: -50, yPercent: -50 }, 0);
    tl.to(el, { autoAlpha: 1, scale: 1, rotation: rot, duration: DUR.slow, ease: "back.out(2.6)" }, o.at);
    if (o.wiggle) {
      const n = Math.max(1, Math.floor((o.until - o.at - DUR.slow - 0.1) / 0.24));
      for (let i = 0; i < n; i++)
        tl.to(el, { rotation: rot + (i % 2 ? -7 : 7), duration: 0.12, ease: "sine.inOut", yoyo: true, repeat: 1 }, o.at + DUR.slow + i * 0.24);
    }
    if (o.exit === "cut") tl.set(el, { autoAlpha: 0 }, o.until);
    else tl.to(el, { autoAlpha: 0, scale: 0, duration: DUR.base, ease: "back.in(2)" }, o.until - DUR.base);
  };

  /* ugc-burst: a pile of cutout product shots that pop in one by one (each with an overshoot at its own tilt) and
     all pop out together. For "so many colors": every colorway slapped over the shot. Pair each item's `at` with
     a pop sfx. opts: items [{src, x="50%", y="40%" (centre), width=340 (px), rotate=0, at}], sticker true (white outline) */
  FX["ugc-burst"] = function (tl, o) {
    (o.items || []).forEach((it, i) => {
      const img = node("img", "wm-node ugc-burst-item", fx());
      img.src = it.src;
      img.alt = "";
      img.style.left = it.x || "50%";
      img.style.top = it.y || "40%";
      img.style.width = (it.width || o.width || 340) + "px";
      if (o.sticker !== false) img.classList.add("ugc-sticker-cut");
      const rot = it.rotate || 0, at = it.at != null ? it.at : o.at + i * (o.stagger || 0.12);
      tl.set(img, { autoAlpha: 0, scale: 0, rotation: rot - 18, xPercent: -50, yPercent: -50 }, 0);
      tl.to(img, { autoAlpha: 1, scale: 1, rotation: rot, duration: DUR.base, ease: "back.out(2.4)" }, at);
      tl.to(img, { autoAlpha: 0, scale: 0, duration: DUR.fast || 0.18, ease: "back.in(2)" }, o.until - (DUR.fast || 0.18));
    });
  };

  /* ugc-doodle: an animated cartoon sticker (flat colours, thick ink outline, white die-cut border) that acts out a
     line, e.g. "three reasons": a clock, a plant that droops then springs up, a hose spraying.
     kind "clock": a stopwatch whose hand ticks round, then laps fast on `key`.
     kind "plant": droops with a sad face, springs upright with sparkles on `key`.
     kind "hose": a few drops sputter from `key`, full spray arc from `key2`; `flip` (default true) aims it up and right.
     Every frame is a pure function of time (one linear proxy tween), so seeking and parallel renders are exact.
     opts: kind, key (s, absolute), key2, x "27%", y "31%" (centre), size 1 (1 = about 340 px wide), rotate -6, exit "pop"|"cut" */
  const DOODLE_INK = "#1B1B1F";
  function doodleSvg(kind, uid, out) {
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg");
    out.svg = svg;
    svg.setAttribute("viewBox", "-260 -260 520 520");
    svg.setAttribute("class", "ugc-doodle-svg");
    const el = (tag, a, p) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
    const defs = el("defs", {}, svg);
    defs.innerHTML = `<filter id="dd${uid}" x="-30%" y="-30%" width="160%" height="160%">` +
      `<feMorphology in="SourceAlpha" operator="dilate" radius="11" result="fat"/><feFlood flood-color="#fff"/><feComposite in2="fat" operator="in" result="border"/>` +
      `<feGaussianBlur in="fat" stdDeviation="9" result="blur"/><feOffset in="blur" dy="10" result="off"/><feFlood flood-color="#000" flood-opacity="0.35"/>` +
      `<feComposite in2="off" operator="in" result="shadow"/><feMerge><feMergeNode in="shadow"/><feMergeNode in="border"/><feMergeNode in="SourceGraphic"/></feMerge></filter>`;
    const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
    const seg = (t, a, b) => clamp((t - a) / (b - a));
    const lerp = (a, b, p) => a + (b - a) * p;
    const back = (p) => { const c = 1.7; return 1 + (c + 1) * Math.pow(p - 1, 3) + c * Math.pow(p - 1, 2); };
    const out3 = (p) => 1 - Math.pow(1 - p, 3);
    const S = { stroke: DOODLE_INK, "stroke-width": 9, "stroke-linejoin": "round", "stroke-linecap": "round" };
    const face = (g, x, y) => {
      const e = [-1, 1].map((sx) => ({
        open: el("ellipse", { cx: x + sx * 26, cy: y, rx: 9, ry: 13, fill: DOODLE_INK }, g),
        hi: el("circle", { cx: x + sx * 26 - 3, cy: y - 5, r: 3.5, fill: "#fff" }, g),
        happy: el("path", { d: `M${x + sx * 26 - 12} ${y + 3}q12 -14 24 0`, fill: "none", ...S, "stroke-width": 7 }, g),
      }));
      return (h) => e.forEach((o) => { o.open.style.display = o.hi.style.display = h ? "none" : ""; o.happy.style.display = h ? "" : "none"; });
    };
    const sticker = (p) => el("g", { filter: `url(#dd${uid})` }, p);

    if (kind === "clock") {
      const g = sticker(svg);
      el("rect", { x: -26, y: -196, width: 52, height: 40, rx: 10, fill: "#FFC93C", ...S }, g);
      el("rect", { x: -40, y: -214, width: 80, height: 26, rx: 10, fill: "#FF5A4E", ...S }, g);
      el("rect", { x: 108, y: -150, width: 34, height: 26, rx: 8, fill: "#FF5A4E", ...S, transform: "rotate(40 125 -137)" }, g);
      el("circle", { cx: 0, cy: 0, r: 160, fill: "#FF5A4E", ...S }, g);
      el("circle", { cx: 0, cy: 0, r: 126, fill: "#FFFDF7", ...S, "stroke-width": 7 }, g);
      for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6, r1 = i % 3 ? 108 : 98; el("line", { x1: Math.sin(a) * r1, y1: -Math.cos(a) * r1, x2: Math.sin(a) * 118, y2: -Math.cos(a) * 118, stroke: DOODLE_INK, "stroke-width": i % 3 ? 5 : 8, "stroke-linecap": "round" }, g); }
      const trail = el("path", { fill: "#FFC93C", opacity: 0.85 }, g);
      const hand = el("g", {}, g);
      el("line", { x1: 0, y1: 18, x2: 0, y2: -104, stroke: DOODLE_INK, "stroke-width": 9, "stroke-linecap": "round" }, hand);
      el("circle", { cx: 0, cy: 0, r: 15, fill: DOODLE_INK }, g);
      const lines = el("g", { opacity: 0 }, svg);
      for (const a of [-35, -15, 5]) { const r = a === -15 ? 228 : 212, s = Math.sin(a * Math.PI / 180), c = Math.cos(a * Math.PI / 180); el("path", { d: `M${s * r} ${-c * r}l${s * 44} ${-c * 44}`, stroke: "#fff", "stroke-width": 12, "stroke-linecap": "round" }, lines); }
      return (t, tk) => {
        const fast = seg(t, tk, tk + 0.55), ang = t * 90 + out3(fast) * 360;
        hand.setAttribute("transform", `rotate(${ang.toFixed(2)})`);
        const on = fast > 0 && fast < 1, a0 = (ang - 140) * Math.PI / 180, a1 = ang * Math.PI / 180, r = 100;
        trail.setAttribute("d", on ? `M0 0L${Math.sin(a0) * r} ${-Math.cos(a0) * r}A${r} ${r} 0 0 1 ${Math.sin(a1) * r} ${-Math.cos(a1) * r}Z` : "");
        lines.setAttribute("opacity", on ? 1 : 0);
      };
    }
    if (kind === "plant") {
      const g = sticker(svg);
      const stem = el("path", { fill: "none", stroke: DOODLE_INK, "stroke-width": 30, "stroke-linecap": "round" }, g);
      const stemIn = el("path", { fill: "none", stroke: "#3FB66B", "stroke-width": 15, "stroke-linecap": "round" }, g);
      const leaves = [0.42, 0.7, 0.98].map((u, i) => ({ u, side: i % 2 ? -1 : 1, e: el("path", { d: "M0 0C24 -30 76 -34 112 0C76 34 24 30 0 0Z", fill: i === 2 ? "#5FD38A" : "#3FB66B", ...S, "stroke-width": 7 }, g) }));
      el("path", { d: "M-120 40L120 40L96 210L-96 210Z", fill: "#E8774A", ...S }, g);
      el("rect", { x: -138, y: 8, width: 276, height: 54, rx: 14, fill: "#F08D5F", ...S }, g);
      const mood = face(g, 0, 120);
      const mouth = el("path", { fill: "none", ...S, "stroke-width": 7 }, g);
      const spark = el("g", { opacity: 0 }, svg);
      for (const [x, y, s] of [[-170, -260, 1], [170, -300, 0.8], [140, -150, 0.6]]) el("path", { d: "M0 -26L7 -7L26 0L7 7L0 26L-7 7L-26 0L-7 -7Z", fill: "#FFE14D", ...S, "stroke-width": 5, transform: `translate(${x} ${y}) scale(${s})` }, spark);
      const Pq = (p0, c, p1, u) => [(1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p1[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p1[1]];
      const Tq = (p0, c, p1, u) => Math.atan2(2 * (1 - u) * (c[1] - p0[1]) + 2 * u * (p1[1] - c[1]), 2 * (1 - u) * (c[0] - p0[0]) + 2 * u * (p1[0] - c[0]));
      return (t, tk) => {
        const up = t < tk ? 0 : back(seg(t, tk, tk + 0.45)), wob = (1 - clamp(up)) * Math.sin(t * 5) * 6;
        const p0 = [0, 12], c = [lerp(40, 0, up) + wob, lerp(-300, -190, up)], p1 = [lerp(190, 0, up) + wob, lerp(-70, -360, up)];
        const d = `M${p0[0]} ${p0[1]}Q${c[0].toFixed(1)} ${c[1].toFixed(1)} ${p1[0].toFixed(1)} ${p1[1].toFixed(1)}`;
        stem.setAttribute("d", d); stemIn.setAttribute("d", d);
        leaves.forEach((L) => {
          const [x, y] = Pq(p0, c, p1, L.u), a = Tq(p0, c, p1, L.u) * 180 / Math.PI, tip = L.u > 0.9;
          const spread = tip ? 0 : L.side * lerp(70, 55, up), droop = tip ? 0 : L.side * (1 - clamp(up)) * 40;
          L.e.setAttribute("transform", `translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${(a + spread + droop).toFixed(1)}) scale(${tip ? 0.9 : 1})`);
        });
        mood(up > 0.5);
        mouth.setAttribute("d", up > 0.5 ? "M-22 160q22 22 44 0" : "M-18 170q18 -14 36 0");
        spark.setAttribute("opacity", t > tk + 0.2 ? 1 : 0);
        spark.setAttribute("transform", `scale(${(0.9 + 0.1 * Math.sin(t * 9)).toFixed(3)})`);
      };
    }
    // hose (drawn spraying up-left; the effect mirrors it by default)
    const root = el("g", {}, svg);
    const g = sticker(root);
    for (const [rx, ry, dy] of [[150, 52, 120], [116, 40, 104], [82, 28, 88]]) {
      el("ellipse", { cx: -20, cy: dy, rx, ry, fill: "none", stroke: DOODLE_INK, "stroke-width": 34 }, g);
      el("ellipse", { cx: -20, cy: dy, rx, ry, fill: "none", stroke: "#43C26F", "stroke-width": 20 }, g);
    }
    el("path", { d: "M110 110C190 70 190 -30 120 -70", fill: "none", stroke: DOODLE_INK, "stroke-width": 34, "stroke-linecap": "round" }, g);
    el("path", { d: "M110 110C190 70 190 -30 120 -70", fill: "none", stroke: "#43C26F", "stroke-width": 20, "stroke-linecap": "round" }, g);
    const noz = el("g", { transform: "translate(120 -70) rotate(-130)" }, g);
    el("rect", { x: -6, y: -24, width: 46, height: 48, rx: 10, fill: "#FF8A2A", ...S, "stroke-width": 7 }, noz);
    el("path", { d: "M38 -18L118 -30L118 30L38 18Z", fill: "#FFC93C", ...S, "stroke-width": 7 }, noz);
    el("rect", { x: 112, y: -38, width: 22, height: 76, rx: 7, fill: "#FF8A2A", ...S, "stroke-width": 7 }, noz);
    const mood = face(noz, 70, 0);
    const a = -130 * Math.PI / 180, MX = 120 + Math.cos(a) * 134, MY = -70 + Math.sin(a) * 134;
    const drops = el("g", {}, root);
    let seed = 5;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    const P = [];
    for (let i = 0; i < 160; i++) P.push({ ts: i / 160, sp: 0.75 + rnd() * 0.5, ang: (rnd() - 0.5) * 16, sz: 0.5 + rnd() * 0.7, e: el("path", { d: "M0 -16C11 -2 9 12 0 12C-9 12 -11 -2 0 -16Z", fill: "#3AA0FF", stroke: DOODLE_INK, "stroke-width": 3 }, drops) });
    out.root = root;
    return (t, tk, tk2) => {
      mood(t > tk2);
      const G = 1500;
      P.forEach((d, i) => {
        const blast = d.ts < 0.85, t0 = blast ? tk2 + d.ts * 1.4 : tk + (i % 6) * 0.12, life = t - t0;
        if (life < 0 || life > 1.25 || (!blast && i % 25 > 5) || (!blast && t > tk2)) { d.e.setAttribute("opacity", 0); return; }
        const v = (blast ? 1550 : 420) * d.sp, aa = a + d.ang * Math.PI / 180;
        const x = MX + Math.cos(aa) * v * life, y = MY + Math.sin(aa) * v * life + 0.5 * G * life * life;
        const rot = Math.atan2(Math.sin(aa) * v + G * life, Math.cos(aa) * v) * 180 / Math.PI + 90;
        d.e.setAttribute("opacity", 1);
        d.e.setAttribute("transform", `translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${rot.toFixed(0)}) scale(${(d.sz * (blast ? 2.3 : 1.4)).toFixed(2)})`);
      });
    };
  }
  let doodleN = 0;
  FX["ugc-doodle"] = function (tl, o) {
    const wrap = node("div", "wm-node ugc-doodle", fx());
    const uid = ++doodleN;
    const parts = {}, fn = doodleSvg(o.kind || "clock", uid, parts);
    wrap.appendChild(parts.svg);
    wrap.style.left = o.x || "27%";
    top(wrap, o, "31%");
    wrap.style.width = Math.round(520 * (o.size || 1)) + "px";
    if (o.kind === "hose" && o.flip !== false) parts.root.setAttribute("transform", "scale(-1 1)");
    const key = o.key == null ? o.at + 1 : o.key, key2 = o.key2 == null ? key + 0.6 : o.key2;
    const st = { t: o.at };
    const run = () => fn(st.t, key, key2);
    run();
    tl.set(st, { t: o.at, onUpdate: run, onComplete: run }, 0);
    tl.to(st, { t: o.until, duration: Math.max(0.01, o.until - o.at), ease: "none", onUpdate: run }, o.at);
    const rot = o.rotate == null ? -6 : o.rotate;
    tl.set(wrap, { autoAlpha: 0, scale: 0, rotation: rot - 25, xPercent: -50, yPercent: -50 }, 0);
    tl.to(wrap, { autoAlpha: 1, scale: 1, rotation: rot, duration: DUR.slow, ease: "back.out(2.2)" }, o.at);
    if (o.exit === "cut") tl.set(wrap, { autoAlpha: 0 }, o.until);
    else tl.to(wrap, { autoAlpha: 0, scale: 0, duration: DUR.base, ease: "back.in(2)" }, o.until - DUR.base);
  };

  /* shake: the whole shot jolts (frustration, an impact). Deterministic jitter on #cam, then settles.
     opts: amp 18 (px), rot 1.5 (deg), hz 14 */
  FX["shake"] = function (tl, o) {
    const cam = document.getElementById("cam");
    const amp = o.amp || 18, rot = o.rot == null ? 1.5 : o.rot, step = 1 / (o.hz || 14);
    const n = Math.max(2, Math.floor((o.until - o.at) / step));
    // Scale up just enough that the jolt never shows the frame edge.
    tl.set(cam, { scale: 1 + (2.4 * amp) / 1080, transformOrigin: "50% 50%" }, o.at);
    for (let i = 0; i < n; i++) {
      const k = 1 - i / n, sx = Math.sin(i * 2.3) * amp * k, sy = Math.cos(i * 3.1) * amp * 0.6 * k;
      tl.to(cam, { x: sx, y: sy, rotation: (i % 2 ? rot : -rot) * k, duration: step, ease: "sine.inOut" }, o.at + i * step);
    }
    tl.to(cam, { x: 0, y: 0, rotation: 0, duration: step, ease: "sine.out" }, o.at + n * step);
    tl.set(cam, { scale: 1 }, o.at + (n + 1) * step);
  };
  /* ugc-censor: a blur patch that follows an object in the shot (a branded tin a client can't show). Lives inside
     #cam so punch-ins and shakes carry it. keys: [[t, x%, y%, r%], ...] with t in seconds FROM `at` (so alt-hook
     shifts move it too), x/y the centre and r the radius as % of frame width/height/width. Linear between keys;
     a gap over `gap` (1.5s) between two keys hides it. opts: keys, blur 26 (px), gap 1.5, pad 1.35 (radius scale) */
  FX["ugc-censor"] = function (tl, o) {
    const cam = document.getElementById("cam");
    const el = node("div", "wm-node ugc-censor", cam);
    if (o.blur) el.style.setProperty("--censor-blur", o.blur + "px");
    const keys = o.keys || [], pad = o.pad || 1.35, gap = o.gap || 1.5;
    const place = (k) => ({ left: k[1] + "%", top: k[2] + "%", width: k[3] * 2 * pad + "%" });
    tl.set(el, { autoAlpha: 0, xPercent: -50, yPercent: -50 }, 0);
    keys.forEach((k, i) => {
      const t = o.at + k[0], next = keys[i + 1];
      tl.set(el, Object.assign({ autoAlpha: 1 }, place(k)), t);
      if (!next) return;
      if (next[0] - k[0] > gap) { tl.set(el, { autoAlpha: 0 }, t + 0.05); return; }
      tl.to(el, Object.assign({ duration: next[0] - k[0], ease: "none" }, place(next)), t);
    });
    tl.set(el, { autoAlpha: 0 }, o.until);
  };
  /* ugc-frost: the shot goes cold. Icy blue frost creeps in from the edges and snowflakes drift down over it,
     then it all thaws out. For "cooling" / "doesn't trap heat" lines. Deterministic (seeded) flakes.
     opts: flakes 22, tint "rgba(140,210,255,.55)", fade 0.35 */
  FX["ugc-frost"] = function (tl, o) {
    const wrap = node("div", "wm-node ugc-frost", fx());
    const edge = node("div", "ugc-frost-edge", wrap);
    if (o.tint) edge.style.setProperty("--frost", o.tint);
    const fade = o.fade || 0.35, len = o.until - o.at;
    tl.set(wrap, { autoAlpha: 0 }, 0);
    tl.set(wrap, { autoAlpha: 1 }, o.at);
    tl.fromTo(edge, { opacity: 0, scale: 1.25 }, { opacity: 1, scale: 1, duration: fade * 1.6, ease: EASE.out, immediateRender: false }, o.at);
    let seed = 7;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < (o.flakes || 22); i++) {
      const f = node("div", "ugc-frost-flake", wrap, "❄");
      const size = 44 + rnd() * 60, x = rnd() * 100, y0 = -8 + rnd() * 50, drift = (rnd() - 0.5) * 120;
      f.style.left = x + "%"; f.style.top = y0 + "%"; f.style.fontSize = size + "px";
      const d = o.at + rnd() * 0.35;
      tl.fromTo(f, { opacity: 0, y: -40, x: 0, rotation: 0 },
        { opacity: 0.55 + rnd() * 0.45, duration: 0.25, ease: "none", immediateRender: false }, d);
      tl.to(f, { y: 260 + rnd() * 380, x: drift, rotation: (rnd() - 0.5) * 240, duration: len, ease: "none" }, d);
    }
    tl.to(wrap, { autoAlpha: 0, duration: fade, ease: EASE.in }, o.until - fade);
  };
  /* ugc-tile: a periodic-table element tile (number, symbol, name) slapped in like a sticker, with an optional
     benefit chip under it ("testosterone ✅"). For naming an ingredient as it's said. Tiles stack via x/y.
     opts: num, sym, name, sub (chip text), subAt (chip lands on its word), x "24%" (centre), y "20%", size 230 (px),
     color "#FFD400" (tile fill), rotate -6 */
  FX["ugc-tile"] = function (tl, o) {
    const wrap = node("div", "wm-node ugc-tilewrap", fx());
    wrap.style.left = o.x || "24%";
    top(wrap, o, "20%");
    const size = o.size || 230;
    const tile = node("div", "ugc-tile", wrap);
    tile.style.width = tile.style.height = size + "px";
    tile.style.background = o.color || "#FFD400";
    node("div", "ugc-tile-num", tile, String(o.num || ""));
    node("div", "ugc-tile-sym", tile, o.sym || "");
    node("div", "ugc-tile-name", tile, o.name || "");
    tile.style.fontSize = size / 230 * 100 + "px";
    const rot = o.rotate == null ? -6 : o.rotate;
    tl.set(wrap, { autoAlpha: 0, xPercent: -50 }, 0);
    tl.set(wrap, { autoAlpha: 1 }, o.at);
    tl.fromTo(tile, { scale: 0, rotation: rot - 30 }, { scale: 1, rotation: rot, duration: DUR.slow, ease: "back.out(2.4)", immediateRender: false }, o.at);
    if (o.sub) {
      const chip = node("div", "ugc-say ugc-tile-sub", wrap, o.sub);
      const t = o.subAt == null ? o.at + 0.35 : o.subAt;
      tl.set(chip, { autoAlpha: 0 }, 0);
      tl.fromTo(chip, { autoAlpha: 0, y: 30, scale: 0.6 }, { autoAlpha: 1, y: 0, scale: 1, duration: DUR.base, ease: "back.out(2)", immediateRender: false }, t);
    }
    if (o.exit === "cut") tl.set(wrap, { autoAlpha: 0 }, o.until);
    else tl.to(wrap, { autoAlpha: 0, scale: 0.6, duration: DUR.base, ease: "back.in(2)" }, o.until - DUR.base);
  };

  /* ugc-count: a big number that counts up from `from` to `to` between `at` and `stop`, then lands with a pop
     and holds; optional kicker line above and label below (native text), optional stars row.
     opts: to (required), from 0, stop (default at+0.8), prefix, suffix ("x", "+"), kicker, label, stars false,
     y "14%", size 220 (px), color "#FFD400", commas true */
  FX["ugc-count"] = function (tl, o) {
    const wrap = node("div", "wm-node ugc-row ugc-countwrap", fx());
    top(wrap, o, "14%");
    const col = node("div", "ugc-count-col", wrap);
    if (o.kicker) node("div", "ugc-say ugc-count-kicker", col, o.kicker);
    if (o.stars) node("div", "ugc-count-stars", col, "★★★★★");
    const num = node("div", "ugc-count-num", col);
    if (o.size) num.style.fontSize = o.size + "px";
    if (o.color) num.style.color = o.color;
    if (o.label) node("div", "ugc-say ugc-count-label", col, o.label);
    const fmt = (v) => { const n = Math.round(v); return (o.prefix || "") + (o.commas === false ? String(n) : n.toLocaleString("en-US")) + (o.suffix || ""); };
    const st = { v: o.from || 0 };
    const paint = () => { num.textContent = fmt(st.v); };
    paint();
    const stop = o.stop == null ? o.at + 0.8 : o.stop;
    tl.set(st, { v: o.from || 0, onUpdate: paint, onComplete: paint }, o.at);
    tl.to(st, { v: o.to, duration: Math.max(0.05, stop - o.at), ease: "power2.out", onUpdate: paint, onComplete: paint }, o.at);
    tl.fromTo(num, { scale: 1.35 }, { scale: 1, duration: DUR.slow, ease: EASE.settle, immediateRender: false }, stop);
    inOut(tl, wrap, Object.assign({ exit: "cut" }, o), o.enter || "pop");
  };

  /* ugc-rain: emoji pour down and pile up across the frame (e.g. 🥗 x a lot for "300 salads"), then drop out.
     Deterministic. opts: text "🥗", count 36, size 120, spread 0.9 (s over which they start), pile true (they land
     in a heap at the bottom), exit "fall"|"cut" */
  FX["ugc-rain"] = function (tl, o) {
    const wrap = node("div", "wm-node ugc-rain", fx());
    tl.set(wrap, { autoAlpha: 0 }, 0);
    tl.set(wrap, { autoAlpha: 1 }, o.at);
    let seed = 11;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const n = o.count || 36, spread = o.spread == null ? 0.9 : o.spread, size = o.size || 120;
    for (let i = 0; i < n; i++) {
      const e = node("div", "ugc-rain-drop", wrap, o.text || "🥗");
      e.style.left = (2 + rnd() * 90) + "%";
      e.style.fontSize = size * (0.75 + rnd() * 0.5) + "px";
      const land = o.pile === false ? 1300 + rnd() * 500 : 1450 + rnd() * 330 - Math.floor(i / 9) * 70;
      const d = o.at + (i / n) * spread;
      tl.fromTo(e, { y: -260 - rnd() * 200, rotation: (rnd() - 0.5) * 120, autoAlpha: 1 },
        { y: land, rotation: (rnd() - 0.5) * 60, duration: 0.55 + rnd() * 0.25, ease: "bounce.out", immediateRender: false }, d);
    }
    if (o.exit === "cut") tl.set(wrap, { autoAlpha: 0 }, o.until);
    else tl.to(wrap.children, { y: "+=900", duration: 0.35, ease: "power2.in", stagger: 0.004 }, o.until - 0.4), tl.set(wrap, { autoAlpha: 0 }, o.until);
  };
  // Seeded random, so every render draws the same flakes, bubbles and dots.
  const seeded = (seed) => () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const SVGNS = "http://www.w3.org/2000/svg";
  const svgEl = (tag, attrs, parent) => {
    const n = document.createElementNS(SVGNS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => n.setAttribute(k, v));
    if (parent) parent.appendChild(n);
    return n;
  };
  const pct = (v, total) => (typeof v === "string" && v.endsWith("%") ? (parseFloat(v) / 100) * total : Number(v));

  // A hand-drawn red circle (1.1 turns, slightly wobbly) that draws itself on at `t`.
  function redCircle(tl, svg, cx, cy, r, t, seed, ry) {
    // ry: draw a wide hand-drawn oval (rx = r) instead of a near-circle, e.g. around a banner
    const rnd = seeded(seed || 3), pts = [], turns = 1.12, steps = 64, tilt = rnd() * 6.28;
    const sx = ry ? 1 : 1.08, sy = ry ? ry / r : 0.92;
    for (let i = 0; i <= steps; i++) {
      const a = tilt + (i / steps) * turns * 6.283, k = 1 + 0.07 * Math.sin(a * 3 + seed) + (i / steps) * 0.08;
      pts.push(`${(cx + Math.cos(a) * r * k * sx).toFixed(1)},${(cy + Math.sin(a) * r * k * sy).toFixed(1)}`);
    }
    const path = svgEl("path", { d: "M" + pts.join(" L"), class: "ugc-redcircle" }, svg);
    const len = path.getTotalLength ? path.getTotalLength() : 2 * Math.PI * r * turns;
    tl.set(path, { strokeDasharray: len, strokeDashoffset: len, autoAlpha: 0 }, 0);
    tl.set(path, { autoAlpha: 1 }, t);
    tl.to(path, { strokeDashoffset: 0, duration: 0.26, ease: "power2.out" }, t);
    return path;
  }

  /* ugc-circle: a hand-drawn red oval drawn around something on screen (a sale banner, a price), no lens.
     opts: x "50%", y "20%" (centre, frame %), rx 470 / ry 140 (px), cuts out at `until` (exit "up": scrolls off with the page). Pair with a pop. */
  FX["ugc-circle"] = function (tl, o) {
    const W = 1080, H = 1920;
    const wrap = node("div", "wm-node ugc-lens", fx());
    const marks = svgEl("svg", { class: "ugc-lens-marks", viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none" }, wrap);
    tl.set(wrap, { autoAlpha: 0 }, 0);
    tl.set(wrap, { autoAlpha: 1 }, o.at);
    redCircle(tl, marks, pct(o.x || "50%", W), pct(o.y || "20%", H), o.rx || 470, o.at, o.seed || 5, o.ry || 140);
    // exit "up": slides off the top with the page when it starts scrolling (the last 0.25s), instead of cutting out
    if (o.exit === "up") tl.to(wrap, { y: -H * 0.3, autoAlpha: 0, duration: 0.25, ease: "power2.in" }, o.until - 0.25);
    else tl.set(wrap, { autoAlpha: 0 }, o.until);
  };

  /* ugc-lens: a magnifying glass slides onto a spot (back acne, a scalp) and red circles get drawn around what it
     finds. The glass lifts brightness/contrast under it so the spots read. Pair each circle with a pop.
     opts: x "50%", y "45%" (lens centre), size 380 (px), from "right"|"left"|"bottom",
     keys [[t, x, y], ...] (t from `at`: a sweep, e.g. across hair), circles [{x, y, r 44, at}] (x/y frame %, r px),
     zoomAt (the lens grows past the frame edges: hand-off into ugc-pore), exit "slide"|"cut" */
  FX["ugc-lens"] = function (tl, o) {
    const W = 1080, H = 1920, size = o.size || 380;
    const wrap = node("div", "wm-node ugc-lens", fx());
    const marks = svgEl("svg", { class: "ugc-lens-marks", viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none" }, wrap);
    const lens = node("div", "ugc-lens-glass", wrap);
    lens.style.width = lens.style.height = size + "px";
    lens.style.left = o.x || "50%";
    lens.style.top = o.y || "45%";
    node("div", "ugc-lens-handle", lens);
    tl.set(wrap, { autoAlpha: 0 }, 0);
    tl.set(wrap, { autoAlpha: 1 }, o.at);
    tl.set(lens, { xPercent: -50, yPercent: -50 }, 0);
    const off = { right: [900, 260], left: [-900, 260], bottom: [0, 1300] }[o.from || "right"];
    tl.fromTo(lens, { x: off[0], y: off[1], rotation: 16 }, { x: 0, y: 0, rotation: 0, duration: 0.42, ease: "back.out(1.3)", immediateRender: false }, o.at);
    const keys = o.keys || [];
    keys.forEach((k, i) => {
      const prev = i ? keys[i - 1][0] : 0.42;
      // Move by transform (sub-pixel smooth), as an offset from the lens's start position.
      tl.to(lens, { x: pct(k[1], W) - pct(o.x || "50%", W), y: pct(k[2], H) - pct(o.y || "45%", H), duration: Math.max(0.05, k[0] - prev), ease: "sine.inOut" }, o.at + prev);
    });
    (o.circles || []).forEach((c, i) => redCircle(tl, marks, pct(c.x, W), pct(c.y, H), c.r || 44, c.at != null ? c.at : o.at + 0.5 + i * 0.25, i * 7 + 3));
    if (o.zoomAt != null) {
      tl.to(lens, { scale: 9, duration: 0.42, ease: "power2.in" }, o.zoomAt);
      tl.to(marks, { autoAlpha: 0, duration: 0.15 }, o.zoomAt);
      tl.set(wrap, { autoAlpha: 0 }, Math.min(o.until, o.zoomAt + 0.42));
      return;
    }
    if (o.exit === "cut") tl.set(wrap, { autoAlpha: 0 }, o.until);
    else {
      tl.to(lens, { x: 1000, y: -200, rotation: -14, duration: 0.3, ease: "power2.in" }, o.until - 0.3);
      tl.to(marks, { autoAlpha: 0, duration: 0.2 }, o.until - 0.2);
      tl.set(wrap, { autoAlpha: 0 }, o.until);
    }
  };

  /* ugc-flakes: dandruff. mode "fall": white flakes drift down and settle on an area (the shoulders of a dark tee);
     mode "lift": flakes sitting on an area lift off and float up out of frame (washed away). Deterministic.
     opts: mode "fall"|"lift", x "50%", y "55%" (centre of the area), w 560, h 150 (px), count 46, size 14 (px, avg),
     spread 0.9 (s over which they start), seed 5 */
  FX["ugc-flakes"] = function (tl, o) {
    const W = 1080, H = 1920;
    const wrap = node("div", "wm-node ugc-flakes", fx());
    tl.set(wrap, { autoAlpha: 0 }, 0);
    tl.set(wrap, { autoAlpha: 1 }, o.at);
    const rnd = seeded(o.seed || 5), cx = pct(o.x || "50%", W), cy = pct(o.y || "55%", H);
    const w = o.w || 560, h = o.h || 150, n = o.count || 46, spread = o.spread == null ? 0.9 : o.spread, lift = o.mode === "lift";
    for (let i = 0; i < n; i++) {
      const f = node("div", "ugc-flake", wrap);
      const s = (o.size || 14) * (0.45 + rnd() * 1.1);
      f.style.width = s + "px";
      f.style.height = s * (0.55 + rnd() * 0.4) + "px";
      f.style.borderRadius = `${30 + rnd() * 40}% ${40 + rnd() * 40}% ${30 + rnd() * 40}% ${40 + rnd() * 30}%`;
      // Land inside an ellipse over the area.
      const a = rnd() * 6.283, d = Math.sqrt(rnd());
      const lx = cx + Math.cos(a) * d * w / 2, ly = cy + Math.sin(a) * d * h / 2;
      f.style.left = lx + "px";
      f.style.top = ly + "px";
      const t = o.at + (i / n) * spread, rot = (rnd() - 0.5) * 300;
      if (!lift) {
        tl.fromTo(f, { y: -(380 + rnd() * 520), x: (rnd() - 0.5) * 160, rotation: rot, autoAlpha: 0.95 },
          { y: 0, x: 0, rotation: rot * 0.3, duration: 0.7 + rnd() * 0.5, ease: "sine.in", immediateRender: false }, t);
        tl.set(f, { autoAlpha: 0 }, 0);
        tl.set(f, { autoAlpha: 0.95 }, t);
      } else {
        tl.set(f, { autoAlpha: 0.95, y: 0, x: 0, rotation: rot }, o.at);
        tl.to(f, { y: -(700 + rnd() * 700), x: (rnd() - 0.5) * 260, rotation: rot + (rnd() - 0.5) * 360, autoAlpha: 0,
          duration: 1.1 + rnd() * 0.8, ease: "power1.in" }, t + 0.25);
      }
    }
    tl.to(wrap, { autoAlpha: 0, duration: 0.2 }, o.until - 0.2);
  };

  /* ugc-pore: cartoon skin cross-section for "the gunk is stuck in your pores". A red, swollen pore plugged with gunk.
     stage "clog": the panel irises open from (x, y), the plug oozes in (plugAt), soap bubbles drop and bounce off the
     surface and sit on top (bubblesAt). stage "clear": the same pore; acid dots stream into it (acidAt), the plug
     cracks apart and floats out (crackAt) and the redness calms down. labels [{text, at, x, y}] pop in native text.
     opts: stage, x "50%", y "45%" (iris centre), plugAt, bubblesAt, acidAt, crackAt, labels, exit "iris"|"cut" */
  FX["ugc-pore"] = function (tl, o) {
    const W = 1080, H = 1920, S = 760; // S = skin surface line
    const clear = o.stage === "clear";
    const wrap = node("div", "wm-node ugc-pore", fx());
    const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "xMidYMid slice" }, wrap);
    const defs = svgEl("defs", {}, svg);
    const g1 = svgEl("radialGradient", { id: "porered", cx: "50%", cy: "50%", r: "50%" }, defs);
    svgEl("stop", { offset: "0%", "stop-color": "#ff2a1f", "stop-opacity": "0.75" }, g1);
    svgEl("stop", { offset: "100%", "stop-color": "#ff2a1f", "stop-opacity": "0" }, g1);
    const g2 = svgEl("linearGradient", { id: "poresky", x1: "0", y1: "0", x2: "0", y2: "1" }, defs);
    svgEl("stop", { offset: "0%", "stop-color": "#1d2a33" }, g2);
    svgEl("stop", { offset: "100%", "stop-color": "#0d1216" }, g2);
    svgEl("rect", { x: 0, y: 0, width: W, height: H, fill: "url(#poresky)" }, svg);
    // Skin: epidermis band and dermis, with a few cells for texture.
    svgEl("path", { d: `M0 ${S} C 300 ${S - 14}, 780 ${S + 14}, ${W} ${S} L ${W} ${H} L 0 ${H} Z`, fill: "#b9705c" }, svg);
    svgEl("path", { d: `M0 ${S} C 300 ${S - 14}, 780 ${S + 14}, ${W} ${S} L ${W} ${S + 130} C 700 ${S + 150}, 360 ${S + 112}, 0 ${S + 130} Z`, fill: "#e7ad89" }, svg);
    const cells = svgEl("g", { opacity: "0.18" }, svg), rc = seeded(9);
    for (let i = 0; i < 40; i++) svgEl("ellipse", { cx: rc() * W, cy: S + 180 + rc() * 900, rx: 26 + rc() * 30, ry: 16 + rc() * 16, fill: "none", stroke: "#7d3b2e", "stroke-width": 3 }, cells);
    const red = svgEl("ellipse", { cx: 540, cy: S + 230, rx: 330, ry: 360, fill: "url(#porered)" }, svg);
    // The bump the plug pushes up (the blemish you can see).
    const bump = svgEl("path", { d: `M370 ${S + 2} C 430 ${S - 70}, 650 ${S - 70}, 710 ${S + 2} Z`, fill: "#e59a7c" }, svg);
    // Pore channel down to the oil gland.
    svgEl("path", { d: `M455 ${S - 10} C 480 ${S + 120}, 500 ${S + 300}, 505 ${S + 420} A 70 70 0 1 0 575 ${S + 420} C 580 ${S + 300}, 600 ${S + 120}, 625 ${S - 10} Z`, fill: "#6e2f28", stroke: "#4a1d18", "stroke-width": 6 }, svg);
    // Plug: stacked jagged chunks, a dark blackhead cap on top.
    const plug = svgEl("g", {}, svg), chunks = [];
    const bands = [[S - 30, S + 60, 82], [S + 60, S + 150, 70], [S + 150, S + 240, 58], [S + 240, S + 330, 48], [S + 330, S + 430, 40]];
    bands.forEach(([y0, y1, hw], i) => {
      const j = (k) => Math.round(Math.sin(i * 3.7 + k) * 90) / 10;
      const d = `M${540 - hw} ${y0 + j(1)} L${540 - hw / 3} ${y0 - 8 + j(2)} L${540 + hw / 3} ${y0 + 6 + j(3)} L${540 + hw} ${y0 + j(4)} ` +
        `L${540 + hw - 8} ${y1 + j(5)} L${540} ${y1 + 10 + j(6)} L${540 - hw + 8} ${y1 + j(7)} Z`;
      chunks.push(svgEl("path", { d, fill: i ? "#d7b04a" : "#3b2a1d", stroke: "#8a6a1f", "stroke-width": 4 }, plug));
    });
    const cracks = svgEl("g", { opacity: 0 }, svg);
    [[S + 20, S + 140], [S + 150, S + 300], [S + 280, S + 420]].forEach(([y0, y1], i) =>
      svgEl("path", { d: `M${520 + i * 8} ${y0} L${555} ${y0 + 40} L${525} ${(y0 + y1) / 2} L${560} ${y1}`, fill: "none", stroke: "#fff6d8", "stroke-width": 6, "stroke-linecap": "round", "stroke-linejoin": "round" }, cracks));

    const t0 = o.at, x = o.x || "50%", y = o.y || "45%";
    tl.set(wrap, { autoAlpha: 0 }, 0);
    tl.set(wrap, { autoAlpha: 1 }, t0);
    tl.fromTo(wrap, { clipPath: `circle(0% at ${x} ${y})` }, { clipPath: `circle(150% at ${x} ${y})`, duration: 0.45, ease: "power2.in", immediateRender: false }, t0);
    if (!clear) {
      const pAt = o.plugAt != null ? o.plugAt : t0 + 0.5;
      chunks.slice().reverse().forEach((c, i) => {
        tl.set(c, { autoAlpha: 0 }, 0);
        tl.fromTo(c, { autoAlpha: 0, scale: 0.3, transformOrigin: "50% 50%" }, { autoAlpha: 1, scale: 1, duration: 0.22, ease: "back.out(2)", immediateRender: false }, pAt + i * 0.09);
      });
      tl.fromTo(bump, { scaleY: 0, transformOrigin: "50% 100%" }, { scaleY: 1, duration: 0.3, ease: "back.out(2)", immediateRender: false }, pAt + 0.45);
      tl.fromTo(red, { opacity: 0 }, { opacity: 1, duration: 0.4, immediateRender: false }, pAt + 0.45);
      // Soap bubbles: drop, bounce off the surface, sit on top.
      if (o.bubblesAt != null) {
        const rb = seeded(13), spots = [[300, 50], [440, 38], [560, 58], [690, 42], [820, 52], [380, 30], [620, 32]];
        spots.forEach(([bx, r], i) => {
          const restY = (bx > 380 && bx < 700 ? S - 52 : S) - r;
          const b = svgEl("g", {}, svg);
          svgEl("circle", { cx: bx, cy: restY, r, fill: "rgba(235,248,255,0.28)", stroke: "#f4fbff", "stroke-width": 5 }, b);
          svgEl("circle", { cx: bx - r * 0.35, cy: restY - r * 0.35, r: r * 0.22, fill: "#ffffff", opacity: 0.85 }, b);
          const t = o.bubblesAt + i * 0.12 + rb() * 0.05;
          tl.set(b, { autoAlpha: 0 }, 0);
          tl.set(b, { autoAlpha: 1 }, t);
          tl.fromTo(b, { y: -(560 + rb() * 200) }, { y: 0, duration: 0.55, ease: "bounce.out", immediateRender: false }, t);
        });
      }
    } else {
      // Clear: acid dots stream into the pore, the plug cracks and floats out.
      const ra = seeded(21), aAt = o.acidAt != null ? o.acidAt : t0 + 0.4, cAt = o.crackAt != null ? o.crackAt : aAt + 1.2;
      for (let i = 0; i < 18; i++) {
        const sx = 260 + ra() * 560, sy = 330 + ra() * 300, dx = 520 + ra() * 40, dy = S + 40 + ra() * 360;
        const dot = svgEl("circle", { cx: 0, cy: 0, r: 10 + ra() * 7, class: "ugc-pore-acid" }, svg);
        const t = aAt + i * 0.05;
        tl.set(dot, { autoAlpha: 0, x: sx, y: sy }, 0);
        tl.set(dot, { autoAlpha: 1 }, t);
        tl.to(dot, { x: 540 + (ra() - 0.5) * 70, y: S - 20, duration: 0.4, ease: "power1.in" }, t);
        tl.to(dot, { x: dx, y: dy, duration: 0.45, ease: "power1.out" }, t + 0.4);
        tl.to(dot, { autoAlpha: 0, duration: 0.3 }, cAt + 0.2);
      }
      tl.fromTo(cracks, { opacity: 0 }, { opacity: 1, duration: 0.06, immediateRender: false }, cAt - 0.12);
      tl.to(cracks, { opacity: 0, duration: 0.1 }, cAt + 0.05);
      chunks.forEach((c, i) => {
        const dir = i % 2 ? 1 : -1;
        tl.to(c, { y: -(700 + i * 90), x: dir * (120 + i * 40), rotation: dir * (40 + i * 25), autoAlpha: 0, transformOrigin: "50% 50%",
          duration: 0.8, ease: "power2.in" }, cAt + i * 0.06);
      });
      tl.to(bump, { scaleY: 0, transformOrigin: "50% 100%", duration: 0.5, ease: "power2.out" }, cAt + 0.2);
      tl.to(red, { opacity: 0, duration: 0.7 }, cAt + 0.2);
    }
    (o.labels || []).forEach((l) => {
      const el = node("div", "ugc-say ugc-shadow ugc-pore-label", wrap, l.text);
      el.style.left = l.x || "50%";
      el.style.top = l.y || "30%";
      tl.set(el, { autoAlpha: 0, xPercent: -50 }, 0);
      tl.fromTo(el, { autoAlpha: 0, scale: 0.6 }, { autoAlpha: 1, scale: 1, duration: DUR.base, ease: "back.out(2)", immediateRender: false }, l.at);
      if (l.until) tl.set(el, { autoAlpha: 0 }, l.until);
    });
    if (o.exit === "iris") tl.to(wrap, { clipPath: `circle(0% at 50% 45%)`, duration: 0.35, ease: "power2.in" }, o.until - 0.35);
    tl.set(wrap, { autoAlpha: 0 }, o.until);
  };

  /* ugc-toon: full-frame cartoon scene drawn in SVG (flat colours, thick ink outline) that covers the camera while the
     voice carries on. It sits UNDER the B-roll layer, so a corner `cutout` B-roll of the speaker stays on top (talking-head
     reels where the speaker isn't looking into the lens). Captions and other effects stay on top too.
     scenes: "night" (moon, stars, scratch marks), "creams" (3 tubes pop in; `fails` = times a red X stamps each),
     "bed" (two pillows drift apart, heart cracks at `breakAt`), "shower" (head + falling drops), "lather" (green bar,
     pouch, bubbles rising; `clearAt` = sparkles), "week" (7 day boxes tick one by one from `tickAt`), "plain" (bg only).
     opts: scene, bg (colour), fails [t,t,t], breakAt, clearAt, tickAt, enter "pop"|"cut" */
  FX["ugc-toon"] = function (tl, o) {
    const INK = "#1d1d1f", W = 1080, H = 1920;
    // Saturated mid-tone backgrounds so white captions and native text stay readable on top.
    const BG = { night: "#1f2a5c", creams: "#2f9a7a", bed: "#e8785a", shower: "#2f7fd0", lather: "#7a5cc8", week: "#f0952f", plain: "#c9544f" };
    const wrap = node("div", "wm-node ugc-toon", fx());
    const cam = document.getElementById("cam");
    if (cam && cam.parentNode) cam.parentNode.insertBefore(wrap, cam.nextSibling); // under B-roll, so the cutout shows
    wrap.style.background = o.bg || BG[o.scene] || BG.plain;
    const sw = `stroke="${INK}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"`;
    let svg = "";
    const tube = (x, col, cap, i) => `<g class="t-tube" data-i="${i}" transform="translate(${x} 560)">
        <g class="t-body"><path d="M-95 0 L95 0 L80 470 Q0 500 -80 470 Z" fill="${col}" ${sw}/>
        <rect x="-70" y="120" width="140" height="150" rx="18" fill="#fff" ${sw}/>
        <path d="M-45 175 h90 M-45 215 h60" ${sw} fill="none"/>
        <rect x="-60" y="470" width="120" height="40" rx="8" fill="${INK}"/>
        <rect x="-38" y="-70" width="76" height="70" rx="10" fill="${cap}" ${sw}/></g>
        <path class="t-blob" d="M0 -70 q-40 -40 -10 -90 q30 -40 0 -80 q50 30 40 90 q-5 50 -30 80z" fill="#fffaf2" ${sw}/>
        <g class="t-x"><path d="M-120 60 L120 420 M120 60 L-120 420" stroke="#ff3b3b" stroke-width="44" stroke-linecap="round"/></g></g>`;
    if (o.scene === "night") {
      svg = `<circle class="t-moon" cx="790" cy="430" r="150" fill="#ffe38a" ${sw}/><circle cx="850" cy="390" r="135" fill="#1f2a5c"/>`
        + [[200,300],[420,200],[600,520],[300,640],[880,760],[160,900],[700,880]].map(([x,y],i)=>`<path class="t-star" data-i="${i}" d="M${x} ${y-26} L${x+8} ${y-8} L${x+26} ${y} L${x+8} ${y+8} L${x} ${y+26} L${x-8} ${y+8} L${x-26} ${y} L${x-8} ${y-8}Z" fill="#fff6c8"/>`).join("")
        + `<rect x="150" y="1030" width="780" height="230" rx="40" fill="#5b6bb8" ${sw}/><rect x="190" y="980" width="230" height="110" rx="45" fill="#fff" ${sw}/>`
        + `<g class="t-scratch">` + [0,1,2].map(i=>`<path d="M${560+i*95} 900 l40 60 l-40 60 l40 60" fill="none" stroke="#ff6b6b" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>`).join("") + `</g>`;
    } else if (o.scene === "creams") {
      svg = tube(250, "#ffffff", "#ff9bb3", 0) + tube(540, "#bfe3ff", "#3d7bff", 1) + tube(830, "#ffe1a8", "#ff9f1c", 2);
    } else if (o.scene === "bed") {
      svg = `<rect x="110" y="640" width="860" height="170" rx="30" fill="#c98b5a" ${sw}/>`
        + `<rect x="110" y="790" width="860" height="420" rx="30" fill="#ffffff" ${sw}/>`
        + `<rect x="110" y="930" width="860" height="280" rx="30" fill="#7fb6ff" ${sw}/>`
        + `<rect class="t-pl" x="170" y="820" width="330" height="120" rx="55" fill="#fff8ef" ${sw}/>`
        + `<rect class="t-pr" x="580" y="820" width="330" height="120" rx="55" fill="#fff8ef" ${sw}/>`
        + `<g transform="translate(540 520) scale(0.75) translate(-540 -430)"><g class="t-heart"><path class="t-hl" d="M540 560 C540 560 400 470 400 380 C400 320 450 290 495 300 C520 305 540 325 540 345 L515 400 L555 450 Z" fill="#ff4d6d" ${sw}/>`
        + `<path class="t-hr" d="M540 560 C540 560 680 470 680 380 C680 320 630 290 585 300 C560 305 540 325 540 345 L515 400 L555 450 Z" fill="#ff4d6d" ${sw}/></g></g>`;
    } else if (o.scene === "shower") {
      svg = `<path d="M980 250 H760 V330" fill="none" stroke="#9aa7b3" stroke-width="34" stroke-linecap="round"/>`
        + `<path d="M580 330 H940 Q940 430 760 430 Q580 430 580 330Z" fill="#cfd8e0" ${sw}/>`
        + Array.from({length: 14}, (_, i) => `<path class="t-drop" data-i="${i}" d="M${600 + (i % 7) * 52} 470 q-26 48 0 70 q26 -22 0 -70z" fill="#bfe6ff" stroke="#1d1d1f" stroke-width="5"/>`).join("");
    } else if (o.scene === "lather") {
      svg = `<g class="t-bar"><rect x="300" y="700" width="480" height="300" rx="90" fill="#7ed957" ${sw}/><path d="M380 760 q60 -30 120 0" fill="none" stroke="#c7f5b0" stroke-width="22" stroke-linecap="round"/></g>`
        + `<path d="M230 1010 Q540 1150 850 1010 L800 1230 Q540 1330 280 1230Z" fill="#f2e6cf" ${sw} opacity=".95"/>`
        + `<path d="M300 1080 L780 1080 M290 1150 L790 1150 M340 1220 L740 1220" stroke="#d5c3a0" stroke-width="8"/>`
        + Array.from({length: 12}, (_, i) => `<circle class="t-bub" data-i="${i}" cx="${300 + (i * 83) % 480}" cy="700" r="${30 + (i * 17) % 40}" fill="rgba(255,255,255,.75)" ${sw.replace("9", "6")}/>`).join("")
        + Array.from({length: 5}, (_, i) => `<path class="t-spark" d="M${220 + i * 160} ${430 + (i % 2) * 120} l14 36 l36 14 l-36 14 l-14 36 l-14 -36 l-36 -14 l36 -14z" fill="#ffd400" ${sw.replace("9", "5")}/>`).join("");
    } else if (o.scene === "week") {
      const d = ["M", "T", "W", "T", "F", "S", "S"];
      svg = d.map((l, i) => { const x = 105 + (i % 4) * 230, y = i < 4 ? 520 : 800, cx = i < 4 ? x : x + 115;
        return `<g class="t-day" data-i="${i}"><rect x="${cx}" y="${y}" width="180" height="220" rx="28" fill="#fff" ${sw}/>`
          + `<text x="${cx + 90}" y="${y + 70}" text-anchor="middle" font-family="TikTok Sans, Helvetica, Arial" font-weight="800" font-size="54" fill="${INK}">${l}</text>`
          + `<path class="t-tick" d="M${cx + 45} ${y + 140} l35 35 l60 -75" fill="none" stroke="#1fb35a" stroke-width="22" stroke-linecap="round" stroke-linejoin="round"/></g>`; }).join("");
    }
    wrap.innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid slice" width="100%" height="100%">${svg}</svg>`;
    const q = (sel) => Array.from(wrap.querySelectorAll(sel));
    tl.set(wrap, { autoAlpha: o.enter === "cut" && o.at <= 0 ? 1 : 0 }, 0);
    if (o.enter === "cut") tl.set(wrap, { autoAlpha: 1 }, o.at);
    else tl.fromTo(wrap, { autoAlpha: 1, clipPath: "circle(0% at 50% 45%)" }, { clipPath: "circle(120% at 50% 45%)", duration: 0.28, ease: "power2.out", immediateRender: false }, o.at);
    const pop = (els, at, step) => els.forEach((e, i) => {
      tl.set(e, { transformOrigin: "50% 50%" }, 0);
      tl.fromTo(e, { scale: 0, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: 0.3, ease: "back.out(2.4)", immediateRender: false }, at + i * step);
      tl.set(e, { scale: 0, autoAlpha: 0 }, 0);
    });
    const span = o.until - o.at;
    if (o.scene === "night") {
      pop(q(".t-star"), o.at + 0.05, 0.05);
      q(".t-star").forEach((e, i) => tl.to(e, { scale: 0.6, duration: 0.25, yoyo: true, repeat: Math.max(1, Math.floor(span / 0.5)), ease: "sine.inOut" }, o.at + 0.4 + i * 0.07));
      const sc = q(".t-scratch")[0];
      tl.set(sc, { autoAlpha: 0 }, 0);
      const s0 = o.scratchAt || o.at + 0.3;
      for (let t = s0, k = 0; t < o.until - 0.1; t += 0.14, k++) tl.set(sc, { autoAlpha: k % 2 ? 0.25 : 1, x: k % 2 ? 10 : -10 }, t);
    } else if (o.scene === "creams") {
      const tubes = q(".t-tube");
      tubes.forEach((g, i) => {
        const body = g.querySelector(".t-body"), blob = g.querySelector(".t-blob"), x = g.querySelector(".t-x");
        const at = o.at + 0.05 + i * Math.min(0.35, span / 6);
        tl.set([body, blob, x], { transformOrigin: "50% 50%" }, 0);
        tl.set(body, { scale: 0, rotation: -20 }, 0);
        tl.set([blob, x], { scale: 0, autoAlpha: 0 }, 0);
        tl.to(body, { scale: 1, rotation: (i - 1) * 6, duration: 0.32, ease: "back.out(2.4)" }, at);
        tl.to(body, { scaleY: 0.9, scaleX: 1.06, duration: 0.12, yoyo: true, repeat: 1 }, at + 0.35);
        tl.to(blob, { scale: 1, autoAlpha: 1, transformOrigin: "50% 100%", duration: 0.3, ease: "back.out(2)" }, at + 0.38);
        const f = (o.fails || [])[i];
        if (f != null) {
          tl.fromTo(x, { scale: 2.2, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: 0.16, ease: "power3.in", immediateRender: false }, f);
          tl.to([body, blob], { filter: "grayscale(0.8)", duration: 0.2 }, f + 0.1);
        }
      });
    } else if (o.scene === "bed") {
      const [pl, pr] = q(".t-pl, .t-pr"), heart = q(".t-heart")[0], [hl, hr] = q(".t-hl, .t-hr");
      tl.to(pl, { x: -70, duration: Math.max(0.4, span * 0.5), ease: "power1.inOut" }, o.at + 0.2);
      tl.to(pr, { x: 70, duration: Math.max(0.4, span * 0.5), ease: "power1.inOut" }, o.at + 0.2);
      pop([heart], o.at + 0.15, 0);
      const b = o.breakAt || o.at + span * 0.5;
      tl.to(hl, { x: -40, rotation: -14, transformOrigin: "50% 100%", duration: 0.25, ease: "power3.out" }, b);
      tl.to(hr, { x: 40, rotation: 14, transformOrigin: "50% 100%", duration: 0.25, ease: "power3.out" }, b);
    } else if (o.scene === "shower") {
      q(".t-drop").forEach((e, i) => {
        tl.set(e, { autoAlpha: 0 }, 0);
        for (let t = o.at + (i % 5) * 0.09 + Math.floor(i / 7) * 0.22; t < o.until; t += 0.5)
          tl.fromTo(e, { y: 0, autoAlpha: 1 }, { y: 760, autoAlpha: 0.2, duration: 0.5, ease: "power1.in", immediateRender: false }, t);
      });
    } else if (o.scene === "lather") {
      const bar = q(".t-bar")[0];
      tl.set(bar, { transformOrigin: "50% 50%" }, 0);
      for (let t = o.at + 0.1, k = 0; t < (o.clearAt || o.until) - 0.2; t += 0.3, k++) tl.to(bar, { rotation: k % 2 ? 6 : -6, x: k % 2 ? 24 : -24, duration: 0.3, ease: "sine.inOut" }, t);
      q(".t-bub").forEach((e, i) => {
        tl.set(e, { autoAlpha: 0 }, 0);
        for (let t = o.at + 0.15 + i * 0.11; t < o.until; t += 1.3)
          tl.fromTo(e, { y: 0, autoAlpha: 1, scale: 0.4, transformOrigin: "50% 50%" },
            { y: -520 - (i % 4) * 60, scale: 1, autoAlpha: 0, duration: 1.3, ease: "power1.out", immediateRender: false }, t);
      });
      if (o.clearAt) pop(q(".t-spark"), o.clearAt, 0.06);
      else q(".t-spark").forEach((e) => tl.set(e, { autoAlpha: 0 }, 0));
    } else if (o.scene === "week") {
      const days = q(".t-day"), ticks = q(".t-tick");
      pop(days, o.at + 0.05, 0.05);
      ticks.forEach((e, i) => { const len = 180; tl.set(e, { strokeDasharray: len, strokeDashoffset: len }, 0);
        tl.to(e, { strokeDashoffset: 0, duration: 0.18, ease: "power2.out" }, (o.tickAt || o.at + 0.4) + i * (o.tickStep || 0.16)); });
    }
    tl.set(wrap, { autoAlpha: 0 }, o.until);
  };
  /* ugc-pill: a white rounded sticker with an icon, a bold line and an optional small line under it, slapped on at a
     tilt (offers and guarantees: "90-night trial / don't love them? send them back"). Pops in with an overshoot.
     opts: src (icon, linked into media/ by the build), text, sub, x="50%" (centre), y="30%", rotate=-5, size=64 */
  FX["ugc-pill"] = function (tl, o) {
    const el = node("div", "wm-node ugc-pill", fx());
    el.style.left = o.x || "50%";
    top(el, o, "30%");
    if (o.size) el.style.fontSize = o.size + "px";
    if (o.src) { const img = node("img", "", el); img.src = o.src; img.alt = ""; }
    const t = node("div", "ugc-pill-text", el, o.text || "");
    if (o.sub) node("small", "", t, o.sub);
    const rot = o.rotate == null ? -5 : o.rotate;
    tl.set(el, { autoAlpha: 0, scale: 0.4, rotation: rot - 14, xPercent: -50 }, 0);
    tl.to(el, { autoAlpha: 1, scale: 1, rotation: rot, duration: DUR.slow, ease: "back.out(2.2)" }, o.at);
    if (o.until != null) tl.set(el, { autoAlpha: 0 }, o.until);
  };
})();
