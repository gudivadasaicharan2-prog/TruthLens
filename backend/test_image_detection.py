#!/usr/bin/env python3
"""
TruthLens Image Detection Audit Script
Tests 15 labelled images (5 real, 5 Gemini-generated, 5 DALL-E-generated)
using the production VilaVision model.
"""

import sys
import os
from pathlib import Path
import torch
import torch.nn as nn
from torchvision import transforms
from PIL import Image as PILImage
import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, classification_report

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

# Import production service
from app.services.image_deepfake import (
    _MODEL_CHECKPOINT_PATH,
    _CLASS_LABELS,
    _MODEL_TRANSFORM,
    _load_model,
    _predict_with_model
)

# Test image paths
REAL_DIR = backend_dir / "fine_tune_dataset" / "real"
GEMINI_DIR = backend_dir / "fine_tune_dataset" / "ai" / "gemini"
DALLE_DIR = backend_dir / "fine_tune_dataset" / "ai" / "dalle"

# Select 5 images from each category
REAL_IMAGES = sorted(list(REAL_DIR.glob("real_*.jpg")))[:5]
GEMINI_IMAGES = sorted(list(GEMINI_DIR.glob("gemini_*.jpg")))[:5]
DALLE_IMAGES = sorted(list(DALLE_DIR.glob("dalle_*.jpg")))[:5]

# Map directory to true label
TRUE_LABELS = {
    "real": "Human-Created",
    "gemini": "Other AI-Generated",
    "dalle": "DALL-E Generated"
}

def load_image(image_path):
    """Load image as PIL Image for production model."""
    return PILImage.open(image_path).convert("RGB")

def get_verdict_from_prediction(predicted_label, confidence, probabilities):
    """Map VilaVision prediction to TruthLens verdict format."""
    # Calculate AI probability as sum of DALL-E and OtherAI class scores
    dall_e_prob = probabilities[0]  # DALL-E Generated
    human_prob = probabilities[1]   # Human-Created
    other_ai_prob = probabilities[2]  # Other AI-Generated
    total_ai_prob = dall_e_prob + other_ai_prob
    # Map model prediction to TruthLens verdict format
    if predicted_label == "Human-Created":
        verdict = "Authentic"
        ai_probability = total_ai_prob
    elif predicted_label in ["DALL-E Generated", "Other AI-Generated"]:
        verdict = "AI Generated"
        ai_probability = total_ai_prob
    else:
        verdict = "Inconclusive"
        ai_probability = None
    return {
        "verdict": verdict,
        "ai_probability": ai_probability
    }

def test_image(image_path, true_label):
    """Test a single image and return results."""
    try:
        # Load image
        pil_img = load_image(image_path)

        # Predict using production model (it handles preprocessing internally)
        predicted_label, confidence, probabilities = _predict_with_model(pil_img)

        if predicted_label is None:
            print(f"Error processing {image_path.name}: Model prediction failed")
            return None

        # Get verdict
        verdict_info = get_verdict_from_prediction(predicted_label, confidence, probabilities)

        return {
            "image": image_path.name,
            "true_label": true_label,
            "predicted_label": predicted_label,
            "confidence": confidence,
            "probabilities": probabilities,
            "verdict": verdict_info["verdict"],
            "ai_probability": verdict_info["ai_probability"]
        }
    except Exception as e:
        print(f"Error processing {image_path.name}: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    print("=" * 80)
    print("TruthLens Image Detection Audit")
    print("=" * 80)
    print()
    # Verify model configuration
    print("1. VilaVision Model Configuration")
    print("-" * 80)
    print(f"Checkpoint Path: {_MODEL_CHECKPOINT_PATH}")
    print(f"Class Labels: {_CLASS_LABELS}")
    print(f"Preprocessing: Resize(224, 224) -> ToTensor -> Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])")
    print()
    # Prepare test cases
    test_cases = []
    for img in REAL_IMAGES:
        test_cases.append((img, TRUE_LABELS["real"]))
    for img in GEMINI_IMAGES:
        test_cases.append((img, TRUE_LABELS["gemini"]))
    for img in DALLE_IMAGES:
        test_cases.append((img, TRUE_LABELS["dalle"]))
    print(f"Testing {len(test_cases)} images (5 real, 5 Gemini, 5 DALL-E)")
    print()
    # Run inference
    results = []
    print("2. Inference Results")
    print("-" * 80)
    print(f"{'Image':<30} {'True Label':<20} {'Predicted':<20} {'Conf':<10} {'Verdict'}")
    print("-" * 80)
    for img_path, true_label in test_cases:
        result = test_image(img_path, true_label)
        if result:
            results.append(result)
            print(f"{result['image']:<30} {result['true_label']:<20} {result['predicted_label']:<20} {result['confidence']:.4f}   {result['verdict']}")
    print()

    # Calculate metrics
    print("3. Metrics and Confusion Matrix")
    print("-" * 80)
    y_true = [r["true_label"] for r in results]
    y_pred = [r["predicted_label"] for r in results]

    # Map to binary (Human vs AI) for binary metrics
    y_true_binary = ["Human" if label == "Human-Created" else "AI" for label in y_true]
    y_pred_binary = ["Human" if label == "Human-Created" else "AI" for label in y_pred]

    accuracy = accuracy_score(y_true, y_pred)
    precision = precision_score(y_true, y_pred, average='weighted', zero_division=0)
    recall = recall_score(y_true, y_pred, average='weighted', zero_division=0)
    f1 = f1_score(y_true, y_pred, average='weighted', zero_division=0)

    # Binary metrics (Human vs AI)
    binary_accuracy = accuracy_score(y_true_binary, y_pred_binary)
    binary_precision = precision_score(y_true_binary, y_pred_binary, pos_label="AI", zero_division=0)
    binary_recall = recall_score(y_true_binary, y_pred_binary, pos_label="AI", zero_division=0)
    binary_f1 = f1_score(y_true_binary, y_pred_binary, pos_label="AI", zero_division=0)

    print(f"Multi-class Accuracy:  {accuracy:.4f}")
    print(f"Multi-class Precision: {precision:.4f}")
    print(f"Multi-class Recall:    {recall:.4f}")
    print(f"Multi-class F1:        {f1:.4f}")
    print()
    print(f"Binary (Human vs AI):")
    print(f"  Accuracy:  {binary_accuracy:.4f}")
    print(f"  Precision: {binary_precision:.4f}")
    print(f"  Recall:    {binary_recall:.4f}")
    print(f"  F1:        {binary_f1:.4f}")
    print()
    # Confusion matrix
    labels = sorted(list(set(y_true)))
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    print("Confusion Matrix:")
    print("                 Predicted")
    print("Actual        " + " ".join([f"{l:<15}" for l in labels]))
    for i, label in enumerate(labels):
        print(f"{label:<15} " + " ".join([f"{cm[i][j]:<15}" for j in range(len(labels))]))
    print()

    # Detailed classification report
    print("Classification Report:")
    print(classification_report(y_true, y_pred, labels=labels, zero_division=0))
    print()
    # Identify false positives and false negatives
    print("4. Error Analysis")
    print("-" * 80)
    false_positives = []
    false_negatives = []

    for r in results:
        if r["true_label"] == "Human-Created" and r["predicted_label"] != "Human-Created":
            false_positives.append(r)
        elif r["true_label"] != "Human-Created" and r["predicted_label"] == "Human-Created":
            false_negatives.append(r)

    print(f"False Positives (Real predicted as AI): {len(false_positives)}")
    for fp in false_positives:
        print(f"  - {fp['image']}: True={fp['true_label']}, Pred={fp['predicted_label']}, Conf={fp['confidence']:.4f}")
    print()
    print(f"False Negatives (AI predicted as Real): {len(false_negatives)}")
    for fn in false_negatives:
        print(f"  - {fn['image']}: True={fn['true_label']}, Pred={fn['predicted_label']}, Conf={fn['confidence']:.4f}")
    print()
    # Summary
    print("5. Summary")
    print("-" * 80)
    print(f"Total images tested: {len(results)}")
    print(f"Correct predictions: {sum(1 for r in results if r['true_label'] == r['predicted_label'])}")
    print(f"Incorrect predictions: {sum(1 for r in results if r['true_label'] != r['predicted_label'])}")
    print(f"Overall accuracy: {accuracy:.2%}")
    print()
    # Frontend verification note
    print("6. Frontend Verification")
    print("-" * 80)
    print("Frontend should display:")
    print("  - Verdict: 'Likely Authentic' for Human-Created")
    print("  - Verdict: 'Likely Manipulated' for AI-generated")
    print("  - Confidence: Model confidence value")
    print("  - AI Probability: Sum of DALL-E + Other AI probabilities")
    print("  - Key findings based on forensic analysis")
    print()
    print("To verify frontend:")
    print("  1. Upload one of the test images via the UI")
    print("  2. Check that the displayed verdict matches the predicted label")
    print("  3. Check that confidence matches the reported value")
    print("  4. Check that AI probability is calculated correctly")
    print()

if __name__ == "__main__":
    main()
