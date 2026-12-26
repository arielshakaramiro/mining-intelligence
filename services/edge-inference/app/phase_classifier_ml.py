"""Implementasi MLPhaseClassifier.

Menggantikan PhaseClassifier rule-based dengan model klasifikasi citra (MobileNet)
berbasis ONNX. Dipanggil per-frame pada crop ekskavator.

Menjalankan model terpisah sesuai prinsip CLAUDE.md §4.
"""

import json
import os
from collections import deque
from typing import Any

import cv2
import numpy as np
import onnxruntime as ort

# Type bbox (x1, y1, x2, y2)
BBox = tuple[float, float, float, float]


def _softmax(x: np.ndarray) -> np.ndarray:
    e_x = np.exp(x - np.max(x))
    return e_x / e_x.sum(axis=-1, keepdims=True)


class MLPhaseClassifier:
    """Klasifikasi fase ekskavator menggunakan ONNX Image Classifier (mis. MobileNet)."""

    def __init__(self, smoothing_window: int = 5) -> None:
        self.session: ort.InferenceSession | None = None
        self.input_name: str = ""
        self.input_shape: tuple[int, ...] = tuple()
        self.classes: dict[int, str] = {}
        self.smoothing_window = smoothing_window

        # State per-track untuk temporal smoothing
        # map: track_id -> deque of class probabilities
        self._track_history: dict[int, deque[np.ndarray]] = {}

    def load(self, model_path: str, **kwargs: Any) -> None:
        """Load ONNX model dan .classes.json sidecar."""
        print(f"Loading ML Phase Classifier dari {model_path}...")

        # Load class map sidecar
        classes_path = os.path.splitext(model_path)[0] + ".classes.json"
        if not os.path.exists(classes_path):
            raise FileNotFoundError(f"File kelas tidak ditemukan: {classes_path}")
        with open(classes_path) as f:
            class_map = json.load(f)
            self.classes = {int(k): str(v) for k, v in class_map.items()}

        # Load ONNX session
        providers = ["CPUExecutionProvider"]
        if "CUDAExecutionProvider" in ort.get_available_providers():
            providers.insert(0, "CUDAExecutionProvider")

        self.session = ort.InferenceSession(model_path, providers=providers)
        self.input_name = self.session.get_inputs()[0].name
        self.input_shape = self.session.get_inputs()[0].shape  # mis. (1, 3, 224, 224)

    def _preprocess(self, crop: np.ndarray) -> np.ndarray:
        """Preprocess crop BGR untuk MobileNet (ImageNet normalization)."""
        # Ekstrak target H, W dari shape model
        _, _, h, w = self.input_shape
        resized = cv2.resize(crop, (w, h))

        # BGR -> RGB, HWC -> CHW
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        chw = rgb.transpose((2, 0, 1))

        # Normalisasi ImageNet
        img = chw.astype(np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(3, 1, 1)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(3, 1, 1)
        img = (img - mean) / std

        return np.expand_dims(img, axis=0)

    def classify(
        self,
        track_id: int,
        exc_bbox: BBox,
        timestamp_sec: float,
        frame: np.ndarray,
        truck_bboxes: list[BBox] | None = None,
    ) -> tuple[str, float]:
        """Prediksi fase untuk track ini. Return (nama_fase, confidence).

        Signature diperluas dengan `frame` agar bisa melakukan crop.
        """
        if self.session is None:
            raise RuntimeError("Model belum di-load")

        # 1. Ekstrak crop
        h, w = frame.shape[:2]
        x1, y1, x2, y2 = exc_bbox
        pad = 10
        cx1 = max(0, int(x1) - pad)
        cy1 = max(0, int(y1) - pad)
        cx2 = min(w, int(x2) + pad)
        cy2 = min(h, int(y2) + pad)

        if cx2 - cx1 < 2 or cy2 - cy1 < 2:
            return ("idle", 1.0)  # fallback

        crop = frame[cy1:cy2, cx1:cx2]

        # 2. Inference
        tensor = self._preprocess(crop)
        logits = self.session.run(None, {self.input_name: tensor})[0]
        probs = _softmax(logits[0])

        # 3. Temporal smoothing
        if track_id not in self._track_history:
            self._track_history[track_id] = deque(maxlen=self.smoothing_window)

        self._track_history[track_id].append(probs)

        # Rata-rata probabilitas selama Jendela
        avg_probs = np.mean(self._track_history[track_id], axis=0)

        # Prediksi akhir
        class_idx = int(np.argmax(avg_probs))
        confidence = float(avg_probs[class_idx])
        phase_name = self.classes.get(class_idx, "idle")

        return phase_name, confidence

    def reset(self, track_id: int | None = None) -> None:
        """Bersihkan state smoothing."""
        if track_id is None:
            self._track_history.clear()
        else:
            self._track_history.pop(track_id, None)
