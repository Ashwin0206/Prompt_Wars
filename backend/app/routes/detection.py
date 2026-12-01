"""Upload and analyze disaster imagery."""

from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

from ai_engine.detection.service import (
    MAX_IMAGE_BYTES,
    ImageValidationError,
    analyze_image,
    get_annotated_path,
    store_annotated_image,
    validate_image,
)

router = APIRouter(prefix="/api/v1/detection", tags=["detection"])


@router.get("/health")
async def detection_health() -> dict[str, object]:
    """Report availability without triggering a model download."""
    from importlib.util import find_spec

    try:
        available = all(find_spec(package) is not None for package in ("ultralytics", "torch"))
    except (ImportError, ValueError):
        available = False
    return {"available": available, "engine": "ultralytics-yolov8n", "device": "cpu", "message": "YOLO installed; model loads on first analysis." if available else "Install backend/requirements-ai.txt to enable YOLO detection."}


@router.post("/analyze")
async def analyze(
    image: Annotated[UploadFile, File(description="JPG, JPEG, or PNG image; maximum 10 MB")],
    confidence: Annotated[float, Query(ge=0.05, le=0.95)] = 0.35,
) -> dict[str, object]:
    """Validate an image, run inference, and return structured detections."""
    chunks: list[bytes] = []
    total = 0
    while chunk := await image.read(1024 * 1024):
        total += len(chunk)
        if total > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=413, detail="Image exceeds the 10 MB upload limit.")
        chunks.append(chunk)
    try:
        decoded = validate_image(b"".join(chunks), image.filename)
    except ImageValidationError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    try:
        summary, annotated = await run_in_threadpool(analyze_image, decoded, confidence)
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="YOLO is not installed. Install backend/requirements-ai.txt.") from exc
    except Exception as exc:
        # Avoid returning model internals or local paths to an untrusted client.
        raise HTTPException(status_code=503, detail="The detection engine could not process this image.") from exc
    image_id = store_annotated_image(annotated)
    return {**summary, "annotated_image_url": f"/api/v1/detection/annotated/{image_id}"}


@router.get("/annotated/{image_id}")
async def annotated_image(image_id: str) -> FileResponse:
    """Serve only generated images addressed by UUID; never accepts file paths."""
    path = get_annotated_path(image_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Annotated image not found.")
    return FileResponse(path, media_type="image/png", filename="annotated-disaster-image.png")
