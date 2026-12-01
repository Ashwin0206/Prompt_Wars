"""Image validation, YOLO inference, and annotated-image storage."""

from __future__ import annotations

import io
import os
import tempfile
import threading
import uuid
from collections import Counter
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, UnidentifiedImageError

MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
SUPPORTED_CLASSES = {0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
_MODEL_NAME = "yolov8n.pt"
_model: Any | None = None
_model_lock = threading.Lock()
_inference_lock = threading.Lock()
ANNOTATED_DIR = Path(tempfile.gettempdir()) / "resqai-annotated"


class ImageValidationError(ValueError):
    """An uploaded file is not an acceptable image."""


def validate_image(data: bytes, filename: str | None) -> Image.Image:
    """Validate extension, payload size, and actual decodable JPEG/PNG content."""
    suffix = Path(filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ImageValidationError("Upload a JPG, JPEG, or PNG image.")
    if not data:
        raise ImageValidationError("The uploaded file is empty.")
    if len(data) > MAX_IMAGE_BYTES:
        raise ImageValidationError("Image exceeds the 10 MB upload limit.")
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.format not in {"JPEG", "PNG"}:
                raise ImageValidationError("The file content must be a JPEG or PNG image.")
            if probe.width * probe.height > MAX_IMAGE_PIXELS:
                raise ImageValidationError("Image dimensions are too large to process safely.")
            probe.verify()
        image = Image.open(io.BytesIO(data))
        image.load()
        return image.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ImageValidationError("The image is corrupted or could not be decoded.") from exc


def get_model() -> Any:
    """Create one shared YOLO model, storing downloaded weights outside the repo."""
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                cache_dir = Path(os.getenv("RESQAI_MODEL_CACHE", Path(tempfile.gettempdir()) / "resqai-model-cache"))
                cache_dir.mkdir(parents=True, exist_ok=True)
                os.environ.setdefault("YOLO_CONFIG_DIR", str(cache_dir / "ultralytics"))
                from ultralytics import YOLO

                # A full external path makes Ultralytics cache downloads outside the repo.
                _model = YOLO(str(cache_dir / _MODEL_NAME))
    return _model


def analyze_image(image: Image.Image, confidence: float = 0.35) -> tuple[dict[str, Any], bytes]:
    """Run CPU-safe YOLO inference and return JSON-ready detections and a PNG."""
    model = get_model()
    with _inference_lock:
        result = model.predict(image, conf=confidence, device="cpu", verbose=False)[0]
    draw = ImageDraw.Draw(image)
    detections: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    boxes = result.boxes
    if boxes is not None:
        for box in boxes:
            class_id = int(box.cls.item())
            if class_id not in SUPPORTED_CLASSES:
                continue
            name = SUPPORTED_CLASSES[class_id]
            score = float(box.conf.item())
            x1, y1, x2, y2 = (float(value) for value in box.xyxy[0].tolist())
            draw.rectangle((x1, y1, x2, y2), outline="#38e0b4", width=max(3, image.width // 400))
            label = f"{name} {score:.0%}"
            bounds = draw.textbbox((x1, y1), label)
            draw.rectangle(bounds, fill="#102522")
            draw.text((x1, y1), label, fill="white")
            detections.append({"class_name": name, "confidence": round(score, 4), "bbox": {"x1": round(x1, 2), "y1": round(y1, 2), "x2": round(x2, 2), "y2": round(y2, 2)}})
            counts[name] += 1
    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    return {"total_objects": len(detections), "counts_by_class": dict(counts), "detections": detections}, output.getvalue()


def store_annotated_image(data: bytes) -> str:
    """Save a generated image under an unguessable ID in the OS temp directory."""
    ANNOTATED_DIR.mkdir(parents=True, exist_ok=True)
    image_id = str(uuid.uuid4())
    (ANNOTATED_DIR / f"{image_id}.png").write_bytes(data)
    return image_id


def get_annotated_path(image_id: str) -> Path | None:
    """Resolve only a validated UUID to an image in the generated-image directory."""
    try:
        safe_id = str(uuid.UUID(image_id))
    except ValueError:
        return None
    path = ANNOTATED_DIR / f"{safe_id}.png"
    return path if path.is_file() else None
