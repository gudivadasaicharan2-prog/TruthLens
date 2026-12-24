# TruthLens - AI-Powered Deepfake Detection System

A full-stack web application for detecting AI-generated and manipulated media content using advanced computer vision and forensic analysis.

## Tech Stack

### Frontend
- React.js 18
- Tailwind CSS
- Framer Motion (animations)
- Recharts (data visualization)
- Lucide React (icons)
- React Router (routing)
- Axios (API client)

### Backend
- FastAPI (Python 3.11+)
- SQLAlchemy (ORM)
- PostgreSQL (database)
- JWT Authentication
- Pydantic (data validation)
- PyTorch (AI model inference)
- OpenCV (computer vision)
- librosa (audio analysis)

## Project Structure

```
truthlens/
├── frontend/
│   ├── src/
│   │   ├── components/      # Reusable UI components
│   │   ├── pages/           # Page components (Landing, Detect, Dashboard, etc.)
│   │   ├── services/        # API service layer
│   │   ├── context/         # React Context (Auth, Theme)
│   │   ├── App.jsx          # Main app with routing
│   │   └── main.jsx         # Entry point
│   ├── package.json
│   └── tailwind.config.js
│
├── backend/
│   ├── app/
│   │   ├── api/v1/          # API endpoints (image, video, audio, auth, dashboard, users)
│   │   ├── models/          # Database models (User, MediaAnalysis)
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # ML services (image_deepfake, video_deepfake, audio_deepfake)
│   │   ├── training/        # Model architectures (TruthLensModel)
│   │   ├── core/            # Config, security, database
│   │   └── main.py          # FastAPI app
│   ├── models/              # Model checkpoints (densenet_finetuned_dense.pth)
│   ├── requirements.txt     # GPU dependencies (local development)
│   ├── requirements-render.txt  # CPU-only dependencies (Render deployment)
│   ├── Procfile             # Render deployment config
│   ├── runtime.txt          # Python version specification
│   └── .env.example
│
└── docker-compose.yml
```

## Features

- **Image Deepfake Detection**: AI-powered detection using VilaVision DenseNet121 model trained on DALL-E, Human-Created, and Other AI-Generated images
- **Video Analysis**: Heuristic frame-by-frame analysis including face detection, lip-sync analysis, frame duplication detection, and forensic scoring
- **Audio Analysis**: Spectral analysis using librosa to detect synthetic voice patterns and audio anomalies
- **User Authentication**: JWT-based user registration and login
- **User Dashboard**: View analysis statistics, history, and personal detection results
- **User Profiles**: Track personal analysis history and statistics

## Detection Capabilities

### Image Detection (VilaVision Model)
- **Model**: DenseNet121 fine-tuned on AI-generated image dataset
- **Classes**: DALL-E Generated, Human-Created, Other AI-Generated
- **Features**:
  - EXIF metadata extraction
  - Face detection
  - AI keyword scanning
  - Noise variance analysis (splicing detection)
  - Error Level Analysis (ELA)
  - Forensic indicators (sharpness, noise, edges, color spectrum, frequency)
- **Verdicts**: Authentic, AI Generated, Inconclusive
- **Confidence**: Model probability score

### Video Detection (Heuristic Analysis)
- **Features**:
  - Frame extraction every 2 seconds
  - Face detection with OpenCV Haar cascade
  - Lip-sync movement analysis
  - Frame duplication detection
  - Forensic scoring (sharpness, noise, edges)
- **Verdict**: Inconclusive (heuristic-only, no pretrained model)
- **Note**: Honest limitation reporting - always returns Inconclusive with forensic indicators

### Audio Detection (Heuristic Analysis)
- **Features**:
  - Spectral analysis
  - Pitch analysis
  - Zero-crossing rate
  - MFCC extraction
  - RMS energy
  - Spectral flatness
- **Verdict**: Inconclusive (heuristic-only, no pretrained model)
- **Note**: Honest limitation reporting - always returns Inconclusive with forensic indicators

## Setup Instructions

### Prerequisites
- Node.js 18+
- Python 3.11+
- PostgreSQL 15+ (or SQLite for local development)
- npm
- pip

### Backend Setup (Local Development)

1. Navigate to the backend directory:
```bash
cd truthlens/backend
```

2. Create a virtual environment:
```bash
python -m venv venv
```

3. Activate the virtual environment:
```bash
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Create a `.env` file:
```bash
cp .env.example .env
```

6. Update the `.env` file with your configuration:
```
DATABASE_URL=postgresql://postgres:password@localhost:5432/truthlens
SECRET_KEY=your-secret-key-here
ACCESS_TOKEN_EXPIRE_MINUTES=60
UPLOAD_DIR=./uploads
ALLOWED_ORIGINS=http://localhost:3000
```

7. Create the uploads directory:
```bash
mkdir uploads
mkdir uploads/images
mkdir uploads/videos
mkdir uploads/audio
mkdir uploads/frames
```

8. Start the backend server:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The backend API will be available at `http://localhost:8000`

### Backend Setup (Render Deployment)

1. Use `requirements-render.txt` for CPU-only PyTorch dependencies
2. Configure environment variables in Render dashboard
3. The `Procfile` specifies the startup command with single worker for memory constraints
4. Python version: 3.11.11 (specified in `runtime.txt`)

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd truthlens/frontend
```

2. Install dependencies:
```bash
npm install
```

3. Create `.env` file:
```bash
cp .env.example .env
```

4. Update `.env` with API URL:
```
VITE_API_URL=http://localhost:8000
```

5. Start the development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

### Using Docker Compose (Recommended for Local Development)

1. Ensure Docker and Docker Compose are installed

2. Start all services:
```bash
cd truthlens
docker-compose up --build
```

This will start:
- PostgreSQL on port 5432
- Backend API on port 8000
- Frontend on port 3000

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register a new user
- `POST /api/v1/auth/login` - Login user
- `GET /api/v1/auth/me` - Get current user

### Media Analysis
- `POST /api/v1/image/analyze` - Analyze image for AI generation (VilaVision model)
- `POST /api/v1/video/analyze` - Analyze video for manipulation (heuristic)
- `POST /api/v1/audio/analyze` - Analyze audio for synthetic patterns (heuristic)

### Dashboard
- `GET /api/v1/dashboard/stats` - Get dashboard statistics
- `GET /api/v1/dashboard/daily` - Get daily detection data
- `GET /api/v1/dashboard/breakdown` - Get content type breakdown

### User
- `GET /api/v1/users/history` - Get user analysis history
- `GET /api/v1/users/profile` - Get user profile
- `GET /api/v1/users/stats` - Get user statistics

### Health
- `GET /health` - Health check endpoint

## Design System

### Colors
- Background: Deep Navy (#0B1120)
- Accent: Cyan (#00D4FF)
- Text Primary: White (#F0F4FF)
- Text Secondary: Gray (#A0AEC0)
- Danger: Red (#FF4757)
- Success: Green (#2ED573)
- Warning: Amber (#FFA502)

### Typography
- Headings: Space Grotesk
- Body: DM Sans

### Styling
- Glassmorphism cards with backdrop blur
- Hex grid background pattern
- Framer Motion animations
- Responsive design (mobile + desktop)
- Dark/light theme toggle

## ML Services

### Image Detection (`app/services/image_deepfake.py`)
- **Primary Model**: VilaVision DenseNet121 (28.4 MB checkpoint)
- **Checkpoint**: `models/densenet_finetuned_dense.pth`
- **Architecture**: DenseNet121 with 3-class output
- **Preprocessing**: 224x224 RGB, ImageNet normalization
- **Fallback**: Custom TruthLens EfficientNet-B2 model (if available)

### Video Detection (`app/services/video_deepfake.py`)
- **Approach**: Heuristic analysis (no pretrained model)
- **Techniques**: Frame extraction, face detection, lip-sync analysis, forensic scoring
- **Limitation**: Always returns "Inconclusive" with forensic indicators

### Audio Detection (`app/services/audio_deepfake.py`)
- **Approach**: Heuristic analysis (no pretrained model)
- **Techniques**: Spectral analysis, pitch, MFCC, RMS, spectral flatness
- **Limitation**: Always returns "Inconclusive" with forensic indicators

### Model Training (`app/training/models.py`)
- **Architectures**: EfficientNet-B4, EfficientNet-B2, ConvNeXt-Tiny, ResNet50
- **Purpose**: Custom model training for future enhancements
- **Checkpoint Support**: Custom classifier head for loading trained models

## Database Schema

### Users Table
- user_id (UUID, PK)
- name (String)
- email (String, Unique)
- password_hash (String)
- role (Enum: general/journalist/student/government)
- is_admin (Boolean)
- created_at (Timestamp)

### Media Analyses Table
- media_id (UUID, PK)
- user_id (UUID, FK)
- file_type (Enum: image/video/audio)
- file_path (String)
- result (String)
- confidence (Float)
- analysis_metadata (JSONB)
- created_at (Timestamp)

## Development

### Running Backend Import Tests
```bash
cd backend
python test_imports.py
```

### Running Image Detection Tests
```bash
cd backend
python test_image_detection.py
```

### Building Frontend for Production
```bash
cd frontend
npm run build
```

### Building Backend for Production
```bash
cd backend
# Use gunicorn or similar WSGI server
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

## Deployment

### Render (Backend)
- Use `requirements-render.txt` for CPU-only dependencies
- Configure `DATABASE_URL`, `SECRET_KEY`, `ALLOWED_ORIGINS` environment variables
- Single worker configuration in Procfile for memory constraints
- Python 3.11.11

### Vercel (Frontend)
- Set `VITE_API_URL` environment variable to deployed backend URL
- Automatic deployment from Git push

## License

This project is for educational purposes.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
