import { useEffect, useRef } from 'react';

const COUNT = 11000;
const TAU = Math.PI * 2;
const random = (seed) => {
  const x = Math.sin(seed * 127.1 + 11.7) * 43758.5453;
  return x - Math.floor(x);
};
const dots = Array.from({ length: COUNT }, (_, i) => ({
  a: random(i + 1), b: random(i + 11001), c: random(i + 22001),
  // two uniform numbers averaged a few times give a soft, centered spread
  g: (random(i + 33001) + random(i + 44001) + random(i + 55001) + random(i + 66001) - 2) / 2,
  h: (random(i + 77001) + random(i + 88001) + random(i + 99001) + random(i + 110001) - 2) / 2,
}));
const COLOR = '#c9efe6';

// A hurricane from above: spiral arms around a clear eye, turning counterclockwise.
function hurricane({ a, b, c, g, h }, t) {
  const r = 0.1 + 1.15 * a ** 0.8;
  const arm = Math.floor(b * 4) / 4;
  const loose = c > 0.82 ? 3 : 1;
  const angle = arm * TAU - 2.1 * Math.log(r) + g * loose * (0.42 + r * 0.3) + t * 0.06;
  const spread = r + h * 0.05;
  return [Math.cos(angle) * spread * 1.05, -Math.sin(angle) * spread * 0.78, (1.15 - r * 0.75) * (0.35 + c * 0.65)];
}

export default function Scene() {
  const canvas = useRef(null);

  useEffect(() => {
    const node = canvas.current;
    const pen = node.getContext('2d');
    const still = matchMedia('(prefers-reduced-motion: reduce)');
    let frame = 0;
    let visible = true;

    const draw = (now) => {
      const ratio = Math.min(devicePixelRatio || 1, 2);
      const { clientWidth: w, clientHeight: h } = node;
      if (node.width !== Math.round(w * ratio) || node.height !== Math.round(h * ratio)) {
        node.width = Math.round(w * ratio);
        node.height = Math.round(h * ratio);
      }
      pen.setTransform(ratio, 0, 0, ratio, 0, 0);
      pen.clearRect(0, 0, w, h);
      pen.fillStyle = COLOR;
      const narrow = w < 760;
      const scale = narrow ? w * 0.62 : Math.min(w * 0.36, h * 0.66);
      const cx = w * (narrow ? 0.55 : 0.69);
      const cy = h * (narrow ? 0.38 : 0.47);
      const time = still.matches ? 40 : 40 + now / 1000;
      const count = narrow ? COUNT * 0.6 : COUNT;
      for (let i = 0; i < count; i++) {
        const dot = dots[i];
        const [x, y, light] = hurricane(dot, time);
        pen.globalAlpha = Math.max(0, Math.min(1, light));
        const size = dot.c > 0.985 ? 2.8 : 0.9 + dot.b * 0.8;
        pen.fillRect(cx + x * scale, cy + y * scale, size, size);
      }
    };
    const loop = (now) => {
      draw(now);
      frame = visible && !still.matches ? requestAnimationFrame(loop) : 0;
    };
    const start = () => { if (!frame) frame = requestAnimationFrame(loop); };
    const seen = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; if (visible) start(); });
    const sized = new ResizeObserver(start);
    seen.observe(node);
    sized.observe(node);
    return () => { cancelAnimationFrame(frame); seen.disconnect(); sized.disconnect(); };
  }, []);

  return <canvas ref={canvas} className="scene" aria-hidden="true" />;
}
