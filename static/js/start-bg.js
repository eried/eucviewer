// Start screen backdrop: a faint dotted grid with slow light passing over
// it. Starts a few seconds in so it never competes with loading, fades in,
// pauses while the start screen is hidden or the tab is in the background,
// and holds one still frame for reduced motion.
(function () {
  const overlay = document.getElementById("upload-overlay");
  if (!overlay || !window.HTMLCanvasElement) return;
  const still = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  const GAP = 22, LEVELS = 10, FRAME_MS = 1000 / 30;

  function start() {
    const canvas = document.createElement("canvas");
    canvas.id = "start-bg";
    canvas.setAttribute("aria-hidden", "true");
    overlay.insertBefore(canvas, overlay.firstChild);
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    let w = 0, h = 0, dpr = 1, dots = [], raf = 0, last = 0;

    function layout() {
      dpr = Math.min(2, window.devicePixelRatio || 1);
      w = overlay.clientWidth; h = overlay.clientHeight;
      canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      dots = [];
      const cx = w / 2, cy = h / 2, reach = Math.hypot(cx, cy);
      const ox = (w % GAP) / 2, oy = (h % GAP) / 2;
      for (let y = oy; y <= h; y += GAP) {
        for (let x = ox; x <= w; x += GAP) {
          // Quieter behind the text in the middle, fuller towards the edges.
          const d = Math.hypot(x - cx, (y - cy) * 1.3) / reach;
          dots.push(x, y, 0.35 + 0.65 * Math.min(1, d * 1.6));
        }
      }
    }

    const paths = [];
    function draw(t) {
      ctx.clearRect(0, 0, w, h);
      for (let l = 0; l < LEVELS; l++) paths[l] = new Path2D();
      const s = t / 1000;
      for (let i = 0; i < dots.length; i += 3) {
        const x = dots[i], y = dots[i + 1];
        // Broad swells drifting across each other, like light on water.
        const a = Math.sin(x * 0.006 + s * 0.35) + Math.sin(y * 0.008 - s * 0.27)
                + Math.sin((x + y) * 0.004 + s * 0.18);
        const v = Math.max(0, Math.min(0.999, (a + 3) / 6)) ** 3 * dots[i + 2];
        const l = Math.max(1, Math.floor(v * LEVELS));
        paths[l].rect(x - 0.8, y - 0.8, 1.6, 1.6);
      }
      for (let l = 1; l < LEVELS; l++) {
        ctx.fillStyle = "rgba(70, 190, 255, " + (0.02 + l * 0.065).toFixed(3) + ")";
        ctx.fill(paths[l]);
      }
    }

    function visible() {
      return !document.hidden && !overlay.classList.contains("hidden");
    }
    function tick(t) {
      raf = 0;
      if (!visible()) return;
      if (t - last >= FRAME_MS) { last = t; draw(t); }
      raf = requestAnimationFrame(tick);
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
    new MutationObserver(() => { if (visible()) { layout(); wake(); } })
      .observe(overlay, { attributes: true, attributeFilter: ["class"] });
  }

  const begin = () => setTimeout(start, 2500);
  if (document.readyState === "complete") begin();
  else window.addEventListener("load", begin, { once: true });
})();
