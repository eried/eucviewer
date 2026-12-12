// Start screen backdrop: a faint dotted grid with slow light passing over
// it. Starts a few seconds in so it never competes with loading, fades in,
// pauses while the start screen is hidden or the tab is in the background,
// and holds one still frame for reduced motion.
(function () {
  const overlay = document.getElementById("upload-overlay");
  if (!overlay || !window.HTMLCanvasElement) return;
  const still = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  // The motion is slow, so 10 frames a second reads the same as 30.
  const GAP = 22, LEVELS = 10, FRAME_MS = 1000 / 10;
  // After a minute on screen it holds still: nobody watches it that long, and
  // a phone left on the start screen should not keep working.
  const MAX_FRAMES = 60 * 1000 / FRAME_MS;
  // Phones draw at 1x: the dots are too faint for sharper pixels to show.
  const coarse = window.matchMedia && matchMedia("(pointer: coarse)").matches;

  function start() {
    const canvas = document.createElement("canvas");
    canvas.id = "start-bg";
    canvas.setAttribute("aria-hidden", "true");
    overlay.insertBefore(canvas, overlay.firstChild);
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    let w = 0, h = 0, dpr = 1, dots = [], raf = 0, frames = 0;
    let cols = 0, rows = 0, ox = 0, oy = 0, field = null, fctx = null, img = null, mask = null;

    // Each frame works out one brightness per dot in a tiny image, one pixel
    // per dot, stretches it over the screen and keeps only what falls on the
    // dots, through a stencil drawn once. Two image draws instead of hundreds
    // of shapes, which is what made phones work hard.
    function layout() {
      dpr = coarse ? 1 : Math.min(2, window.devicePixelRatio || 1);
      w = overlay.clientWidth; h = overlay.clientHeight;
      canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
      ox = (w % GAP) / 2; oy = (h % GAP) / 2;
      cols = Math.floor((w - ox) / GAP) + 1; rows = Math.floor((h - oy) / GAP) + 1;
      dots = [];
      const cx = w / 2, cy = h / 2, reach = Math.hypot(cx, cy);
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const x = ox + c * GAP, y = oy + r * GAP;
          // Quieter behind the text in the middle, fuller towards the edges.
          const d = Math.hypot(x - cx, (y - cy) * 1.3) / reach;
          dots.push(x, y, 0.35 + 0.65 * Math.min(1, d * 1.6));
        }
      }
      field = document.createElement("canvas");
      field.width = cols; field.height = rows;
      fctx = field.getContext("2d");
      img = fctx.createImageData(cols, rows);
      mask = document.createElement("canvas");
      mask.width = canvas.width; mask.height = canvas.height;
      const m = mask.getContext("2d");
      m.setTransform(dpr, 0, 0, dpr, 0, 0);
      m.fillStyle = "#fff";
      for (let i = 0; i < dots.length; i += 3) m.fillRect(dots[i] - 0.8, dots[i + 1] - 0.8, 1.6, 1.6);
    }

    function draw(t) {
      const s = t / 1000, px = img.data;
      for (let i = 0, p = 0; i < dots.length; i += 3, p += 4) {
        const x = dots[i], y = dots[i + 1];
        // Broad swells drifting across each other, like light on water.
        const a = Math.sin(x * 0.006 + s * 0.35) + Math.sin(y * 0.008 - s * 0.27)
                + Math.sin((x + y) * 0.004 + s * 0.18);
        const v = Math.max(0, Math.min(0.999, (a + 3) / 6)) ** 3 * dots[i + 2];
        const l = Math.max(1, Math.floor(v * LEVELS));
        px[p] = 70; px[p + 1] = 190; px[p + 2] = 255;
        px[p + 3] = Math.round((0.02 + l * 0.065) * 255);
      }
      fctx.putImageData(img, 0, 0);
      ctx.imageSmoothingEnabled = false;
      ctx.globalCompositeOperation = "copy";
      // Pixel c covers the cell around dot c, so every dot sits inside its own.
      ctx.drawImage(field, (ox - GAP / 2) * dpr, (oy - GAP / 2) * dpr, cols * GAP * dpr, rows * GAP * dpr);
      ctx.globalCompositeOperation = "destination-in";
      ctx.drawImage(mask, 0, 0);
      ctx.globalCompositeOperation = "source-over";
    }

    function visible() {
      return !document.hidden && !overlay.classList.contains("hidden");
    }
    // Asking for every frame and skipping most still wakes the phone 60
    // times a second, so it sleeps between frames and asks for just one.
    function tick(t) {
      raf = 0;
      if (!visible() || frames >= MAX_FRAMES) return;
      draw(t); frames++;
      raf = setTimeout(() => { raf = requestAnimationFrame(tick); }, FRAME_MS - 5);
    }
    function wake() {
      if (still) { draw(20000); return; }
      if (!raf && visible()) raf = requestAnimationFrame(tick);
    }

    layout();
    draw(still ? 20000 : performance.now());
    requestAnimationFrame(() => canvas.classList.add("on"));
    wake();
    let resizeTimer = 0;
    window.addEventListener("resize", () => {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => { layout(); draw(still ? 20000 : performance.now()); }, 150);
    });
    document.addEventListener("visibilitychange", wake);
    // The start screen comes and goes by class; pick up again when it returns.
    new MutationObserver(() => { if (visible()) { frames = 0; layout(); wake(); } })
      .observe(overlay, { attributes: true, attributeFilter: ["class"] });
  }

  const begin = () => setTimeout(start, 2500);
  if (document.readyState === "complete") begin();
  else window.addEventListener("load", begin, { once: true });
})();
