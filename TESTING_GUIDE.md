# TruthLens Testing Guide
## Manual Testing Instructions

**Date:** December 23, 2026
**Status:** Ready for Testing

---

## Pre-Test Checklist

### Server Status
- ✅ Backend: Running at http://localhost:8000
- ✅ Frontend: Running at http://localhost:3000
- ✅ VilaVision model loads successfully
- ✅ All API routes registered

### Before Testing
1. Open browser to http://localhost:3000
2. Open browser DevTools (F12) to Console tab
3. Open backend terminal to view debug logs
4. Ensure you have test files ready (images, videos, audio)

---

## Test Cases

### IMAGE VERIFICATION TESTS

#### Test 1: Real Photo (Human-Created)
**Input:** Upload a real photo (e.g., portrait of a person)

**Expected Results:**
- Verdict: Authentic
- Confidence: > 60%
- AI Probability: < 40%
- Analysis Type: vila_model
- Evidence: VilaVision model prediction, forensic analysis, EXIF metadata
- Key Findings: Camera metadata detected, faces detected, no AI generation indicators

**Steps:**
1. Navigate to Detect page
2. Click "Image" tab
3. Upload a real photo
4. Click "Analyze Image"
5. Wait for analysis
6. Check results

**Backend Logs to Verify:**
```
[IMAGE v5] Analyzing: filename.jpg
[MEMORY] Before analysis: XX.X MB
[IMAGE v5] has_exif=True, faces=X, ai_flag=False, ...
[VILAVISION] Prediction: Human-Created (confidence: 0.XXXX)
[IMAGE v5] Verdict=Authentic, confidence=X.XXXX, ai_prob=X.XXXX, analysis_type=vila_model
```

---

#### Test 2: AI-Generated Image (DALL-E)
**Input:** Upload a DALL-E generated image

**Expected Results:**
- Verdict: AI Generated
- Confidence: > 60%
- AI Probability: > 60%
- Analysis Type: vila_model
- Evidence: VilaVision model prediction, forensic analysis
- Key Findings: AI generation signature detected, VilaVision model prediction

**Steps:**
1. Clear previous result
2. Upload DALL-E generated image
3. Click "Analyze Image"
4. Wait for analysis
5. Check results

**Backend Logs to Verify:**
```
[VILAVISION] Prediction: DALL-E Generated (confidence: 0.XXXX)
[IMAGE v5] Verdict=AI Generated, confidence=X.XXXX, ai_prob=X.XXXX, analysis_type=vila_model
```

---

#### Test 3: AI-Generated Image (Other AI)
**Input:** Upload an AI-generated image from other sources (Midjourney, Stable Diffusion, etc.)

**Expected Results:**
- Verdict: AI Generated
- Confidence: > 50%
- AI Probability: > 50%
- Analysis Type: vila_model
- Evidence: VilaVision model prediction, forensic analysis
- Key Findings: AI generation signature detected in filename/metadata

**Steps:**
1. Clear previous result
2. Upload AI-generated image
3. Click "Analyze Image"
4. Wait for analysis
5. Check results

---

#### Test 4: Edited Photo
**Input:** Upload an edited photo (e.g., with filters or modifications)

**Expected Results:**
- Verdict: Authentic or AI Generated (depending on model prediction)
- Confidence: Variable
- AI Probability: Variable
- Evidence: Forensic anomalies (ELA, noise variance, edge density)
- Key Findings: ELA anomalies detected, inconsistent sensor noise, etc.

**Steps:**
1. Clear previous result
2. Upload edited photo
3. Click "Analyze Image"
4. Wait for analysis
5. Check results

---

### VIDEO VERIFICATION TESTS

#### Test 1: Normal Video
**Input:** Upload a real video (e.g., recording of a person speaking)

**Expected Results:**
- Verdict: Inconclusive
- Confidence: None
- AI Probability: None
- Analysis Type: heuristic
- Evidence: Frame consistency, face detection, forensic scoring
- Key Findings: X face(s) detected, forensic indicators, analysis limited to heuristics

**Steps:**
1. Navigate to Detect page
2. Click "Video" tab
3. Upload a real video
4. Click "Analyze Video"
5. Wait for analysis (may take longer)
6. Check results

**Backend Logs to Verify:**
```
[VIDEO] Analyzing: filename.mp4
[VIDEO] Extracting frames every 2 seconds...
[VIDEO] Detected X face(s) in frame Y
[VIDEO] Lip-sync movement detected
[VIDEO] Forensic score: XX.X
```

**Note:** Video detection is heuristic-only and always returns "Inconclusive" with forensic indicators.

---

#### Test 2: Manipulated Video
**Input:** Upload a manipulated video (if available)

**Expected Results:**
- Verdict: Inconclusive
- Confidence: None
- AI Probability: None
- Analysis Type: heuristic
- Evidence: Frame inconsistencies, forensic anomalies
- Key Findings: Frame duplication detected, lip-sync anomalies, forensic indicators

**Steps:**
1. Clear previous result
2. Upload manipulated video
3. Click "Analyze Video"
4. Wait for analysis
5. Check results

---

### AUDIO VERIFICATION TESTS

#### Test 1: Real Speech
**Input:** Upload real speech recording

**Expected Results:**
- Verdict: Inconclusive
- Confidence: None
- AI Probability: None
- Analysis Type: heuristic
- Evidence: Spectral analysis, voice patterns
- Key Findings: Spectral analysis results, forensic indicators

**Steps:**
1. Navigate to Detect page
2. Click "Audio" tab
3. Upload real speech
4. Click "Analyze Audio"
5. Wait for analysis
6. Check results

**Backend Logs to Verify:**
```
[AUDIO] Analyzing: filename.mp3
[AUDIO] Spectral analysis complete
[AUDIO] Pitch analysis complete
[AUDIO] MFCC extraction complete
[AUDIO] Forensic score: XX.X
```

**Note:** Audio detection is heuristic-only and always returns "Inconclusive" with forensic indicators.

---

#### Test 2: Synthetic Speech
**Input:** Upload AI-generated speech (if available)

**Expected Results:**
- Verdict: Inconclusive
- Confidence: None
- AI Probability: None
- Analysis Type: heuristic
- Evidence: Spectral anomalies, synthetic voice indicators
- Key Findings: Abnormal spectral patterns, forensic indicators

**Steps:**
1. Clear previous result
2. Upload synthetic speech
3. Click "Analyze Audio"
4. Wait for analysis
5. Check results

---

## Success Criteria

### All Tests Should:
- ✅ Not display "Unknown" verdict (except for model loading failures)
- ✅ Not display "Backend not running" error
- ✅ Display a meaningful verdict (Authentic, AI Generated, or Inconclusive)
- ✅ Display confidence value for image analysis
- ✅ Display AI probability for image analysis
- ✅ Display key findings with forensic indicators
- ✅ Display analysis type (vila_model, custom_model, or heuristic)
- ✅ Backend logs should show debug information

### Known Limitations:
- ⚠️ Video detection is heuristic-only (no pretrained model) - always returns Inconclusive
- ⚠️ Audio detection is heuristic-only (no pretrained model) - always returns Inconclusive
- ⚠️ Image detection requires VilaVision model checkpoint (28.4 MB)
- ⚠️ Custom TruthLens model requires best_model.pth (optional fallback)

---

## Troubleshooting

### If Verdict is "Inconclusive" for Images:
1. Check if VilaVision model loaded successfully in backend logs
2. Verify `backend/models/densenet_finetuned_dense.pth` exists
3. Check for model loading errors in backend logs
4. Verify PyTorch and torchvision are installed correctly

### If Verdict is "Inconclusive" for Video/Audio:
1. This is expected behavior - these use heuristic analysis only
2. Check that forensic indicators are still displayed
3. Verify analysis_type is "heuristic" in results

### If "Backend not running":
1. Check if backend server is running on port 8000
2. Check browser console for network errors
3. Check backend logs for startup errors

### If Model Fails to Load:
1. Verify PyTorch version compatibility
2. Check checkpoint file integrity
3. Verify sufficient memory for model loading
4. Check for CUDA/GPU availability (if using GPU)

---

## Test Results Template

Copy and fill this out for each test:

```
Test: [Test Name]
Input: [What was tested]
Expected Verdict: [Expected]
Actual Verdict: [Actual]
Expected Confidence: [Expected]
Actual Confidence: [Actual]
Expected AI Probability: [Expected]
Actual AI Probability: [Actual]
Analysis Type: [vila_model/custom_model/heuristic]
Key Findings: [List]
Status: [PASS/FAIL]
Notes: [Any observations]
```

---

**Testing Status:** Ready to begin
**Backend:** Running at http://localhost:8000
**Frontend:** Running at http://localhost:3000
