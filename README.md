# CogniTwin-Omega

CogniTwin-Omega is an advanced cyber-physical digital twin security intelligence architecture integrating spatio-temporal Graph Neural Networks (`GraphSAGE`, `GConvGRU`), Deep Autoencoders, Adaptive Context Mechanisms (`ACM`), Community of Interest (`COI`) clustering, a 6-vector MLP dynamic fusion engine, FastAPI scoring & SHAP explainability API, and a Next.js operational dashboard.

---

## 📁 Repository Structure

```
cognitwin-omega/
├── data_gen/          # Synthetic cyber-physical event stream & graph generator
├── models/            # GraphSAGE, GConvGRU, Autoencoder, ACM, COI Clustering
├── fusion/            # 6-vector dynamic gating & MLP fusion engine
├── api/               # FastAPI server serving real-time threat scores & SHAP attributions
├── dashboard/         # Next.js frontend operational dashboard (Vercel-deployable)
├── db/                # SQLAlchemy database schema & ORM models
├── scripts/           # Attack simulation vectors & end-to-end demo orchestrators
└── requirements.txt   # Pinned Virtualenv dependencies (Python 3.11 & PyTorch 2.x CPU)
```

---

## ⚙️ Environment Setup & Local Installation

Follow these exact steps to set up the virtual environment and install all dependencies:

### 1. Create and Activate Python Virtual Environment

```bash
# Navigate into project directory
cd cognitwin-omega

# Create virtual environment (Python 3.11 recommended)
python -m venv venv

# Activate Virtual Environment:
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# On Windows (Command Prompt):
.\venv\Scripts\activate.bat

# On Linux / macOS:
source venv/bin/activate
```

### 2. Upgrade Package Managers

```bash
python -m pip install --upgrade pip setuptools wheel
```

### 3. Install PyTorch (CPU Version)

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

### 4. Install Project Dependencies

```bash
pip install -r requirements.txt
```

---

## 🚀 Execution & Usage Guide

### A. Run FastAPI Threat Intelligence Backend
```bash
uvicorn api.main:app --reload --port 8000
```
- API Docs & Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

### B. Run Next.js Security Dashboard
```bash
cd dashboard
npm install
npm run dev
```
- Open `http://localhost:3000` in your browser.

### C. Run Cyber Attack Simulation
```bash
python -m scripts.attack_simulation
```

### D. Run End-to-End Orchestrator Demo
```bash
python -m scripts.demo_control
```
