// Gambar satu frame beserta kotak deteksinya ke canvas.
export function draw(canvas, source, width, height, found) {
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext('2d');
  context.drawImage(source, 0, 0, width, height);
  const size = Math.max(12, Math.round(width / 55));
  context.font = `${size}px monospace`;
  context.lineWidth = Math.max(2, width / 400);
  for (const d of found) {
    context.strokeStyle = '#00F0FF';
    context.strokeRect(d.x, d.y, d.w, d.h);
    const text = `${d.label} ${Math.round(d.score * 100)}%`;
    const top = Math.max(0, d.y - size - 4);
    context.fillStyle = '#00F0FF';
    context.fillRect(d.x, top, context.measureText(text).width + 8, size + 4);
    context.fillStyle = '#03080A';
    context.fillText(text, d.x + 4, top + size);
  }
}
