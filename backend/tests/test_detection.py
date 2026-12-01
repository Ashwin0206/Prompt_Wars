"""Lightweight detection API tests; model inference is mocked."""

import io
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

from ai_engine.detection import service
from ai_engine.detection.service import ImageValidationError, validate_image
from backend.app.main import app

client = TestClient(app)


def jpeg_bytes() -> bytes:
    image = Image.new("RGB", (32, 24), "#88aa77")
    output = io.BytesIO()
    image.save(output, format="JPEG")
    return output.getvalue()


class DetectionTests(unittest.TestCase):
    def test_valid_jpeg_upload(self):
        self.assertEqual(validate_image(jpeg_bytes(), "scene.jpg").size, (32, 24))

    def test_rejects_invalid_extension(self):
        with self.assertRaisesRegex(ImageValidationError, "JPG"):
            validate_image(jpeg_bytes(), "scene.gif")

    def test_rejects_corrupted_image(self):
        with self.assertRaisesRegex(ImageValidationError, "corrupted"):
            validate_image(b"not an image", "scene.jpg")

    def test_rejects_oversized_image(self):
        with self.assertRaisesRegex(ImageValidationError, "10 MB"):
            validate_image(b"x" * (10 * 1024 * 1024 + 1), "scene.jpg")

    def test_rejects_extreme_image_dimensions(self):
        output = io.BytesIO()
        Image.new("1", (7000, 7000)).save(output, format="PNG")
        with self.assertRaisesRegex(ImageValidationError, "dimensions"):
            validate_image(output.getvalue(), "scene.png")

    def test_detection_response_structure_and_annotated_retrieval(self):
        fake = {"total_objects": 1, "counts_by_class": {"person": 1}, "detections": [{"class_name": "person", "confidence": 0.91, "bbox": {"x1": 1, "y1": 2, "x2": 20, "y2": 22}}]}
        with patch("backend.app.routes.detection.analyze_image", return_value=(fake, b"png")):
            response = client.post("/api/v1/detection/analyze", files={"image": ("scene.jpg", jpeg_bytes(), "image/jpeg")})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_objects"], 1)
        self.assertEqual(response.json()["detections"][0]["bbox"]["x2"], 20)
        image_id = response.json()["annotated_image_url"].rsplit("/", 1)[-1]
        with TemporaryDirectory() as temp_dir, patch.object(service, "ANNOTATED_DIR", Path(temp_dir)):
            (Path(temp_dir) / f"{image_id}.png").write_bytes(b"png")
            image_response = client.get(f"/api/v1/detection/annotated/{image_id}")
            self.assertEqual(image_response.status_code, 200)
            self.assertEqual(image_response.headers["content-type"], "image/png")

    def test_empty_detection_results_are_valid(self):
        fake = {"total_objects": 0, "counts_by_class": {}, "detections": []}
        with patch("backend.app.routes.detection.analyze_image", return_value=(fake, b"png")):
            response = client.post("/api/v1/detection/analyze", files={"image": ("scene.png", jpeg_bytes(), "image/png")})
        self.assertEqual(response.json()["detections"], [])

    def test_api_rejects_oversized_upload(self):
        response = client.post("/api/v1/detection/analyze", files={"image": ("scene.jpg", b"x" * (10 * 1024 * 1024 + 1), "image/jpeg")})
        self.assertEqual(response.status_code, 413)

    def test_health_endpoint_does_not_download_weights(self):
        response = client.get("/api/v1/detection/health")
        self.assertEqual(response.status_code, 200)
        self.assertIn("available", response.json())


if __name__ == "__main__":
    unittest.main()
