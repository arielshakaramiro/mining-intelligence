"""Interface abstrak detector — decoupling dari implementasi YOLO spesifik.

Alasan maintainability: YOLO26 masih relatif baru dan ekosistem YOLO cepat berubah.
Dengan interface ini, ganti model (YOLO26 -> versi lain / RF-DETR) cukup buat
implementasi baru tanpa menyentuh pipeline tracking & analytics.
"""

from abc import ABC, abstractmethod
from typing import Any

import numpy as np


class Detection:
    """Hasil deteksi satu objek, format netral (tidak terikat library tertentu)."""

    def __init__(
        self,
        bbox: tuple[float, float, float, float],
        class_name: str,
        confidence: float,
    ) -> None:
        self.bbox = bbox
        self.class_name = class_name
        self.confidence = confidence


class BaseDetector(ABC):
    """Kontrak yang harus dipenuhi semua implementasi detector."""

    @abstractmethod
    def load(self, model_path: str, **kwargs: Any) -> None:
        """Load model dari path."""

    @abstractmethod
    def detect(self, frame: np.ndarray) -> list[Detection]:
        """Deteksi objek pada satu frame BGR (OpenCV format)."""
