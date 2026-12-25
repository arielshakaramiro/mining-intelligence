import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CLASSES, decode, letterbox, toTensorData } from './detect.js';

test('letterbox keeps aspect ratio and centres the image in 640x640', () => {
  assert.deepEqual(letterbox(1280, 720), { scale: 0.5, width: 640, height: 360, left: 0, top: 140 });
});

test('toTensorData turns RGBA pixels into planar RGB between 0 and 1', () => {
  const out = toTensorData(new Uint8ClampedArray([255, 0, 0, 255, 0, 255, 51, 255]));
  assert.deepEqual([...out].map((v) => Math.round(v * 10) / 10), [1, 0, 0, 1, 0, 0.2]);
});

// output [1, 4 + jumlah kelas, anchors], disusun per baris
function fakeOutput(anchors) {
  const rows = 4 + CLASSES.length;
  const data = new Float32Array(rows * anchors.length);
  anchors.forEach(([cx, cy, w, h, cls, score], i) => {
    [cx, cy, w, h].forEach((v, r) => { data[r * anchors.length + i] = v; });
    data[(4 + cls) * anchors.length + i] = score;
  });
  return { data, dims: [1, rows, anchors.length] };
}

test('decode maps boxes back to the source image and suppresses overlaps', () => {
  const box = letterbox(1280, 720);
  const out = fakeOutput([
    [100, 240, 40, 60, 5, 0.9],
    [102, 241, 40, 60, 5, 0.6], // tumpang tindih dengan yang pertama
    [100, 240, 40, 60, 4, 0.5], // kelas lain tetap dipertahankan
    [400, 300, 20, 20, 3, 0.1], // di bawah ambang
  ]);
  const found = decode(out, box, 1280, 720);
  assert.deepEqual(found.map((d) => [d.label, Math.round(d.score * 100)]), [['excavator', 90], ['dump_truck', 50]]);
  assert.deepEqual([found[0].x, found[0].y, found[0].w, found[0].h], [160, 140, 80, 120]);
});

test('boxes are clipped to the image', () => {
  const [d] = decode(fakeOutput([[0, 140, 100, 100, 0, 0.8]]), letterbox(1280, 720), 1280, 720);
  assert.deepEqual([d.x, d.y, d.w, d.h], [0, 0, 100, 100]);
});
