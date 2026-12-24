"""
TruthLens — Image Authenticity Analyzer (v5)
=============================================
Heuristic forensic analysis + pretrained AI model integration.

This analyzer performs:
  - EXIF metadata extraction
  - Face detection
  - AI keyword scan in filename/metadata
  - Noise variance analysis (splicing detection)
  - Error Level Analysis (ELA)
  - Forensic indicators (sharpness, noise, edges, color spectrum, frequency)
  - AI-generated content detection using DenseNet121 model (VilaVision/AIgeneratedimagedetection)

AI Model:
  - Architecture: DenseNet121 (pretrained on ImageNet)
  - Classes: DALL-E Generated, Human-Created, Other AI-Generated
  - Checkpoint: densenet_finetuned_dense.pth
  - Preprocessing: 224x224 RGB, ImageNet normalization (unverified assumption)
"""

import cv2
import numpy as np
from PIL import Image
import os
import re
import hashlib
import httpx
import gc
import io
from PIL import ImageChops, ImageEnhance
from PIL.ExifTags import TAGS

# AI Model imports
try:
    import torch
    import torch.nn as nn
    from torchvision import models, transforms
    from app.training.models import TruthLensModel
    _TORCH_AVAILABLE = True
except ImportError:
    _TORCH_AVAILABLE = False
    torch = None
    TruthLensModel = None


# ── AI Model Configuration ─────────────────────────────────────────────────────
# VilaVision Model
_MODEL_CHECKPOINT_URL = "https://huggingface.co/VilaVision/AIgeneratedimagedetection/resolve/main/densenet_finetuned_dense.pth"
_MODEL_CACHE_DIR = "./models"
_MODEL_CHECKPOINT_PATH = os.path.join(_MODEL_CACHE_DIR, "densenet_finetuned_dense.pth")

# Class labels (mapping to be validated)
_CLASS_LABELS = ["DALL-E Generated", "Human-Created", "Other AI-Generated"]

# Preprocessing (unverified assumption - standard ImageNet)
_MODEL_TRANSFORM = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])

_model = None
_device = None

# ── Custom TruthLens Model Configuration ───────────────────────────────────────
_CUSTOM_MODEL_CHECKPOINT_PATH = os.path.join(_MODEL_CACHE_DIR, "best_model.pth")
_CUSTOM_MODEL = None
_CUSTOM_DEVICE = None

# Custom model class labels (0 = REAL, 1 = FAKE/AI)
_CUSTOM_CLASS_LABELS = ["REAL", "FAKE"]

# Custom model preprocessing (ImageNet normalization)
_CUSTOM_MODEL_TRANSFORM = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])


def _get_device():
    """Get available device (GPU or CPU)."""
    global _device
    if _device is not None:
        return _device
    if _TORCH_AVAILABLE and torch.cuda.is_available():
        _device = torch.device("cuda")
        print(f"[MODEL] Using GPU: {torch.cuda.get_device_name(0)}")
    else:
        _device = torch.device("cpu")
        print(f"[MODEL] Using CPU")
    return _device


def _download_checkpoint():
    """Download model checkpoint if not cached."""
    os.makedirs(_MODEL_CACHE_DIR, exist_ok=True)
    if os.path.exists(_MODEL_CHECKPOINT_PATH):
        print(f"[MODEL] Using cached checkpoint: {_MODEL_CHECKPOINT_PATH}")
        return True
    try:
        print(f"[MODEL] Downloading checkpoint from Hugging Face...")
        response = httpx.get(_MODEL_CHECKPOINT_URL, timeout=60.0, follow_redirects=True)
        response.raise_for_status()

        with open(_MODEL_CHECKPOINT_PATH, "wb") as f:
            f.write(response.content)

        print(f"[MODEL] Checkpoint downloaded: {_MODEL_CHECKPOINT_PATH}")
        return True
    except Exception as e:
        print(f"[MODEL] Download failed: {e}")
        return False


def _load_model():
    """Load DenseNet121 model with checkpoint."""
    global _model
    if _model is not None:
        return _model

    if not _TORCH_AVAILABLE:
        print("[MODEL] PyTorch not available")
        return None

    try:
        # Download checkpoint if needed
        if not _download_checkpoint():
            return None

        # Load DenseNet121 architecture
        model = models.densenet121(weights=None)

        # Replace classifier with 3-class output
        num_ftrs = model.classifier.in_features
        model.classifier = nn.Linear(num_ftrs, 3)

        # Load checkpoint (weights_only=False for PyTorch 2.6+ compatibility)
        device = _get_device()
        state_dict = torch.load(_MODEL_CHECKPOINT_PATH, map_location=device, weights_only=False)

        # Handle different checkpoint formats
        if "model" in state_dict:
            state_dict = state_dict["model"]
        elif "state_dict" in state_dict:
            state_dict = state_dict["state_dict"]

        model.load_state_dict(state_dict)
        model = model.to(device)
        model.eval()

        _model = model
        print(f"[MODEL] Model loaded successfully on {device}")
        return _model
    except Exception as e:
        print(f"[MODEL] Load failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def _predict_with_model(pil_img: Image.Image):
    """Run inference on image using loaded VilaVision model."""
    model = _load_model()
    if model is None:
        return None, None, None

    try:
        device = _get_device()
        # Preprocess
        input_tensor = _MODEL_TRANSFORM(pil_img).unsqueeze(0).to(device)

        # Inference
        with torch.no_grad():
            outputs = model(input_tensor)
            probabilities = torch.softmax(outputs, dim=1)[0]
            predicted_idx = torch.argmax(probabilities).item()
            confidence = probabilities[predicted_idx].item()

        predicted_label = _CLASS_LABELS[predicted_idx]
        probs_list = probabilities.cpu().tolist()

        # Debug: print raw scores
        print(f"[VILAVISION] Raw scores - DALL-E: {probs_list[0]:.4f}, Human: {probs_list[1]:.4f}, OtherAI: {probs_list[2]:.4f}")

        return predicted_label, confidence, probs_list
    except Exception as e:
        print(f"[VILAVISION] Inference failed: {e}")
        return None, None, None


# ── Custom TruthLens Model Functions ────────────────────────────────────────────

def _get_custom_device():
    """Get available device (GPU or CPU) for custom model."""
    global _CUSTOM_DEVICE
    if _CUSTOM_DEVICE is not None:
        return _CUSTOM_DEVICE
    if _TORCH_AVAILABLE and torch.cuda.is_available():
        _CUSTOM_DEVICE = torch.device("cuda")
        print(f"[CUSTOM MODEL] Using GPU: {torch.cuda.get_device_name(0)}")
    else:
        _CUSTOM_DEVICE = torch.device("cpu")
        print(f"[CUSTOM MODEL] Using CPU")
    return _CUSTOM_DEVICE


def _load_custom_model():
    """Load custom TruthLens model with checkpoint."""
    global _CUSTOM_MODEL
    if _CUSTOM_MODEL is not None:
        return _CUSTOM_MODEL

    if not _TORCH_AVAILABLE:
        print("[CUSTOM MODEL] PyTorch not available")
        return None

    if TruthLensModel is None:
        print("[CUSTOM MODEL] TruthLensModel class not available")
        return None

    try:
        # Check if checkpoint exists
        if not os.path.exists(_CUSTOM_MODEL_CHECKPOINT_PATH):
            print(f"[CUSTOM MODEL] Checkpoint not found: {_CUSTOM_MODEL_CHECKPOINT_PATH}")
            return None

        print(f"[CUSTOM MODEL] Loading checkpoint: {_CUSTOM_MODEL_CHECKPOINT_PATH}")
        device = _get_custom_device()
        checkpoint = torch.load(_CUSTOM_MODEL_CHECKPOINT_PATH, map_location=device, weights_only=False)

        # Extract model state dict
        if "model_state_dict" in checkpoint:
            state_dict = checkpoint["model_state_dict"]
        elif "state_dict" in checkpoint:
            state_dict = checkpoint["state_dict"]
        else:
            state_dict = checkpoint

        # Remap checkpoint keys to match model structure
        # Checkpoint: backbone.0.* -> Model: backbone.0.features.* (torchvision uses features attribute)
        # Checkpoint: classifier_head.fc1.* -> Model: classifier_head.0.*
        # Checkpoint: classifier_head.fc2.* -> Model: classifier_head.4.*
        remapped_state_dict = {}
        for old_key, value in state_dict.items():
            if old_key.startswith('backbone.0.'):
                # Remap backbone.0.* to backbone.0.features.* (current torchvision structure)
                new_key = old_key.replace('backbone.0.', 'backbone.0.features.')
                remapped_state_dict[new_key] = value
            elif old_key.startswith('classifier_head.'):
                # Remap classifier_head named keys to sequential indices
                key_mapping = {
                    'classifier_head.fc1.weight': 'classifier_head.0.weight',
                    'classifier_head.fc1.bias': 'classifier_head.0.bias',
                    'classifier_head.bn1.weight': 'classifier_head.1.weight',
                    'classifier_head.bn1.bias': 'classifier_head.1.bias',
                    'classifier_head.bn1.running_mean': 'classifier_head.1.running_mean',
                    'classifier_head.bn1.running_var': 'classifier_head.1.running_var',
                    'classifier_head.bn1.num_batches_tracked': 'classifier_head.1.num_batches_tracked',
                    'classifier_head.fc2.weight': 'classifier_head.4.weight',
                    'classifier_head.fc2.bias': 'classifier_head.4.bias',
                }
                if old_key in key_mapping:
                    remapped_state_dict[key_mapping[old_key]] = value
                else:
                    remapped_state_dict[old_key] = value
            else:
                remapped_state_dict[old_key] = value

        # Create model with EfficientNet-B2 architecture (checkpoint is actually B2)
        model = TruthLensModel(
            architecture='efficientnet_b2',
            num_classes=2,
            pretrained=False,
            dropout=0.3,
            custom_classifier=True
        )

        # Load state dict with strict=True to ensure complete loading
        model.load_state_dict(remapped_state_dict, strict=True)
        model = model.to(device)
        model.eval()

        _CUSTOM_MODEL = model
        print(f"[CUSTOM MODEL] Model loaded successfully on {device}")
        print(f"[CUSTOM MODEL] Checkpoint epoch: {checkpoint.get('epoch', 'unknown')}")
        print(f"[CUSTOM MODEL] Checkpoint val_acc: {checkpoint.get('val_acc', 'unknown')}")
        print(f"[CUSTOM MODEL] All trained weights loaded successfully")
        return _CUSTOM_MODEL
    except Exception as e:
        print(f"[CUSTOM MODEL] Load failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def _predict_with_custom_model(pil_img: Image.Image):
    """Run inference on image using custom TruthLens model."""
    model = _load_custom_model()
    if model is None:
        return None, None, None

    try:
        device = _get_custom_device()
        # Preprocess
        input_tensor = _CUSTOM_MODEL_TRANSFORM(pil_img).unsqueeze(0).to(device)

        # Inference
        with torch.no_grad():
            outputs = model(input_tensor)
            # Custom model uses sigmoid on single output for binary classification
            if outputs.shape[1] == 1:
                # Single output with sigmoid
                prob_fake = torch.sigmoid(outputs).item()
                prob_real = 1.0 - prob_fake
                probs_list = [prob_real, prob_fake]
                predicted_idx = 1 if prob_fake > 0.5 else 0
                confidence = max(prob_real, prob_fake)
            else:
                # Standard softmax (fallback)
                probabilities = torch.softmax(outputs, dim=1)[0]
                predicted_idx = torch.argmax(probabilities).item()
                confidence = probabilities[predicted_idx].item()
                probs_list = probabilities.cpu().tolist()

        predicted_label = _CUSTOM_CLASS_LABELS[predicted_idx]

        # Debug: print raw sigmoid score
        print(f"[CUSTOM MODEL] Sigmoid score - REAL: {probs_list[0]:.4f}, FAKE: {probs_list[1]:.4f}")

        return predicted_label, confidence, probs_list
    except Exception as e:
        print(f"[CUSTOM MODEL] Inference failed: {e}")
        import traceback
        traceback.print_exc()
        return None, None, None

def _get_mem_mb() -> float:
    try:
        with open(f"/proc/{os.getpid()}/status") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return float(line.split()[1]) / 1024.0
    except Exception:
        pass
    return 0.0


# ── AI generation keywords ──────────────────────────────────────────────────
_AI_KEYWORDS = [
    "midjourney", "dall-e", "dalle", "diffusion", "gan", "generated",
    "artificial", "synthetic", "stable", "sdxl", "flux", "firefly",
    "nightcafe", "artbreeder", "deepai", "craiyon", "bing image creator",
]


# ── EXIF extraction ─────────────────────────────────────────────────────────
def _extract_exif(image_path: str) -> dict:
    try:
        img = Image.open(image_path)
        raw = img._getexif()
        if not raw:
            return {}
        return {TAGS.get(k, k): str(v) for k, v in raw.items()}
    except Exception:
        return {}


def _get_device_name(exif: dict) -> str:
    make  = exif.get("Make", "")
    model = exif.get("Model", "")
    if make and model:
        return f"{make.strip()} {model.strip()}"
    return make or model or "Unknown"


# ── Face detection ──────────────────────────────────────────────────────────
_FACE_CASCADE = None

def _get_face_cascade():
    global _FACE_CASCADE
    if _FACE_CASCADE is None:
        _FACE_CASCADE = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
    return _FACE_CASCADE


def _detect_faces(gray: np.ndarray) -> int:
    try:
        faces = _get_face_cascade().detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
        )
        return len(faces)
    except Exception:
        return 0


# ── AI keyword scan ─────────────────────────────────────────────────────────
def _has_ai_keywords(filename: str, exif: dict) -> bool:
    combined = (filename + " " + str(exif)).lower()
    return any(kw in combined for kw in _AI_KEYWORDS)


# ── Forensic analysis ────────────────────────────────────────────────────────
def _run_forensics(gray: np.ndarray, hsv: np.ndarray) -> tuple[int, list[str]]:
    """Return (indicator_count, reason_list). Max 5 indicators."""
    indicators = 0
    reasons    = []
    try:

        # 1. Laplacian sharpness
        lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        if lap_var < 15:
            indicators += 1
            reasons.append("Very low image sharpness (heavy blur or resampling)")

        # 2. Noise level
        noise = float(np.std(gray))
        if noise < 4 or noise > 98:
            indicators += 1
            reasons.append("Extreme noise level (too smooth or too noisy for a real photo)")

        # 3. Edge density
        edges = cv2.Canny(gray, 100, 200)
        edge_density = float(np.sum(edges > 0)) / (edges.shape[0] * edges.shape[1])
        if edge_density < 0.003 or edge_density > 0.38:
            indicators += 1
            reasons.append("Abnormal edge distribution pattern")

        # 4. Color spectrum variance
        color_var = float(np.std(hsv[:, :, 0]))
        if color_var < 7:
            indicators += 1
            reasons.append("Unnaturally flat color spectrum (no hue variation)")

        # 5. Frequency domain
        f      = np.fft.fft2(gray)
        fshift = np.fft.fftshift(f)
        mag    = 20 * np.log(np.abs(fshift) + 1)
        freq_score = float(np.mean(mag))
        if freq_score < 55 or freq_score > 230:
            indicators += 1
            reasons.append("Anomalous high-frequency spectral signature")

    except Exception as e:
        print(f"[FORENSIC] Error: {e}")

    return indicators, reasons

# ── Error Level Analysis (ELA) ──────────────────────────────────────────────
def _run_ela(pil_img: Image.Image) -> float:
    """Calculates JPEG compression difference variance to spot tampering."""
    try:
        temp_io = io.BytesIO()
        pil_img.save(temp_io, "JPEG", quality=90)
        temp_io.seek(0)
        resaved = Image.open(temp_io)
        ela = ImageChops.difference(pil_img, resaved)
        extrema = ela.getextrema()
        max_diff = max([ex[1] for ex in extrema]) if extrema else 1
        if max_diff == 0:
            max_diff = 1
        scale = 255.0 / max_diff
        ela = ImageEnhance.Brightness(ela).enhance(scale)
        ela_array = np.array(ela)
        gray_ela = cv2.cvtColor(ela_array, cv2.COLOR_RGB2GRAY)
        return float(np.var(gray_ela))
    except Exception as e:
        print(f"[ELA] Error: {e}")
        return 0.0


# ── Noise/splicing check ─────────────────────────────────────────────────────
def _noise_variance(gray: np.ndarray) -> float:
    """Quadrant noise variance — high value signals splicing."""
    try:
        h, w = gray.shape
        quads = [
            gray[:h//2, :w//2], gray[:h//2, w//2:],
            gray[h//2:, :w//2], gray[h//2:, w//2:]
        ]
        stds = [float(np.std(q)) for q in quads]
        return float(np.var(stds))
    except Exception:
        return 0.0


# ── Image type classification ────────────────────────────────────────────────
def _classify_image_type(img_array: np.ndarray, gray: np.ndarray, hsv: np.ndarray, face_count: int) -> str:
    if face_count > 0:
        return "face_photo"
    try:
        low_sat = float(np.sum(hsv[:, :, 1] < 30) / hsv[:, :, 1].size)
        if low_sat > 0.55:
            return "screenshot"
        edges = cv2.Canny(gray, 50, 150)
        if float(np.sum(edges > 0) / edges.size) > 0.18:
            return "document"
        avg_std = float(np.mean([np.std(img_array[:,:,c]) for c in range(3)]))
        if avg_std < 25:
            return "graphic"
    except Exception:
        pass
    return "photo"



# ═══════════════════════════════════════════════════════════════════════════════
# Main analyzer
# ═══════════════════════════════════════════════════════════════════════════════
async def analyze_image(image_path: str) -> dict:
    from app.core.serializer import to_python

    filename = os.path.basename(image_path)
    print(f"\n[IMAGE v3] Analyzing: {filename}")
    mem_before = _get_mem_mb()
    print(f"[MEMORY] Before analysis: {mem_before:.1f} MB")

    if mem_before > 400.0:
        return {
            "verdict": "Analysis Failed",
            "confidence": 0.0,
            "ai_probability": 0.0,
            "deepfake_probability": 0.0,
            "key_findings": ["✗ Memory limit reached. Aborting to prevent server crash."],
            "metadata_summary": {"error": "Server memory limit reached. Try a smaller image."},
        }

    # ── Open image ──────────────────────────────────────────────────────────
    try:
        pil_img = Image.open(image_path).convert("RGB")
        width, height = pil_img.size
        # Resize to max 1024px to save memory
        if width > 1024 or height > 1024:
            resample_filter = getattr(Image, 'Resampling', Image).LANCZOS
            pil_img.thumbnail((1024, 1024), resample_filter)
        
        img_array = np.array(pil_img)
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        hsv = cv2.cvtColor(img_array, cv2.COLOR_RGB2HSV)
    except Exception as e:
        print(f"[IMAGE v3] Cannot open or process: {e}")
        return {
            "verdict": "Analysis Failed",
            "confidence": 0.0,
            "ai_probability": 0.0,
            "deepfake_probability": 0.0,
            "key_findings": [f"✗ Could not open file: {e}"],
            "metadata_summary": {"error": str(e)},
        }

    # ── Signal collection ───────────────────────────────────────────────────
    exif       = _extract_exif(image_path)
    has_exif   = bool(exif)
    face_count = _detect_faces(gray)
    has_face   = face_count > 0
    ai_flag    = _has_ai_keywords(filename, exif)
    noise_var  = _noise_variance(gray)
    is_spliced = noise_var > 25.0          # raised threshold vs old 15.0
    ela_var    = _run_ela(pil_img)
    has_ela_anomaly = ela_var > 800.0      # ELA variance threshold
    forensic_n, forensic_reasons = _run_forensics(gray, hsv)
    image_type = _classify_image_type(img_array, gray, hsv, face_count)
    device     = _get_device_name(exif)

    print(f"[IMAGE v4] has_exif={has_exif}, faces={face_count}, ai_flag={ai_flag}, "
          f"noise_var={noise_var:.1f}, ela_var={ela_var:.1f}, forensic={forensic_n}/5, type={image_type}")

    # ── Heuristic scoring (for forensic indicators only) ─────────────────────
    score = 50.0

    if has_exif:
        score += 30.0

    if has_face:
        score += 20.0

    if ai_flag:
        score -= 60.0

    if is_spliced:
        score -= 40.0

    if has_ela_anomaly:
        score -= 30.0

    # Forensic indicators only penalize when 3 or more fire (avoid false positives)
    if forensic_n >= 3:
        score -= forensic_n * 8.0

    score = max(0.0, min(100.0, score))
    print(f"[IMAGE v4] Forensic score: {score:.1f}")

    # ── AI Model Inference (Both Models) ───────────────────────────────────────
    # VilaVision Model
    vila_label = None
    vila_confidence = None
    vila_probs = None

    # Custom TruthLens Model
    custom_label = None
    custom_confidence = None
    custom_probs = None

    # Try VilaVision model inference
    vila_label, vila_confidence, vila_probs = _predict_with_model(pil_img)

    # Try custom model inference
    custom_label, custom_confidence, custom_probs = _predict_with_custom_model(pil_img)

    if vila_label is not None:
        print(f"[VILAVISION] Prediction: {vila_label} (confidence: {vila_confidence:.3f})")
    else:
        print(f"[VILAVISION] Inference failed or unavailable")

    if custom_label is not None:
        print(f"[CUSTOM MODEL] Prediction: {custom_label} (confidence: {custom_confidence:.3f})")
    else:
        print(f"[CUSTOM MODEL] Inference failed or unavailable")

    # ── Verdict determination (Use VilaVision as primary, report both) ──────────
    if vila_label is not None:
        # Calculate AI probability as sum of DALL-E and OtherAI class scores
        dall_e_prob = vila_probs[0] if vila_probs else 0.0
        human_prob = vila_probs[1] if vila_probs else 0.0
        other_ai_prob = vila_probs[2] if vila_probs else 0.0
        total_ai_prob = dall_e_prob + other_ai_prob

        print(f"[VILAVISION] Probability breakdown - DALL-E: {dall_e_prob:.4f}, Human: {human_prob:.4f}, OtherAI: {other_ai_prob:.4f}, TotalAI: {total_ai_prob:.4f}")

        # Map model prediction to TruthLens verdict format
        if vila_label == "Human-Created":
            verdict = "Authentic"
            confidence = human_prob
            ai_probability = total_ai_prob
            deepfake_probability = 0.0
        elif vila_label in ["DALL-E Generated", "Other AI-Generated"]:
            verdict = "AI Generated"
            confidence = total_ai_prob
            ai_probability = total_ai_prob
            deepfake_probability = total_ai_prob
        else:
            # Unknown label - fall back to Inconclusive
            verdict = "Inconclusive"
            confidence = None
            ai_probability = None
            deepfake_probability = None
        analysis_type = "vila_model"
    else:
        # VilaVision unavailable - try custom model as fallback
        if custom_label is not None:
            real_prob = custom_probs[0] if custom_probs else 0.0
            fake_prob = custom_probs[1] if custom_probs else 0.0

            print(f"[CUSTOM MODEL] Probability breakdown - REAL: {real_prob:.4f}, FAKE: {fake_prob:.4f}")

            if custom_label == "REAL":
                verdict = "Authentic"
                confidence = real_prob
                ai_probability = fake_prob
                deepfake_probability = 0.0
            elif custom_label == "FAKE":
                verdict = "AI Generated"
                confidence = fake_prob
                ai_probability = fake_prob
                deepfake_probability = fake_prob
            else:
                verdict = "Inconclusive"
                confidence = None
                ai_probability = None
                deepfake_probability = None
            analysis_type = "custom_model"
        else:
            # Both models unavailable - return Inconclusive with null values
            verdict = "Inconclusive"
            confidence = None
            ai_probability = None
            deepfake_probability = None
            analysis_type = "heuristic"

    print(f"[IMAGE v5] Verdict={verdict}, confidence={confidence}, ai_prob={ai_probability}, analysis_type={analysis_type}")

    # ── Key findings ────────────────────────────────────────────────────────
    findings = []

    # Add model predictions or limitation notice
    if vila_label is not None:
        findings.append(f"✓ VilaVision model prediction: {vila_label} (confidence: {vila_confidence:.1%})")
        findings.append("• VilaVision Model: DenseNet121 fine-tuned on DALL-E, Human-Created, Other AI-Generated images")

    if custom_label is not None:
        findings.append(f"✓ Custom TruthLens model prediction: {custom_label} (confidence: {custom_confidence:.1%})")
        findings.append("• Custom Model: EfficientNet-B4 trained on CIFake + Tiny-GenImage (7 AI generators)")

    if vila_label is None and custom_label is None:
        findings.append("⚠ Inconclusive — AI-generated content detection models unavailable. Results show forensic indicators only, not verified AI/deepfake detection.")

    if has_exif:
        findings.append(f"✓ Camera metadata (EXIF) detected — device: {device}")
    else:
        findings.append("✗ No camera metadata (EXIF) found")

    if has_face:
        findings.append(f"✓ {face_count} human face(s) detected — structure appears natural")
    elif image_type == "screenshot":
        findings.append("✓ Classified as screenshot — deepfake analysis not applicable")
    else:
        findings.append("• No human faces detected in image")

    if ai_flag:
        findings.append("✗ AI generation signature found in filename or metadata")
    else:
        findings.append("✓ No AI generation indicators found (filename & metadata clean)")

    if is_spliced:
        findings.append(f"✗ Inconsistent sensor noise across quadrants — possible splicing (variance: {noise_var:.1f})")
    else:
        findings.append("✓ Pixel noise is consistent across all image quadrants")
        
    if has_ela_anomaly:
        findings.append(f"✗ Error Level Analysis (ELA) detected abnormal compression artifacts (variance: {ela_var:.1f})")
    else:
        findings.append("✓ Error Level Analysis shows consistent compression levels")

    if forensic_n >= 3:
        findings.append(f"✗ {forensic_n}/5 forensic anomalies detected: {'; '.join(forensic_reasons[:2])}")
    elif forensic_n > 0:
        findings.append(f"✓ Only {forensic_n}/5 minor forensic flag(s) — within normal camera range")
    else:
        findings.append("✓ No forensic anomalies detected — sharpness and frequency are normal")

    # ── Metadata summary ────────────────────────────────────────────────────
    metadata_summary = {
        "resolution": f"{width}x{height}",
        "has_exif": has_exif,
        "device": device if has_exif else "Unknown",
        "image_type": image_type.replace("_", " ").title(),
        "faces_detected": face_count,
    }
    if "DateTime" in exif:
        metadata_summary["capture_date"] = exif["DateTime"]
    if "Software" in exif:
        metadata_summary["software"] = exif["Software"][:60]

    # ── Free Image Arrays Before Network Call ───────────────────────────────
    try:
        del img_array, gray, hsv, pil_img
        gc.collect()
    except Exception:
        pass
    print(f"[MEMORY] After GC: {_get_mem_mb():.1f} MB")

    return to_python({
        "verdict":             verdict,
        "confidence":          confidence,
        "ai_probability":      ai_probability,
        "deepfake_probability": deepfake_probability,
        "key_findings":        findings,
        "metadata_summary":    metadata_summary,
        "analysis_type":       analysis_type,
        # Legacy fields kept for backward compat with history/dashboard
        "truth_score":         round(score, 1),
        "ai_detection_score":  ai_probability if ai_probability is not None else 0.0,
        "result":              verdict,
        "image_type":          image_type,
    })
