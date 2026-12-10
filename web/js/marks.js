// Pen marks over the label image: a circle that overshoots where it started,
// as a hand does, an underline with a small hook, and short notes.
// Coordinates are in the image's own pixels (the SVG viewBox matches the JPEG).

const NS = 'http://www.w3.org/2000/svg';

function rng(seed) {
  let s = seed >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 2 ** 32; };
}

// Catmull-Rom through the points, written as cubic Beziers.
export function smooth(pts) {
  let d = `M${pts[0][0].toFixed(1)},${pts[0][1].toFixed(1)}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)]; const p1 = pts[i]; const p2 = pts[i + 1]; const p3 = pts[Math.min(pts.length - 1, i + 2)];
    const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
    const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    d += ` C${c1[0].toFixed(1)},${c1[1].toFixed(1)} ${c2[0].toFixed(1)},${c2[1].toFixed(1)} ${p2[0].toFixed(1)},${p2[1].toFixed(1)}`;
  }
  return d;
}

export function penCircle({ cx, cy, rx, ry }, seed = 7) {
  const r = rng(seed);
  const start = -2.6; // begin at the upper left, like a right-handed stroke
  const sweep = Math.PI * 2 + 0.42;
  const n = 26;
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const a = start + sweep * t;
    // The stroke drifts outward as it goes round, so the end misses the start.
    const grow = 1 + t * 0.07 + (r() - 0.5) * 0.025;
    pts.push([cx + Math.cos(a) * rx * grow, cy + Math.sin(a) * ry * grow + (t - 0.5) * 6]);
  }
  return smooth(pts);
}

export function penUnderline({ x1, x2, y }, seed = 3) {
  const r = rng(seed);
  const pts = [];
  const n = 8;
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    pts.push([x1 + (x2 - x1) * t, y + Math.sin(t * Math.PI) * 3 + (r() - 0.5) * 2.2 - t * 4]);
  }
  pts.push([x2 + 10, y - 12]); // the flick at the end
  return smooth(pts);
}

function node(name, attrs, text) {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text) e.textContent = text;
  return e;
}

export function drawMarks(svg, marks = []) {
  svg.replaceChildren();
  let delay = 0.35;
  for (const m of marks) {
    if (m.kind === 'circle' || m.kind === 'lasso') {
      // A lasso is a loop through hand-placed points, for a block an ellipse cannot fit around.
      const d = m.kind === 'lasso' ? smooth(m.points) : penCircle(m);
      const path = node('path', { d, class: `mark-stroke draw${m.fine ? ' fine' : m.thin ? ' thin' : ''}` });
      svg.append(path);
      const len = path.getTotalLength?.() ?? 1200;
      path.style.setProperty('--len', len.toFixed(0));
      path.style.setProperty('--delay', `${delay}s`);
      delay += 1.0;
      if (m.note) {
        const nx = m.note_x ?? m.cx + m.rx + 22; const ny = m.note_y ?? m.cy + 12;
        const lines = Array.isArray(m.note) ? m.note : [m.note];
        const size = m.note_size ?? 28;
        const t = node('text', { x: nx, y: ny, class: 'mark-note fade', style: `font-size:${size}px` });
        lines.forEach((line, i) => t.append(node('tspan', { x: nx, dy: i ? Math.round(size * 1.15) : 0 }, line)));
        t.style.setProperty('--delay', `${delay - 0.2}s`);
        svg.append(t);
      }
    } else if (m.kind === 'underline') {
      const path = node('path', { d: penUnderline(m), class: 'mark-stroke thin draw' });
      svg.append(path);
      const len = path.getTotalLength?.() ?? 300;
      path.style.setProperty('--len', len.toFixed(0));
      path.style.setProperty('--delay', `${delay}s`);
      delay += 0.6;
      if (m.note) {
        const t = node('text', { x: m.x2 + 26, y: m.y - 4, class: 'mark-note fade thin-note' }, m.note);
        t.style.setProperty('--delay', `${delay - 0.2}s`);
        svg.append(t);
      }
    }
  }
}
