FROM python:3.11-slim-bookworm

# System dependencies for Tesseract OCR, OpenCV, and PDF rendering
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-eng \
    libgl1 \
    libglib2.0-0 \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies first for better Docker layer caching
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r backend/requirements.txt

# Pre-download NLTK corpora so container startup is fast and offline-ready
RUN python -c "import nltk; [nltk.download(r, quiet=True) for r in ['punkt','punkt_tab','stopwords','wordnet','omw-1.4']]"

# Copy backend (including trained ML models) and static frontend
COPY backend/ ./backend/
COPY frontend/ ./frontend/

RUN mkdir -p /app/backend/uploads

# Cloud platforms (Render, Railway, Hugging Face Spaces) override PORT automatically;
# default 7860 matches Hugging Face Spaces Docker out of the box.
ENV HOST=0.0.0.0 \
    PORT=7860 \
    PYTHONUNBUFFERED=1 \
    WAITRESS_THREADS=6

EXPOSE 7860

CMD ["python", "backend/app.py"]
