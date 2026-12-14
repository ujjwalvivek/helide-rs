// helide-web: added to ttyd's own page (xterm.js) by build.sh. ttyd and xterm.js
// do the terminal, mouse and drawing; this only covers what they leave out.
(function () {
  const params = new URLSearchParams(location.search);
  const debug = params.get('debug') === '1';
  const BUILD = '__BUILD__';
  const toast = document.createElement('div');
  toast.id = 'hw-toast';
  toast.hidden = true;
  document.body.appendChild(toast);
  const debugEl = document.createElement('pre');
  debugEl.id = 'hw-debug';
  debugEl.hidden = true;
  document.body.appendChild(debugEl);

  // ?debug=1: key events in the corner and in datacenter's asset log.
  const lines = [];
  function dbg(line) {
    if (!debug) return;
    lines.unshift(line);
    lines.length = Math.min(lines.length, 10);
    debugEl.textContent = 'build ' + BUILD + '\n' + lines.join('\n');
    debugEl.hidden = false;
    fetch('/assets/__debug?' + encodeURIComponent(line)).catch(function () {});
  }

  // Clipboard. hx copies with OSC 52; iPadOS only lets a page write the clipboard
  // during a tap or key press, so if the direct write is refused the text waits
  // behind a "tap to copy" note.
  let pending = '';
  let flashTimer = 0;
  function flash(text) {
    toast.textContent = text;
    toast.hidden = false;
    clearTimeout(flashTimer);
    flashTimer = setTimeout(function () { if (!pending) toast.hidden = true; }, 1500);
  }
  function copy(text) {
    navigator.clipboard.writeText(text).then(
      function () { flash('copied ' + text.length + ' chars'); },
      function () {
        pending = text;
        toast.textContent = 'tap to copy ' + text.length + ' chars';
        toast.hidden = false;
      });
  }
  toast.addEventListener('click', function () {
    if (!pending) return;
    const text = pending;
    pending = '';
    navigator.clipboard.writeText(text).then(
      function () { flash('copied ' + text.length + ' chars'); },
      function () { flash('clipboard refused'); });
    if (window.term) window.term.focus();
  });

  function setup(term) {
    // Ctrl+digit has no classic terminal encoding, so xterm.js sends a plain
    // digit. hx runs with kitty keys forced on and reads CSI <code>;<mods> u.
    // Cmd+. is Escape, as on other Apple keyboards.
    term.attachCustomKeyEventHandler(function (e) {
      if (e.type !== 'keydown') return true;
      dbg('key=' + JSON.stringify(e.key) + ' code=' + (e.code || '-') + ' kc=' + e.keyCode +
        ' ctrl=' + (+e.ctrlKey) + ' alt=' + (+e.altKey) + ' meta=' + (+e.metaKey) + ' shift=' + (+e.shiftKey));
      let digit = /^Digit[0-9]$/.test(e.code) ? e.code[5] : (e.keyCode >= 48 && e.keyCode <= 57 ? String.fromCharCode(e.keyCode) : null);
      if (e.ctrlKey && !e.metaKey && digit !== null) {
        const mods = 1 + (e.shiftKey ? 1 : 0) + (e.altKey ? 2 : 0) + 4;
        e.preventDefault();
        term.input('\x1b[' + digit.charCodeAt(0) + ';' + mods + 'u', true);
        return false;
      }
      if (e.metaKey && !e.ctrlKey && !e.altKey && (e.code === 'Period' || e.key === '.')) {
        e.preventDefault();
        term.input('\x1b', true);
        return false;
      }
      return true;
    });

    term.parser.registerOscHandler(52, function (data) {
      const semi = data.indexOf(';');
      const b64 = semi < 0 ? '' : data.slice(semi + 1);
      if (!b64 || b64 === '?') return true;
      try {
        const bin = atob(b64);
        copy(new TextDecoder().decode(Uint8Array.from(bin, function (c) { return c.charCodeAt(0); })));
      } catch (err) { /* not base64: ignore */ }
      return true;
    });

    // The page loads with a fallback font; once Monaspice is in, make xterm.js
    // measure again so the cells fit it.
    document.fonts.load('15px Monaspice').then(function () {
      const family = term.options.fontFamily;
      term.options.fontFamily = 'monospace';
      term.options.fontFamily = family;
      if (term.fit) term.fit();
    });

    // ttyd fits the terminal before its font and line-height settings arrive and
    // does not fit again, so rows can run past the bottom. Fit again for a few
    // seconds after load and after coming back to the app (fit is a no-op when
    // the size is already right).
    let fits = 0;
    const settle = function () {
      fits = 0;
      const tick = setInterval(function () {
        if (term.fit) term.fit();
        if (++fits >= 10) clearInterval(tick);
      }, 400);
    };
    settle();
    document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'visible') settle(); });
    window.addEventListener('resize', function () { if (term.fit) term.fit(); });

    // Keep the page pinned: Safari scrolls it when xterm.js's input box takes focus.
    const pin = function () { if (window.scrollX || window.scrollY) window.scrollTo(0, 0); };
    window.addEventListener('scroll', pin);
    if (window.visualViewport) window.visualViewport.addEventListener('scroll', pin);
    const ta = term.textarea;
    if (ta) {
      ta.setAttribute('autocorrect', 'off');
      ta.setAttribute('autocapitalize', 'off');
      ta.setAttribute('spellcheck', 'false');
      const focus = ta.focus.bind(ta);
      ta.focus = function (o) { focus(Object.assign({}, o, { preventScroll: true })); };
    }
    touchAsMouse(term);
    dbg('ready ua=' + navigator.userAgent);
  }

  // Touch on the iPad. xterm.js only uses touch to scroll its own history, so hx never hears
  // about it. While hx has mouse reporting on: a tap is a click at that cell, and a swipe is
  // scroll-wheel steps, one per three rows the finger travels (finger down shows earlier lines, as
  // everywhere on iPadOS). Sent as SGR mouse reports, which hx turns on.
  function touchAsMouse(term) {
    const el = term.element;
    if (!el) return;
    const screen = () => el.querySelector('.xterm-screen') || el;
    const cell = () => {
      const d = term._core && term._core._renderService && term._core._renderService.dimensions;
      return d && d.css && d.css.cell && d.css.cell.width ? d.css.cell : { width: screen().clientWidth / term.cols, height: screen().clientHeight / term.rows };
    };
    const at = (x, y) => {
      const r = screen().getBoundingClientRect(), c = cell();
      return {
        col: Math.min(term.cols, Math.max(1, Math.floor((x - r.left) / c.width) + 1)),
        row: Math.min(term.rows, Math.max(1, Math.floor((y - r.top) / c.height) + 1)),
      };
    };
    const reporting = () => term.modes && term.modes.mouseTrackingMode && term.modes.mouseTrackingMode !== 'none';
    const send = (b, p, up) => term.input('\x1b[<' + b + ';' + p.col + ';' + p.row + (up ? 'm' : 'M'), true);
    let start = null, lastY = 0, acc = 0, moved = false;
    el.addEventListener('touchstart', (e) => {
      if (!reporting() || e.touches.length !== 1) { start = null; return; }
      const t = e.touches[0];
      start = { x: t.clientX, y: t.clientY, at: Date.now() };
      lastY = t.clientY; acc = 0; moved = false;
      e.stopPropagation();
    }, { capture: true, passive: true });
    el.addEventListener('touchmove', (e) => {
      if (!start) return;
      const t = e.touches[0];
      if (Math.hypot(t.clientX - start.x, t.clientY - start.y) > 8) moved = true;
      acc += t.clientY - lastY;
      lastY = t.clientY;
      const step = cell().height * 3; // hx scrolls three lines a step, so the text follows the finger
      const p = at(start.x, start.y);
      while (Math.abs(acc) >= step) {
        send(acc > 0 ? 64 : 65, p, false); // finger down: wheel up
        acc -= Math.sign(acc) * step;
      }
      e.preventDefault();
      e.stopPropagation();
    }, { capture: true, passive: false });
    el.addEventListener('touchend', (e) => {
      if (!start) return;
      if (!moved && Date.now() - start.at < 600) {
        const p = at(start.x, start.y);
        send(0, p, false);
        send(0, p, true);
        term.focus();
        e.preventDefault(); // no synthetic mouse events on top
      }
      e.stopPropagation();
      start = null;
    }, { capture: true, passive: false });
  }

  // An image pasted on the iPad (a screenshot, a photo): xterm.js only pastes text, so upload it to
  // the assets server and paste its path at the cursor instead, wherever that is (an agent pane,
  // the shell, helide). claude and opencode attach an image path pasted like that.
  function images(t) {
    document.addEventListener('paste', async (e) => {
      const items = [...(e.clipboardData?.items || [])];
      const img = items.find((i) => i.kind === 'file' && i.type.startsWith('image/'));
      if (!img) return;
      const text = e.clipboardData.getData('text/plain');
      if (text && !/^file:|^\//.test(text)) return; // real text wins: paste it as usual
      e.preventDefault(); e.stopPropagation();
      const file = img.getAsFile();
      const ext = (img.type.split('/')[1] || 'png').replace('jpeg', 'jpg');
      try {
        const r = await fetch('/assets/upload?name=' + encodeURIComponent(file.name && file.name !== 'image.png' ? file.name : 'pasted.' + ext),
          { method: 'POST', headers: { 'X-Helide': '1', 'Content-Type': 'application/octet-stream' }, body: file });
        const j = await r.json();
        if (!r.ok) throw new Error(j.error || r.status);
        t.paste(j.path);
        flash('image pasted');
      } catch (err) { flash('image paste failed: ' + err.message); }
      t.focus();
    }, { capture: true });
  }

  (function wait() {
    const t = window.term;
    if (t && t.parser && t.attachCustomKeyEventHandler) { setup(t); images(t); }
    else setTimeout(wait, 50);
  })();
})();
