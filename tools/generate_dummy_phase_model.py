import json
import os
import sys

try:
    import torch
    import torch.nn as nn
    from torchvision.models import mobilenet_v2
except ImportError:
    print("Error: Library 'torch' atau 'torchvision' tidak ditemukan.")
    print("Install dengan: pip install torch torchvision onnx")
    sys.exit(1)

def generate_dummy_model(output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    
    # 1. Buat model MobileNetV2 pre-trained (dummy weights tidak masalah untuk demo)
    model = mobilenet_v2(pretrained=False)
    
    # Ubah layer klasifikasi terakhir menjadi 4 kelas: digging, swing, dumping, idle
    model.classifier[1] = nn.Linear(model.last_channel, 4)
    model.eval()

    # 2. Buat tensor input dummy sesuai ekspektasi (1, 3, 224, 224) RGB
    dummy_input = torch.randn(1, 3, 224, 224)

    # 3. Export ke format ONNX
    onnx_path = os.path.join(output_dir, "dummy_phase_classifier.onnx")
    print(f"Exporting ONNX model to {onnx_path}...")
    export_kwargs = dict(
        export_params=True,
        opset_version=12,
        do_constant_folding=True,
        input_names=["input"],
        output_names=["output"],
        dynamic_axes={"input": {0: "batch_size"}, "output": {0: "batch_size"}},
    )
    # torch >= 2.9 default ke exporter dynamo yang butuh 'onnxscript'.
    # Paksa exporter legacy (TorchScript). Parameter 'dynamo' hanya ada di
    # torch baru; versi lama akan melempar TypeError → jalankan tanpa itu.
    try:
        torch.onnx.export(model, dummy_input, onnx_path, dynamo=False, **export_kwargs)
    except TypeError:
        torch.onnx.export(model, dummy_input, onnx_path, **export_kwargs)

    # 4. Buat file .classes.json pendamping untuk MLPhaseClassifier
    classes_map = {
        "0": "digging",
        "1": "swing",
        "2": "dumping",
        "3": "idle"
    }
    classes_path = os.path.join(output_dir, "dummy_phase_classifier.classes.json")
    with open(classes_path, "w") as f:
        json.dump(classes_map, f, indent=4)
        
    print(f"Generated sidecar classes at {classes_path}")
    print("Selesai! Dummy model siap digunakan.")

if __name__ == "__main__":
    generate_dummy_model("models")
