# Deploying UniEval (Exact HTML/JS + Flask Portal)

UniEval is configured to run in **single-port production mode**: Flask + Waitress (`backend/app.py`) serves all 9 frontend pages (`frontend/`) and all `/api/*` endpoints from one origin and dynamically binds `HOST` and `PORT`.

- **Recommended Free Host (Full EasyOCR + Tesseract + ML Ensemble):** **Hugging Face Spaces (Docker)** — free tier provides 16 GB RAM, enough to load PyTorch, EasyOCR, OpenCV, and `backend/models/answer_scorer.pkl` (`87.17 MB`) together.
- **Alternative Hosts:** **Render** (`render.yaml` sets `UNIEVAL_DISABLE_EASYOCR=1` to fit 512 MB free RAM using Tesseract + PyMuPDF) or **Railway** (`Dockerfile` auto-detected).

---

## Step 1: Push This Project to GitHub

1. Initialize Git in the project folder and enable Git LFS (recommended because `backend/models/answer_scorer.pkl` is `87.17 MB`):
   ```powershell
   git init
   git lfs install
   git lfs track "*.pkl"
   git add .gitattributes .gitignore .dockerignore Dockerfile render.yaml DEPLOY.md backend/ frontend/
   git commit -m "Prepare UniEval for Docker cloud deployment"
   ```
2. Create a new repository on GitHub, then push:
   ```powershell
   git branch -M main
   git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_REPO>.git
   git push -u origin main
   ```

---

## Step 2A: Deploy on Hugging Face Spaces (Docker — Recommended)

1. Go to [huggingface.co/new-space](https://huggingface.co/new-space).
2. Choose **Space SDK: Docker** (Blank template), **CPU basic (16 GB RAM — Free)**.
3. Upload or connect your repository (make sure `Dockerfile`, `.dockerignore`, `backend/`, and `frontend/` are present).
4. Hugging Face Spaces routes traffic to port **`7860`**, which matches the `Dockerfile` default (`HOST=0.0.0.0`, `PORT=7860`).
5. Optional persistent database: In Space **Settings → Variables and secrets**, add `MONGODB_URI` pointing to a free MongoDB Atlas cluster; otherwise `mongomock` stores records in container memory/disk (`backend/mongodb_store.json`).

---

## Step 2B: Deploy on Render (Docker / `render.yaml`)

1. Sign in at [dashboard.render.com](https://dashboard.render.com).
2. Click **New + → Blueprint** (or **Web Service → Docker**) and connect your GitHub repository.
3. Render automatically reads `render.yaml` (free plan, health check `/api/health`, `UNIEVAL_DISABLE_EASYOCR=1` so Tesseract + PyMuPDF run comfortably within 512 MB RAM).
4. If you upgrade to a 2 GB+ Render plan and want EasyOCR enabled, remove `UNIEVAL_DISABLE_EASYOCR` in Environment Variables.

---

## Step 2C: Deploy on Railway

1. Sign in at [railway.app](https://railway.app) → **New Project → Deploy from GitHub repo**.
2. Railway automatically builds the root `Dockerfile` and injects `PORT` (handled by `backend/app.py`).
3. Generate a public domain under **Settings → Networking → Public Networking**.

---

## Local Single-Port Test (Before Pushing)

On Windows, you can still run `start_all.bat` (`:8080` + `:5000`), or test single-port production mode directly via:
```powershell
cd backend
python app.py
```
Then open `http://127.0.0.1:5000` in your browser.
