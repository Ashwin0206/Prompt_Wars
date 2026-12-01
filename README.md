# Disaster Assessment & Emergency Response System

A development foundation for an agentic system that will support disaster assessment and emergency response. The first feature analyzes uploaded JPG/PNG imagery using Ultralytics YOLOv8n and returns supported people and vehicle detections with an annotated image.

## Technology stack

- **Backend:** Python 3.10+, FastAPI, Uvicorn
- **Frontend:** JavaScript, React, Vite, Axios, React Router, Leaflet, React-Leaflet, Lucide React
- **Image detection:** Pillow; optional Ultralytics YOLOv8n and PyTorch CPU runtime

## Project structure

```text
backend/       FastAPI application and Python dependency files
frontend/      React + Vite application
ai_engine/     Future detection, damage assessment, and inference modules
geospatial/    Future georeferencing, spatial analysis, and route planning
data/          Input and processed imagery/map data
outputs/       Generated video, GeoJSON, and reports
tests/         Project tests
docs/          Project documentation
```

## Prerequisites

- Python 3.10 or later
- Node.js and npm

## Installation

From the project root, create and activate the Python environment.

**Windows PowerShell:**

```powershell
py -3.10 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

**macOS/Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
```

Install the frontend dependencies:

```bash
cd frontend
npm install
cd ..
```

Copy `backend/.env.example` to `backend/.env` when local configuration is needed. The example contains placeholders only.

## Start the application

Run the backend from the project root after activating `venv`:

```bash
uvicorn app.main:app --reload --app-dir backend
```

The API is at <http://127.0.0.1:8000>. Interactive API documentation is at <http://127.0.0.1:8000/docs> (OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>).

Start the frontend in a second terminal:

```bash
cd frontend
npm run dev
```

Vite prints the local frontend URL (normally <http://localhost:5173>). The backend CORS configuration allows this development origin.

## Optional dependency groups

These are intentionally not installed by the base setup. Activate `venv` and run the relevant command from the project root when needed:

```bash
python -m pip install -r backend/requirements-ai.txt
python -m pip install -r backend/requirements-geospatial.txt
python -m pip install -r backend/requirements-agents.txt
```

PyTorch installation can depend on the target operating system and CUDA version; consult the official PyTorch installation selector if a specific accelerator build is required.

## API endpoints

- `GET /` — API welcome and documentation links
- `GET /health` — basic service health and version

## Future development modules

1. Satellite/UAV video ingestion and object detection.
2. Damage assessment and image georeferencing from GNSS, camera metadata, orientation, and intrinsics.
3. Geospatial analysis of roads, population, hospitals, and other critical facilities.
4. Specialized agents for assessment, prioritization, and response planning.
5. Annotated video generation, interactive maps, resource/route recommendations, and GeoJSON/CSV exports.

Detection uses the pretrained `yolov8n.pt` COCO model. The model is downloaded on first use to the operating system's temporary model cache and is not included in the repository. Install it with `python -m pip install -r backend/requirements-ai.txt`. The initial startup may take time while model weights download. Inference currently targets CPU for compatibility.

### Image detection API

- `GET /api/v1/detection/health` — checks whether the optional YOLO package is installed without loading or downloading weights.
- `POST /api/v1/detection/analyze` — multipart form with an `image` field and optional `confidence` query parameter (0.05–0.95; default 0.35). Accepts JPEG/PNG up to 10 MB.
- `GET /api/v1/detection/annotated/{image_id}` — safely retrieves a generated annotated PNG by UUID.

The frontend development server proxies `/api` to `http://127.0.0.1:8000`. Set `VITE_API_BASE_URL` to the backend origin for a separately deployed frontend.

Run lightweight backend tests with `python -m unittest discover -s backend/tests -v` from the project root. No model download is required for tests.
