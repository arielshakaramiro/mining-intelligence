// Menjalankan model di browser. File pengguna tidak dikirim ke server mana pun.
import { decode, letterbox, SIZE, toTensorData } from './detect.js';

let loading = null;

function load() {
  loading ??= (async () => {
    const ort = await import('onnxruntime-web/wasm');
    ort.env.wasm.numThreads = 1; // tanpa cross-origin isolation hanya satu thread yang tersedia
    const session = await ort.InferenceSession.create('/models/excavator.onnx');
    return { ort, session };
  })().catch((error) => {
    loading = null; // boleh dicoba lagi
    throw error;
  });
  return loading;
}

const canvas = document.createElement('canvas');
canvas.width = SIZE;
canvas.height = SIZE;

export async function detect(source, width, height) {
  const { ort, session } = await load();
  const box = letterbox(width, height);
  const context = canvas.getContext('2d', { willReadFrequently: true });
  context.fillStyle = 'rgb(114,114,114)'; // warna padding yang dipakai saat training
  context.fillRect(0, 0, SIZE, SIZE);
  context.drawImage(source, box.left, box.top, box.width, box.height);
  const input = new ort.Tensor('float32', toTensorData(context.getImageData(0, 0, SIZE, SIZE).data), [1, 3, SIZE, SIZE]);
  const started = performance.now();
  const { output0 } = await session.run({ images: input });
  return { found: decode(output0, box, width, height), ms: Math.round(performance.now() - started) };
}
