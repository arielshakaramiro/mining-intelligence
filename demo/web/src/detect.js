// Pra dan pasca-proses untuk model deteksi alat berat (YOLO, dilatih pada dataset ACID).
export const SIZE = 640;
export const CLASSES = ['backhoe_loader', 'cement_truck', 'compactor', 'dozer', 'dump_truck',
  'excavator', 'grader', 'mobile_crane', 'tower_crane', 'wheel_loader'];

export function letterbox(width, height) {
  const scale = Math.min(SIZE / width, SIZE / height);
  const w = Math.round(width * scale);
  const h = Math.round(height * scale);
  return { scale, width: w, height: h, left: Math.floor((SIZE - w) / 2), top: Math.floor((SIZE - h) / 2) };
}

// RGBA (dari canvas) -> RGB planar 0..1, urutan NCHW
export function toTensorData(rgba) {
  const pixels = rgba.length / 4;
  const out = new Float32Array(pixels * 3);
  for (let i = 0; i < pixels; i += 1) {
    out[i] = rgba[i * 4] / 255;
    out[pixels + i] = rgba[i * 4 + 1] / 255;
    out[2 * pixels + i] = rgba[i * 4 + 2] / 255;
  }
  return out;
}

function overlap(a, b) {
  const w = Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x));
  const h = Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
  return (w * h) / (a.w * a.h + b.w * b.h - w * h);
}

export function decode({ data, dims }, box, width, height, minScore = 0.25, maxOverlap = 0.45) {
  const n = dims[2];
  const found = [];
  for (let i = 0; i < n; i += 1) {
    let best = 0;
    let cls = 0;
    for (let c = 0; c < CLASSES.length; c += 1) {
      const score = data[(4 + c) * n + i];
      if (score > best) { best = score; cls = c; }
    }
    if (best < minScore) continue;
    const [cx, cy, w, h] = [data[i], data[n + i], data[2 * n + i], data[3 * n + i]];
    const clip = (v, max) => Math.min(max, Math.max(0, v));
    const x1 = clip((cx - w / 2 - box.left) / box.scale, width);
    const y1 = clip((cy - h / 2 - box.top) / box.scale, height);
    const x2 = clip((cx + w / 2 - box.left) / box.scale, width);
    const y2 = clip((cy + h / 2 - box.top) / box.scale, height);
    if (x2 > x1 && y2 > y1) found.push({ label: CLASSES[cls], score: best, x: x1, y: y1, w: x2 - x1, h: y2 - y1 });
  }
  found.sort((a, b) => b.score - a.score);
  return found.filter((d, i) => !found.slice(0, i).some(
    (kept) => kept.label === d.label && overlap(kept, d) > maxOverlap,
  ));
}
