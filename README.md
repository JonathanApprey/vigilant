# Vigilant 👁️

**Real-Time Open-Vocabulary Visual Inspection Platform**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0+-ee4c2c.svg)](https://pytorch.org/)
[![Next.js 14](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> An end-to-end AI-powered visual inspection platform that uses Vision Language Models (VLMs) for zero-shot defect detection. **No retraining required** — simply describe what to look for in natural language.

![Architecture Overview](docs/architecture.png)

---

## 🎯 Portfolio Highlights

This project demonstrates expertise in the following areas, directly aligned with modern Deep Learning Software Engineer roles:

| Skill Area | Implementation |
|------------|----------------|
| **Vision Language Models** | OWL-ViT for open-vocabulary detection (HuggingFace Transformers) |
| **Real-Time Video Processing** | Async stream handling with OpenCV + WebSocket distribution |
| **Microservices Architecture** | ML Engine, Backend (FastAPI), Frontend (Next.js), Redis |
| **Production Engineering** | Docker Compose, model caching, graceful degradation (CPU fallback) |
| **Modern Frontend** | React 18, TypeScript, TailwindCSS, Glassmorphism UI |

---

## 🏗️ Architecture

```
                    ┌─────────────────────────────────────────────────────────┐
                    │                    VIGILANT PLATFORM                    │
                    └─────────────────────────────────────────────────────────┘
                                              │
          ┌───────────────────────────────────┼───────────────────────────────┐
          │                                   │                               │
          ▼                                   ▼                               ▼
   ┌─────────────┐                    ┌─────────────┐                ┌─────────────┐
   │   Frontend  │◄──── WebSocket ────│   Backend   │──── HTTP ─────►│  ML Engine  │
   │  (Next.js)  │                    │  (FastAPI)  │                │  (PyTorch)  │
   └─────────────┘                    └──────┬──────┘                └─────────────┘
                                             │                              │
                                             ▼                              ▼
                                      ┌─────────────┐              ┌─────────────┐
                                      │    Redis    │              │   OWL-ViT   │
                                      │  (Storage)  │              │    Model    │
                                      └─────────────┘              └─────────────┘
```

### Services

| Service | Technology | Purpose |
|---------|------------|---------|
| **ML Engine** | PyTorch, Transformers | Runs OWL-ViT inference for zero-shot detection |
| **Backend** | FastAPI, Redis | Orchestrates streams, stores configs, broadcasts results |
| **Frontend** | Next.js 14, TailwindCSS | Real-time dashboard with video playback & bounding boxes |
| **Redis** | Redis 7 | Stores inspection configs and alert history |

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- (Optional) NVIDIA GPU with CUDA for faster inference

### Run with Docker

```bash
# Clone the repository
git clone https://github.com/JonathanApprey/vigilant.git
cd vigilant

# Start all services (CPU mode)
docker-compose --profile cpu up --build

# OR with GPU support
docker-compose --profile gpu up --build
```

### Access the Dashboard

Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## 💡 Key Features

### 1. Open-Vocabulary Detection
Unlike traditional CV systems that require training for each defect type, Vigilant uses **OWL-ViT** to detect objects based on natural language descriptions:

```
"damaged screw" | "bent connector" | "missing label" | "rust spot"
```

### 2. Real-Time Video Streams
- Support for RTSP, webcam, and video file inputs
- Low-latency WebSocket streaming to frontend
- Mock stream mode for demos without hardware

### 3. Configurable Inspection Rules
- Per-stream detection prompts
- Adjustable confidence thresholds
- Configurable detection intervals

### 4. Alert Management
- Real-time alert notifications via WebSocket
- Persistent alert history in Redis
- Filterable by stream and time

---

## 📁 Project Structure

```
vigilant/
├── ml_engine/                # VLM Inference Service
│   ├── detector.py           # OpenVocabularyDetector class
│   ├── service.py            # FastAPI wrapper
│   ├── test_detector.py      # Unit tests
│   └── Dockerfile
│
├── backend/                  # Orchestration Service
│   ├── main.py               # FastAPI entry point
│   ├── config.py             # Settings management
│   ├── services/
│   │   ├── stream_manager.py # Video stream handling
│   │   ├── redis_client.py   # Redis operations
│   │   └── ml_client.py      # ML Engine HTTP client
│   └── routers/
│       ├── streams.py        # Stream CRUD + WebSocket
│       ├── inspections.py    # Config management
│       └── alerts.py         # Alert WebSocket
│
├── frontend/                 # Dashboard UI
│   ├── app/
│   │   ├── page.tsx          # Main dashboard
│   │   └── layout.tsx        # App layout
│   ├── components/
│   │   ├── VideoPlayer.tsx   # Canvas + detections overlay
│   │   ├── ConfigPanel.tsx   # Prompt configuration
│   │   ├── AlertLog.tsx      # Real-time alerts
│   │   └── ...
│   └── lib/
│       └── useApi.ts         # API hook
│
└── docker-compose.yml
```

---

## 🔬 Technical Deep Dive

### Vision Language Model (OWL-ViT)

The ML Engine uses Google's [OWL-ViT](https://huggingface.co/google/owlvit-base-patch32) model:

```python
from transformers import OwlViTProcessor, OwlViTForObjectDetection

# Zero-shot detection with text queries
processor = OwlViTProcessor.from_pretrained("google/owlvit-base-patch32")
model = OwlViTForObjectDetection.from_pretrained("google/owlvit-base-patch32")

# Predict: no training needed!
results = model.predict(image, ["defect", "scratch", "missing part"])
```

### Model Caching Strategy
- Model weights are loaded once at service startup
- Cached in Docker volume (`model_cache:/root/.cache/huggingface`)
- Singleton pattern prevents redundant model loading

### CPU Fallback
When GPU is unavailable:
1. Automatically detects lack of CUDA
2. Falls back to CPU inference with lower FPS target
3. Uses smaller batch sizes to manage memory

---

## 📊 API Reference

### ML Engine (Port 8001)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/predict` | POST | Run detection on uploaded image |
| `/health` | GET | Service health check |
| `/info` | GET | Model and device information |

### Backend (Port 8000)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/streams/` | GET/POST | List/create streams |
| `/api/streams/{id}/ws` | WS | Live video stream |
| `/api/inspect/config` | GET/POST | Inspection configuration |
| `/api/alerts/` | GET | Alert history |
| `/api/alerts/ws` | WS | Real-time alert notifications |

---

## 🧪 Testing

```bash
# Run ML Engine tests
cd ml_engine
pip install -r requirements.txt
pytest test_detector.py -v
```

---

## 🎨 UI Design

The frontend features a modern **dark theme** with:
- **Glassmorphism** effects (backdrop blur, translucent panels)
- **Lucide icons** for consistent iconography
- **Real-time updates** via WebSocket subscriptions
- **Responsive grid** layout for multiple streams

---

## 🔮 Future Enhancements

- [ ] **Segment Anything (SAM)** integration for pixel-level masks
- [ ] **GroundingDINO** as alternative VLM backbone
- [ ] **ONNX export** for optimized edge deployment
- [ ] **Prometheus metrics** for monitoring inference latency
- [ ] **Multi-model ensemble** for higher accuracy

---

## 📄 License

MIT License - See [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- [OWL-ViT](https://huggingface.co/google/owlvit-base-patch32) by Google Research
- [FastAPI](https://fastapi.tiangolo.com/) for the excellent Python web framework
- [Next.js](https://nextjs.org/) for the React framework
- [TailwindCSS](https://tailwindcss.com/) for utility-first CSS

---

*Built as a portfolio project demonstrating end-to-end deep learning engineering skills.*
