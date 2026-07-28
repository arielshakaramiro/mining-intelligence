"""Implementasi YOLO ONNX detector (mengimplementasi BaseDetector).

Membaca model ONNX via onnxruntime, pre-processing frame (letterbox resize),
menjalankan inferensi, dan memetakan output ke format Detection.

Classes target dari pre-trained COCO (karena ini versi MVP belum fine-tune):
- 0: person -> "person"
- 7: truck -> "haul_truck" (sebagai placeholder semua truk/alat berat besar)
Nanti saat menggunakan model yang sudah di-finetune, peta indeks ini akan disesuaikan.
"""
from typing import Any

import cv2
import numpy as np
import onnxruntime as ort

from .base_detector import BaseDetector, Detection


class YOLOONNXDetector(BaseDetector):
    """Detector menggunakan model YOLO yang diexport ke format ONNX."""

    # Peta indeks COCO ke kelas target MVP kita
    # (Hanya menggunakan person dan truck sebagai proxy alat berat untuk model pretrained)
    COCO_TARGET_CLASSES = {
        0: "person",
        7: "haul_truck",  # Truck di COCO diasumsikan sebagai target alat berat sementara
    }

    def __init__(self) -> None:
        self.session: ort.InferenceSession | None = None
        self.input_name: str = ""
        self.output_name: str = ""
        self.input_shape: tuple[int, ...] = tuple()
        self.target_size: tuple[int, int] = (640, 640)

    def load(self, model_path: str, **_kwargs: Any) -> None:
        """Load ONNX model menggunakan ONNX Runtime."""
        print(f"Loading ONNX model from {model_path}...")

        # Mencegah fallback ke CPU secara diam-diam jika GPU tidak tersedia
        providers = ["CPUExecutionProvider"]
        if "TensorrtExecutionProvider" in ort.get_available_providers():
            providers.insert(0, "TensorrtExecutionProvider")
        if "CUDAExecutionProvider" in ort.get_available_providers():
            providers.insert(0, "CUDAExecutionProvider")

        self.session = ort.InferenceSession(model_path, providers=providers)

        # Ambil nama node input/output dan shape
        model_inputs = self.session.get_inputs()
        model_outputs = self.session.get_outputs()

        self.input_name = model_inputs[0].name
        self.output_name = model_outputs[0].name

        # input shape biasanya ['batch', 'channels', 'height', 'width'] (BCHW)
        shape = model_inputs[0].shape
        self.input_shape = shape

        # Ekstrak ukuran target dari shape (asumsi CHW)
        if len(shape) == 4 and isinstance(shape[2], int) and isinstance(shape[3], int):
            self.target_size = (shape[3], shape[2])  # (width, height)

        print(f"Model loaded. Input shape: {self.input_shape}, Target size: {self.target_size}")

    def detect(self, frame: np.ndarray, conf_threshold: float = 0.4) -> list[Detection]:
        """Jalankan inferensi pada frame BGR dan kembalikan list Detection."""
        if self.session is None:
            raise RuntimeError("Model belum di-load. Panggil load() terlebih dahulu.")

        original_h, original_w = frame.shape[:2]

        # 1. PRE-PROCESSING
        input_tensor, ratio, (dw, dh) = self._preprocess(frame)

        # 2. INFERENSI
        outputs = self.session.run([self.output_name], {self.input_name: input_tensor})

        # Output YOLO biasanya [1, num_classes + 4, num_boxes]
        preds = outputs[0]
        if not isinstance(preds, np.ndarray):
            raise TypeError("Expected ndarray from session.run")

        # 3. POST-PROCESSING
        return self._postprocess(preds, original_w, original_h, ratio, dw, dh, conf_threshold)

    def _preprocess(self, frame: np.ndarray) -> tuple[np.ndarray, float, tuple[float, float]]:
        """Ubah BGR frame -> Tensor BCHW dengan letterbox pad."""
        # Letterbox padding menjaga aspect ratio
        shape = frame.shape[:2]  # h, w
        r = min(self.target_size[0] / shape[1], self.target_size[1] / shape[0])
        new_unpad = (int(round(shape[1] * r)), int(round(shape[0] * r)))

        dw = (self.target_size[0] - new_unpad[0]) / 2  # wh padding
        dh = (self.target_size[1] - new_unpad[1]) / 2

        if shape[::-1] != new_unpad:  # resize
            img = cv2.resize(frame, new_unpad, interpolation=cv2.INTER_LINEAR)
        else:
            img = frame.copy()

        # Tambahkan padding (gray color 114)
        top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
        left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
        img = cv2.copyMakeBorder(img, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))

        # Konversi color BGR ke RGB, lalu HWC ke CHW
        img = img[:, :, ::-1].transpose(2, 0, 1)  # BGR to RGB, to 3xHxW
        img = np.ascontiguousarray(img)

        # Normalize ke 0.0 - 1.0 dan buat tensor batch
        input_tensor = img.astype(np.float32) / 255.0
        input_tensor = np.expand_dims(input_tensor, axis=0)

        return input_tensor, r, (dw, dh)

    def _postprocess(
        self,
        preds: np.ndarray,
        orig_w: int,
        orig_h: int,
        ratio: float,
        dw: float,
        dh: float,
        conf_threshold: float
    ) -> list[Detection]:
        """Pilah box hasil prediksi dan konversi kembali ke koordinat frame asli."""
        # Output transpose ke [1, num_boxes, num_classes + 4]
        preds = np.transpose(preds[0])

        boxes = []
        scores = []
        class_ids = []

        # Ambil box yang melewati threshold (YOLOv8 standard output)
        # Baris berisi: x_center, y_center, width, height, class0_score, class1_score...
        for row in preds:
            class_scores = row[4:]
            class_id = np.argmax(class_scores)
            confidence = class_scores[class_id]

            # Filter hanya kelas target dan confidence tinggi
            if confidence > conf_threshold and class_id in self.COCO_TARGET_CLASSES:
                x_center, y_center, w, h = row[0], row[1], row[2], row[3]

                # Convert ke koordinat pojok [x1, y1, x2, y2]
                x1 = x_center - (w / 2)
                y1 = y_center - (h / 2)

                boxes.append([float(x1), float(y1), float(w), float(h)]) # Pakai format opencv [x,y,w,h]
                scores.append(float(confidence))
                class_ids.append(class_id)

        # NMS untuk membuang duplikat tumpang-tindih (karena kita load v8 bukan export end2end nms-free)
        indices = cv2.dnn.NMSBoxes(boxes, scores, conf_threshold, 0.45)

        detections = []
        if len(indices) > 0:
            # OpenCV NMSBoxes bisa me-return tuple atau array, kita standardisasi ke list 1D
            indices_flat = np.array(indices).flatten()
            for i in indices_flat:
                box = boxes[i]
                score = scores[i]
                class_name = self.COCO_TARGET_CLASSES[class_ids[i]]

                # Rescale koordinat ke gambar asli
                # box format dari dnn.NMSBoxes: [x1, y1, w, h]
                x1 = (box[0] - dw) / ratio
                y1 = (box[1] - dh) / ratio
                x2 = (box[0] + box[2] - dw) / ratio
                y2 = (box[1] + box[3] - dh) / ratio

                # Batasi ke dimensi frame
                x1 = max(0.0, min(float(x1), float(orig_w)))
                y1 = max(0.0, min(float(y1), float(orig_h)))
                x2 = max(0.0, min(float(x2), float(orig_w)))
                y2 = max(0.0, min(float(y2), float(orig_h)))

                # Skip invalid box
                if x2 > x1 and y2 > y1:
                    detections.append(Detection(
                        bbox=(x1, y1, x2, y2),
                        class_name=class_name,
                        confidence=score
                    ))

        return detections
