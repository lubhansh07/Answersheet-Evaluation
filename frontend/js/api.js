/**
 * api.js
 * ------
 * Complete HTTP client for Flask REST API endpoints:
 *  - Health checks
 *  - Text evaluation
 *  - OCR preview & Side-by-side verification
 *  - Image/PDF evaluation
 *  - Batch evaluation
 *  - PDF Scorecards & CSV Gradebook exports
 */

// API base URL resolution:
//  - Local split mode (start_all.bat): pages on :8080, Flask API on :5000.
//  - Opened as a local file: talk to the local Flask API on :5000.
//  - Deployed / single-port mode (Docker, Render, Railway, Hugging Face Spaces,
//    or http://127.0.0.1:5000 directly): Flask serves pages and API on the same
//    origin, so use a relative same-origin /api path.
const API_HOST = window.location.hostname || '127.0.0.1';
const IS_SPLIT_LOCAL_MODE = window.location.protocol === 'file:' || window.location.port === '8080';
const API_BASE = IS_SPLIT_LOCAL_MODE
  ? `http://${API_HOST}:5000/api`
  : `${window.location.origin}/api`;

/**
 * Safe fetch wrapper providing friendly network error messages
 */
async function safeFetch(url, options = {}) {
  try {
    const res = await fetch(url, options);
    return res;
  } catch (err) {
    if (err.name === 'AbortError' || err.name === 'TimeoutError') {
      throw new Error(`Request timed out while connecting to ${url}. Please try again.`);
    }
    throw new Error(`Cannot connect to the backend server at ${url}. Please make sure the backend is running (run 'start_all.bat' or 'python backend/app.py').`);
  }
}

/* ── Health Check ───────────────────────────────────────────── */
async function apiHealth() {
  try {
    const res = await fetch(`${API_BASE}/health`, {
      signal: AbortSignal.timeout(5000)
    });
    if (!res.ok) return { online: false };
    const data = await res.json();
    const ocr = data.ocr || {};
    const ml  = data.ml_model || {};
    return {
      online:        true,
      easyocr:       !!ocr.easyocr,
      tesseract:     !!ocr.tesseract,
      anyOcr:        !!ocr.any_available,
      primaryEngine: ocr.primary_engine || 'OCR Engine',
      cvEnhancer:    !!ocr.cv_enhancer,
      pdfSupport:    !!data.pdf_support,
      mlReady:       !!ml.ready,
      mlEngine:      ml.engine || 'NLP Ensemble'
    };
  } catch {
    return { online: false };
  }
}

/* ── Text Evaluation ────────────────────────────────────────── */
async function apiEvaluate(question, modelAnswer, studentAnswer, maxMarks, customWeights = null) {
  const res = await safeFetch(`${API_BASE}/evaluate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question,
      model_answer: modelAnswer,
      student_answer: studentAnswer,
      max_marks: maxMarks,
      custom_weights: customWeights
    })
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Server error ${res.status}`);
  }
  return res.json();
}

/* ── OCR Preview / Side-by-Side Studio ──────────────────────── */
async function apiOcrPreview(file) {
  const form = new FormData();
  form.append('file', file);

  const res = await safeFetch(`${API_BASE}/ocr-preview`, {
    method: 'POST',
    body: form
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `OCR Preview error ${res.status}`);
  }
  return res.json();
}

/* ── Image & PDF Evaluation ─────────────────────────────────── */
async function apiEvaluateImage(file, question, modelAnswer, maxMarks, customWeights = null, editedStudentAnswer = '', modelFile = null, editedModelAnswer = '') {
  const form = new FormData();
  if (file) {
    form.append('file', file);
  }
  if (modelFile) {
    form.append('model_file', modelFile);
  }
  form.append('question', question);
  if (modelAnswer) {
    form.append('model_answer', modelAnswer);
  }
  form.append('max_marks', maxMarks);
  if (editedStudentAnswer) {
    form.append('edited_student_answer', editedStudentAnswer);
  }
  if (editedModelAnswer) {
    form.append('edited_model_answer', editedModelAnswer);
  }
  if (customWeights) {
    form.append('weights', JSON.stringify(customWeights));
  }

  const res = await safeFetch(`${API_BASE}/evaluate-image`, {
    method: 'POST',
    body: form
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Evaluation error ${res.status}`);
  }
  return res.json();
}

/* ── Batch Evaluation ───────────────────────────────────────── */
async function apiBatchEvaluate(questions, customWeights = null) {
  const res = await safeFetch(`${API_BASE}/batch-evaluate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      questions,
      custom_weights: customWeights
    })
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Batch error ${res.status}`);
  }
  return res.json();
}

/* ── Full Booklet Evaluation ────────────────────────────────── */
async function apiEvaluateBooklet(formData) {
  const res = await safeFetch(`${API_BASE}/evaluate-booklet`, {
    method: 'POST',
    body: formData
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Booklet Evaluation failed with error ${res.status}`);
  }
  return res.json();
}

/* ── Class / Multi-Student Evaluation ──────────────────────── */
async function apiEvaluateClassBatch(formData) {
  const res = await safeFetch(`${API_BASE}/evaluate-class-batch`, {
    method: 'POST',
    body: formData
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Class Evaluation failed with error ${res.status}`);
  }
  return res.json();
}

/* ── Sample Questions Bank ──────────────────────────────────── */
async function apiSamples() {
  const res = await safeFetch(`${API_BASE}/samples`);
  if (!res.ok) throw new Error(`Server error ${res.status}`);
  return res.json();
}

/* ── Export Formatted PDF Scorecard ─────────────────────────── */
async function apiExportPdf(payload) {
  const enriched = { ...(payload || {}) };
  if (!enriched.university_name && typeof getActiveUniversity === 'function') {
    const u = getActiveUniversity();
    if (u && u.name) enriched.university_name = u.name;
  }
  const res = await safeFetch(`${API_BASE}/export-pdf-report`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(enriched)
  });
  if (!res.ok) throw new Error(`PDF Export failed: ${res.status}`);
  return res.blob();
}

/* ── Export CSV Gradebook ───────────────────────────────────── */
async function apiExportCsv(payload) {
  const res = await safeFetch(`${API_BASE}/export-csv-gradebook`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error(`CSV Export failed: ${res.status}`);
  return res.blob();
}

/* ── Export Plain-Text Report ───────────────────────────────── */
async function apiExportReport(payload) {
  const res = await safeFetch(`${API_BASE}/export-report`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error(`Text Report Export failed: ${res.status}`);
  return res.blob();
}

/* ── Dataset_Train/New folder Benchmark & Cross-Check ───────── */
async function apiGetNewFolderBenchmark() {
  const res = await safeFetch(`${API_BASE}/benchmark/new-folder`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Failed to load benchmark (${res.status})`);
  }
  return res.json();
}

async function apiGetNewFolderAnswerKey() {
  const res = await safeFetch(`${API_BASE}/benchmark/answerkey-text`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Failed to load answer key (${res.status})`);
  }
  return res.json();
}

async function apiRunNewFolderCrossCheck(payload = {}) {
  const res = await safeFetch(`${API_BASE}/benchmark/crosscheck-run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Cross-check failed (${res.status})`);
  }
  return res.json();
}

/* ── Parse Model Paper Questions & Marks Schema ────────────── */
async function apiParseModelPaper(formData) {
  const res = await safeFetch(`${API_BASE}/parse-model-paper`, {
    method: 'POST',
    body: formData
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Failed to parse question paper: error ${res.status}`);
  }
  return res.json();
}

/* ── Authentication API Client ──────────────────────────────── */
async function apiAuthLogin(identifier, password) {
  const res = await safeFetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ identifier, password })
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || 'Login failed. Please check your credentials.');
  }
  return res.json();
}

async function apiAuthRegister(userData) {
  const res = await safeFetch(`${API_BASE}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(userData)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || 'Registration failed.');
  }
  return res.json();
}

async function apiAuthMe(userId) {
  const res = await safeFetch(`${API_BASE}/auth/me?user_id=${encodeURIComponent(userId)}`);
  if (!res.ok) return null;
  return res.json();
}

/* ── Evaluation Storage & Gradebook API Client ──────────────── */
async function apiSaveEvaluation(payload) {
  const res = await safeFetch(`${API_BASE}/evaluations/save`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || 'Failed to save evaluation to database.');
  }
  return res.json();
}

async function apiSaveBatchEvaluations(payload) {
  const res = await safeFetch(`${API_BASE}/evaluations/save-batch`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || 'Failed to save batch evaluations.');
  }
  return res.json();
}

async function apiGetEvaluationRecords(filters = {}) {
  const params = new URLSearchParams();
  if (filters.search) params.append('search', filters.search);
  if (filters.subject && filters.subject !== 'all') params.append('subject', filters.subject);
  if (filters.student_id) params.append('student_id', filters.student_id);
  if (filters.limit) params.append('limit', filters.limit);

  const res = await safeFetch(`${API_BASE}/evaluations/records?${params.toString()}`);
  if (!res.ok) throw new Error(`Failed to load evaluation records: ${res.status}`);
  return res.json();
}

async function apiGetStudentReport(studentIdentifier) {
  const res = await safeFetch(`${API_BASE}/evaluations/student/${encodeURIComponent(studentIdentifier)}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Failed to fetch report for student: ${studentIdentifier}`);
  }
  return res.json();
}

async function apiDeleteEvaluation(recordId) {
  const res = await safeFetch(`${API_BASE}/evaluations/${recordId}`, {
    method: 'DELETE'
  });
  if (!res.ok) throw new Error(`Failed to delete record ${recordId}`);
  return res.json();
}

async function apiGetSummaryStats() {
  const res = await safeFetch(`${API_BASE}/evaluations/summary-stats`);
  if (!res.ok) return null;
  return res.json();
}

async function apiGetStudentsRoster() {
  const res = await safeFetch(`${API_BASE}/users/students`);
  if (!res.ok) return { success: false, students: [] };
  return res.json();
}

/* ── Review Requests API Client ────────────────────────────── */
async function apiSubmitReviewRequest(payload) {
  const res = await safeFetch(`${API_BASE}/reviews/submit`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || 'Failed to submit review request.');
  }
  return res.json();
}

async function apiGetStudentReviews(studentId) {
  const res = await safeFetch(`${API_BASE}/reviews/student/${encodeURIComponent(studentId)}`);
  if (!res.ok) throw new Error('Failed to load review requests.');
  return res.json();
}

async function apiGetAllReviews(status = 'all') {
  const res = await safeFetch(`${API_BASE}/reviews/all?status=${encodeURIComponent(status)}`);
  if (!res.ok) throw new Error('Failed to load faculty review queue.');
  return res.json();
}

async function apiResolveReview(requestId, payload) {
  const res = await safeFetch(`${API_BASE}/reviews/${requestId}/resolve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || 'Failed to resolve review request.');
  }
  return res.json();
}



