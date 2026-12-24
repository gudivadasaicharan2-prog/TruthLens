import os
import numpy as np
from app.core.serializer import to_python, safe_float

def analyze_audio_heuristic(audio_path: str) -> dict:
    """
    Heuristic forensic audio analyzer (no pretrained AI model).

    This analyzer performs basic forensic checks using librosa:
    - Spectral analysis (centroids, flatness)
    - Pitch variance detection
    - Zero-crossing rate analysis
    - MFCC and RMS features

    LIMITATION: This is NOT a trained AI model for detecting audio deepfakes.
    Heuristic analysis cannot reliably verify whether audio is genuine or AI-generated.
    Results are forensic indicators only, not calibrated probabilities.
    """
    filename = os.path.basename(audio_path)
    
    try:
        import librosa
        y, sr = librosa.load(audio_path, sr=None, duration=30)
        duration = float(librosa.get_duration(y=y, sr=sr))

        # Forensic Features
        spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
        centroid_std = float(np.std(spectral_centroids))

        zcr = librosa.feature.zero_crossing_rate(y)[0]
        zcr_mean = float(np.mean(zcr))

        mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
        mfcc_std = float(np.std(mfccs))

        rms = librosa.feature.rms(y=y)[0]
        rms_std = float(np.std(rms))

        flatness = librosa.feature.spectral_flatness(y=y)[0]
        flatness_mean = float(np.mean(flatness))

        # ── Voice Clone Detection ──
        # Calculate pitch variance
        pitches, magnitudes = librosa.piptrack(y=y, sr=sr)
        pitch_vals = []
        for t in range(pitches.shape[1]):
            idx = magnitudes[:, t].argmax()
            pitch = pitches[idx, t]
            if pitch > 0:
                pitch_vals.append(float(pitch))
        pitch_std = float(np.std(pitch_vals)) if pitch_vals else 0.0

        # ── Spectrogram Analysis ──
        stft = np.abs(librosa.stft(y))
        hf_energy = float(np.sum(stft[int(stft.shape[0]*0.8):, :]))
        total_energy = float(np.sum(stft))
        hf_ratio = hf_energy / total_energy if total_energy > 0 else 0.0

        fake_score = 0.15

        # Voice cloning rules: stable pitch is unnatural
        if pitch_std < 18.0:
            fake_score += 0.25
        if centroid_std < 220:
            fake_score += 0.15
        if mfcc_std < 12:
            fake_score += 0.15
        if rms_std < 0.006:
            fake_score += 0.10
        if hf_ratio < 0.0001:
            fake_score += 0.15
        if flatness_mean > 0.15: # GAN artifact (excessive noise)
            fake_score += 0.20

        fake_score = min(fake_score, 0.95)

        is_synthetic = fake_score > 0.45

        # ── Verdict: Inconclusive for deepfake detection ─────────────────────
        # Since no pretrained deepfake model is available, we cannot reliably detect
        # audio deepfakes. Return honest limitation with forensic indicators preserved.
        metadata = {
            "duration": f"{duration:.2f}s",
            "sample_rate": f"{sr} Hz",
            "pitch_std": f"{pitch_std:.2f} Hz",
            "spectral_centroid_std": f"{centroid_std:.2f}",
            "zero_crossing_rate": f"{zcr_mean:.3f}",
            "spectral_flatness": f"{flatness_mean:.4f}",
            "high_frequency_ratio": f"{hf_ratio*100:.3f}%",
        }

        findings = [
            "⚠ Inconclusive — Audio deepfake detection model unavailable. Results show forensic indicators only, not verified deepfake detection.",
            f"✓ Audio metadata: {duration:.2f}s duration, {sr} Hz sample rate",
            f"{'✗' if pitch_std < 18.0 else '✓'} Pitch variation: {pitch_std:.2f} Hz "
            f"({'abnormally stable - possible voice cloning' if pitch_std < 18.0 else 'normal range'})",
            f"{'✗' if centroid_std < 220 else '✓'} Spectral centroid variance: {centroid_std:.2f} "
            f"({'low - synthetic' if centroid_std < 220 else 'normal'})",
            f"{'✗' if flatness_mean > 0.15 else '✓'} Spectral flatness: {flatness_mean:.4f} "
            f"({'high - GAN artifacts' if flatness_mean > 0.15 else 'normal'})",
            f"{'✗' if hf_ratio < 0.0001 else '✓'} High-frequency energy: {hf_ratio*100:.3f}% "
            f"({'truncated - TTS artifact' if hf_ratio < 0.0001 else 'normal'})",
        ]

        result = {
            "verdict": "Inconclusive",
            "confidence": None,
            "ai_probability": None,
            "deepfake_probability": None,
            "key_findings": findings,
            "metadata_summary": metadata,
            "analysis_type": "heuristic",
            # Legacy back-compat fields
            "truth_score": 0.0,
            "ai_detection_score": 0.0,
            "result": "Inconclusive",
        }

        return to_python(result)

    except ImportError:
        # Librosa not available - return honest limitation
        metadata = {
            "filename": filename,
            "librosa_available": False,
        }
        result = {
            "verdict": "Inconclusive",
            "confidence": None,
            "ai_probability": None,
            "deepfake_probability": None,
            "key_findings": [
                "⚠ Inconclusive — Audio deepfake detection model unavailable. Librosa library is missing, so advanced audio forensic checks cannot be performed.",
                "• Install librosa to enable spectral analysis, pitch variance detection, and other forensic indicators.",
            ],
            "metadata_summary": metadata,
            "analysis_type": "heuristic",
            # Legacy back-compat fields
            "truth_score": 0.0,
            "ai_detection_score": 0.0,
            "result": "Inconclusive",
        }
        return to_python(result)
    except Exception as e:
        print(f"Audio analysis error: {e}")
        metadata = {
            "filename": filename,
            "error": str(e),
        }
        return to_python({
            "verdict": "Analysis Failed",
            "confidence": 0.0,
            "ai_probability": 0.0,
            "deepfake_probability": 0.0,
            "key_findings": [f"✗ Audio analysis encountered an error: {str(e)}"],
            "metadata_summary": metadata,
            "analysis_type": "heuristic",
            # Legacy back-compat fields
            "truth_score": 0.0,
            "ai_detection_score": 0.0,
            "result": "Analysis Failed",
        })

def analyze_audio(audio_path: str) -> dict:
    return analyze_audio_heuristic(audio_path)
