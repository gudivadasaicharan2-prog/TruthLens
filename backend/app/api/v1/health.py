import importlib
import importlib.util
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    models: dict


_SERVICE_SPECS = (
    {
        "key": "image",
        "module": "app.services.image_deepfake",
        "analyzer": "analyze_image",
        "detection_mode": "heuristic",
        "description": "OpenCV/PIL/NumPy EXIF, ELA, noise, and frequency forensics",
    },
    {
        "key": "video",
        "module": "app.services.video_deepfake",
        "analyzer": "analyze_video",
        "detection_mode": "heuristic",
        "description": "OpenCV/NumPy keyframe face-consistency, lip-sync, and duplication forensics",
    },
    {
        "key": "audio",
        "module": "app.services.audio_deepfake",
        "analyzer": "analyze_audio",
        "detection_mode": "heuristic",
        "description": "Librosa/NumPy spectral, pitch, and voice-cloning forensics",
        "optional_deps": ("librosa",),
    },
)


def _check_service(spec: dict) -> dict:
    """Dynamically verify a detection service module and its analyzer function."""
    module_path = spec["module"]
    analyzer_name = spec["analyzer"]
    base = {
        "available": False,
        "loaded": False,
        "detection_mode": spec["detection_mode"],
        "pretrained_model_available": False,
        "analyzer": f"{module_path}.{analyzer_name}",
        "model_name": "Unavailable",
        "error": None,
    }

    try:
        module = importlib.import_module(module_path)
    except Exception as exc:
        base["error"] = f"Import failed: {exc}"
        return base

    analyzer = getattr(module, analyzer_name, None)
    if not callable(analyzer):
        base["error"] = f"Missing callable analyzer '{analyzer_name}' in {module_path}"
        return base

    missing_deps = [
        dep for dep in spec.get("optional_deps", ())
        if importlib.util.find_spec(dep) is None
    ]

    base["available"] = True
    base["loaded"] = True
    base["model_name"] = f"Heuristic ({spec['description']})"
    if missing_deps:
        base["error"] = (
            f"Optional dependency missing ({', '.join(missing_deps)}); "
            "running in limited fallback mode"
        )
    return base


@router.get("/models", response_model=HealthResponse)
def check_models():
    """Check detection service availability and distinguish heuristic vs ML models."""
    services = {spec["key"]: _check_service(spec) for spec in _SERVICE_SPECS}

    all_available = all(info["available"] for info in services.values())
    any_errors = any(info["error"] is not None for info in services.values())

    if all_available and not any_errors:
        status = "healthy"
    elif any(info["available"] for info in services.values()):
        status = "degraded"
    else:
        status = "unhealthy"

    return {
        "status": status,
        "models": services,
    }

@router.get("/")
def health_check():
    """Basic health check endpoint"""
    return {"status": "ok", "service": "truthlens-backend"}
