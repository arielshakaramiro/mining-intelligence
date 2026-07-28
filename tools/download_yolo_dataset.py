"""Skrip untuk mengunduh dataset alat berat tambang (AIDCON / ACID) via Roboflow.

Digunakan untuk Fase 2: Fine-Tuning YOLO26.
Pastikan package `roboflow` terinstal: pip install -r requirements-train.txt

Cara pakai:
1. Dapatkan API Key Roboflow Anda.
2. Jalankan skrip:
   ROBOFLOW_API_KEY="api_key_anda" python tools/download_yolo_dataset.py
"""
import os
import sys
import argparse

try:
    from roboflow import Roboflow
except ImportError:
    print("Error: Library 'roboflow' tidak ditemukan.")
    print("Jalankan: pip install roboflow")
    sys.exit(1)

# Default ke project 'acid' (A Dataset for Construction and Infrastructure) atau dataset serupa
# Anda bisa mengganti argumen workspace dan project ini dengan link dataset public tambang lain di Roboflow Universe.
DEFAULT_WORKSPACE = "roboflow-universe-projects"
DEFAULT_PROJECT = "construction-equipment-t9y1f"
DEFAULT_VERSION = 1
DEFAULT_OUTPUT_DIR = "data/yolo_dataset"

def download_dataset(api_key: str, workspace: str, project: str, version: int, output_dir: str):
    print(f"Mempersiapkan unduhan dataset dari Roboflow Universe...")
    print(f"Workspace : {workspace}")
    print(f"Project   : {project} (v{version})")
    print(f"Target Dir: {output_dir}")

    os.makedirs(output_dir, exist_ok=True)

    rf = Roboflow(api_key=api_key)
    try:
        proj = rf.workspace(workspace).project(project)
        ver = proj.version(version)

        # Download format YOLOv8 (kompatibel untuk Ultralytics YOLO26 architecture kita)
        print("Mulai mengunduh... (Bisa memakan waktu tergantung koneksi internet)")
        # dataset.location akan menyimpan folder dataset yang diunduh
        dataset = ver.download("yolov8", location=output_dir)

        print("\n--- UNDUHAN SELESAI ---")
        print(f"Dataset YOLO telah diekstrak ke: {dataset.location}")
        print("Folder ini berisi subfolder 'train', 'valid', dan file 'data.yaml'.")
        print("Silakan zip folder ini dan upload ke Google Colab untuk training.")

    except Exception as e:
        print(f"\n[Error] Gagal mengunduh dataset: {e}")
        print("Pastikan ROBOFLOW_API_KEY Anda valid dan project tersedia secara publik.")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Download Custom Mining Dataset")
    parser.add_argument("--workspace", default=DEFAULT_WORKSPACE, help="Workspace Roboflow")
    parser.add_argument("--project", default=DEFAULT_PROJECT, help="Project name di Roboflow")
    parser.add_argument("--version", type=int, default=DEFAULT_VERSION, help="Versi dataset")
    parser.add_argument("--output", default=DEFAULT_OUTPUT_DIR, help="Folder tujuan")
    args = parser.parse_args()

    api_key = os.environ.get("ROBOFLOW_API_KEY")
    if not api_key:
        print("Error: ROBOFLOW_API_KEY environment variable tidak diset.")
        print("Contoh: ROBOFLOW_API_KEY='key' python tools/download_yolo_dataset.py")
        sys.exit(1)

    download_dataset(api_key, args.workspace, args.project, args.version, args.output)

if __name__ == "__main__":
    main()
