"""Implementasi PPE Detector (mengimplementasi BaseDetector).

MODEL TERPISAH dari detektor kendaraan (aturan CLAUDE.md §4 & Arsitektur.md §3):
mengganti/upgrade model PPE tidak menyentuh pipeline deteksi kendaraan.

Model: Hansung-Cho/yolov8-ppe-detection (Hugging Face, lisensi MIT), diexport ke ONNX.
Skema kelas = "Scheme 2" (positif/negatif eksplisit) — model langsung memberi tahu
pelanggaran lewat kelas `No-Hardhat` / `No-Safety Vest`, tanpa perlu inferensi spasial.

Class index model (dari model.names, diverifikasi saat export):
  0: Hardhat, 1: Mask, 2: NO-Hardhat, 3: NO-Mask, 4: NO-Safety Vest,
  5: Person, 6: Safety Cone, 7: Safety Vest, 8: machinery, 9: vehicle

Untuk MVP F4 kita hanya peduli helm & rompi (fokus PRD F4):
  Hardhat, NO-Hardhat, Safety Vest, NO-Safety Vest, Person.

Catatan pemakaian: model ini dijalankan pada CROP area person (bukan full frame),
sesuai desain pipeline — vehicle detector menemukan person, lalu crop-nya
diumpankan ke sini.
"""

from typing import Any

import cv2
import numpy as np
import onnxruntime as ort

from .base_detector import BaseDetector, Detection


class PPEDetector(BaseDetector):
    """Detector khusus APD (helm & rompi) berbasis ONNX."""

    # Peta index kelas -> nama kelas netral.
    # Konvensi model Hansung-Cho / Roboflow "Construction Site Safety" 10-class.
    PPE_CLASSES = {
        0: "hardhat",
        1: "mask",
        2: "no_hardhat",
        3: "no_mask",
        4: "no_safety_vest",
        5: "person",
        6: "safety_cone",
        7: "safety_vest",
        8: "machinery",
        9: "vehicle",
    }

    # Kelas yang relevan untuk F4 (helm & rompi saja). Mask, cone, machinery diabaikan.
    RELEVANT_CLASSES = {
        "hardhat",
        "no_hardhat",
        "safety_vest",
        "no_safety_vest",
        "person",
    }

    # Kelas yang menandakan PELANGGARAN (dipakai penuh di Minggu 5).
    VIOLATION_CLASSES = {"no_hardhat", "no_safety_vest"}

    def __init__(self) -> None:
        self.session: ort.InferenceSession | None = None
        self.input_name: str = ""
        self.output_name: str = ""
        self.input_shape: tuple[int, ...] = tuple()
        self.target_size: tuple[int, int] = (640, 640)

    def load(self, model_path: str, **_kwargs: Any) -> None:
        """Load ONNX model PPE menggunakan ONNX Runtime."""
        print(f"Loading PPE ONNX model from {model_path}...")

        providers = ["CPUExecutionProvider"]
        if "CUDAExecutionProvider" in ort.get_available_providers():
            providers.insert(0, "CUDAExecutionProvider")

        self.session = ort.InferenceSession(model_path, providers=providers)

        model_inputs = self.session.get_inputs()
        model_outputs = self.session.get_outputs()
        self.input_name = model_inputs[0].name
        self.output_name = model_outputs[0].name

        shape = model_inputs[0].shape
        self.input_shape = shape
        if len(shape) == 4 and isinstance(shape[2], int) and isinstance(shape[3], int):
            self.target_size = (shape[3], shape[2])  # (width, height)

        print(f"PPE model loaded. Input shape: {self.input_shape}, Target: {self.target_size}")

    def detect(self, frame: np.ndarray, conf_threshold: float = 0.4) -> list[Detection]:
        """Deteksi APD pada satu gambar BGR (idealnya crop area person).

        Hanya mengembalikan kelas yang relevan untuk F4 (helm & rompi).
        """
        if self.session is None:
            raise RuntimeError("PPE model belum di-load. Panggil load() dulu.")

        # Guard: crop bisa saja berukuran 0 (bbox di tepi frame)
        if frame is None or frame.size == 0 or frame.shape[0] < 2 or frame.shape[1] < 2:
            return []

        original_h, original_w = frame.shape[:2]

        input_tensor, ratio, (dw, dh) = self._preprocess(frame)
        outputs = self.session.run([self.output_name], {self.input_name: input_tensor})
        preds = outputs[0]
        if not isinstance(preds, np.ndarray):
            raise TypeError("Expected ndarray from session.run")

        return self._postprocess(preds, original_w, original_h, ratio, dw, dh, conf_threshold)

    def _preprocess(self, frame: np.ndarray) -> tuple[np.ndarray, float, tuple[float, float]]:
        """Letterbox resize -> tensor BCHW (identik dengan vehicle detector)."""
        shape = frame.shape[:2]  # h, w
        r = min(self.target_size[0] / shape[1], self.target_size[1] / shape[0])
        new_unpad = (int(round(shape[1] * r)), int(round(shape[0] * r)))

        dw = (self.target_size[0] - new_unpad[0]) / 2
        dh = (self.target_size[1] - new_unpad[1]) / 2

        if shape[::-1] != new_unpad:
            img = cv2.resize(frame, new_unpad, interpolation=cv2.INTER_LINEAR)
        else:
            img = frame.copy()

        top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
        left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
        img = cv2.copyMakeBorder(
            img, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114)
        )

        img = img[:, :, ::-1].transpose(2, 0, 1)  # BGR->RGB, HWC->CHW
        img = np.ascontiguousarray(img)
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
        conf_threshold: float,
    ) -> list[Detection]:
        """Parse output, filter kelas relevan, NMS, rescale ke koordinat crop asli."""
        preds = np.transpose(preds[0])  # -> [num_boxes, 4 + num_classes]

        boxes: list[list[float]] = []
        scores: list[float] = []
        class_ids: list[int] = []

        for row in preds:
            class_scores = row[4:]
            class_id = int(np.argmax(class_scores))
            confidence = float(class_scores[class_id])

            class_name = self.PPE_CLASSES.get(class_id)
            if confidence > conf_threshold and class_name in self.RELEVANT_CLASSES:
                x_center, y_center, w, h = row[0], row[1], row[2], row[3]
                x1 = x_center - (w / 2)
                y1 = y_center - (h / 2)
                boxes.append([float(x1), float(y1), float(w), float(h)])
                scores.append(confidence)
                class_ids.append(class_id)

        detections: list[Detection] = []
        if not boxes:
            return detections

        indices = cv2.dnn.NMSBoxes(boxes, scores, conf_threshold, 0.45)
        if len(indices) > 0:
            for i in np.array(indices).flatten():
                box = boxes[i]
                score = scores[i]
                class_name = self.PPE_CLASSES[class_ids[i]]

                x1 = (box[0] - dw) / ratio
                y1 = (box[1] - dh) / ratio
                x2 = (box[0] + box[2] - dw) / ratio
                y2 = (box[1] + box[3] - dh) / ratio

                x1 = max(0.0, min(x1, float(orig_w)))
                y1 = max(0.0, min(y1, float(orig_h)))
                x2 = max(0.0, min(x2, float(orig_w)))
                y2 = max(0.0, min(y2, float(orig_h)))

                if x2 > x1 and y2 > y1:
                    detections.append(
                        Detection(
                            bbox=(x1, y1, x2, y2),
                            class_name=class_name,
                            confidence=score,
                        )
                    )

        return detections
