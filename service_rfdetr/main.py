from pathlib import Path

from fastapi import FastAPI, UploadFile, File
import numpy as np
import cv2
import time

from rfdetr import RFDETRMedium

app = FastAPI()

# ── CONFIG ─────────────────────────
MODEL_PATH = Path(__file__).resolve().with_name("rfdetr.pth")
CLASS_NAMES = ["fail"]
THRESHOLD = 0.8
# ───────────────────────────────────

model = None


@app.on_event("startup")
def load_model():
    global model
    print("Loading RF-DETR model...")

    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"RF-DETR checkpoint not found: {MODEL_PATH}")

    model = RFDETRMedium(pretrain_weights=str(MODEL_PATH))
    model.optimize_for_inference()

    print("Model loaded")


@app.post("/detect/rfdetr")
async def detect(file: UploadFile = File(...)):
    # ── PREPROCESS ──────────────────
    t0 = time.perf_counter()

    contents = await file.read()
    np_arr = np.frombuffer(contents, np.uint8)
    frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if frame is None:
        return {"error": "Invalid image"}
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    # ── INFERENCE ───────────────────
    detections = model.predict(frame_rgb, threshold=THRESHOLD)
    # ── POSTPROCESS ─────────────────
    count = len(detections)
    fail_count = sum(1 for cid in detections.class_id if cid == 0)
    boxes = detections.xyxy.tolist() if count > 0 else []

    return {"count": count, "fail_count": fail_count, "boxes": boxes}

# service start:
# uvicorn main:app --host 0.0.0.0 --port 8000
