/**
 * main.js
 * -------
 * Application controller: navigation, health polling,
 * tab switching, form handling, Side-by-Side OCR studio, and PDF/CSV reporting.
 */

/* ================================================================
   NAVBAR & TAB CONTROLLERS
   ================================================================ */
const navbar     = document.getElementById('navbar');
const navLinks   = document.querySelectorAll('.nav-links a');
const hamburger  = document.getElementById('hamburger');
const navLinksEl = document.getElementById('nav-links');

if (navbar) {
  window.addEventListener('scroll', () => {
    if (window.scrollY > 40) {
      navbar.classList.add('scrolled');
    } else {
      navbar.classList.remove('scrolled');
    }
  });
}

if (hamburger && navLinksEl) {
  hamburger.addEventListener('click', () => {
    navLinksEl.classList.toggle('open');
  });

  navLinksEl.addEventListener('click', () => {
    navLinksEl.classList.remove('open');
  });
}

/* ================================================================
   SCROLL REVEAL ANIMATIONS
   ================================================================ */
const revealObserver = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      entry.target.classList.add('visible');
    }
  });
}, { threshold: 0.1, rootMargin: '0px 0px -40px 0px' });

document.querySelectorAll('.reveal').forEach(el => revealObserver.observe(el));

/* ================================================================
   TABS SWITCHING
   ================================================================ */
const EVAL_MODE_OF = { text: 'typed', batch: 'typed', booklet: 'handwritten', 'class-batch': 'handwritten' };
const EVAL_TAB_ALIASES = { typed: 'text', handwritten: 'booklet', ocr: 'booklet', crosscheck: 'text' };

function switchEvalTab(target) {
  if (!target) return;
  target = EVAL_TAB_ALIASES[target] || target;
  const matched = document.querySelector(`.eval-tab[data-target="${target}"]`);
  if (!matched) return;

  const mode = EVAL_MODE_OF[target] || 'typed';
  document.querySelectorAll('.eval-mode-btn').forEach(b => {
    const on = b.dataset.mode === mode;
    b.classList.toggle('active', on);
    b.setAttribute('aria-selected', on);
  });
  document.querySelectorAll('.eval-submodes').forEach(g => {
    g.hidden = g.dataset.modeGroup !== mode;
  });
  document.querySelectorAll('.eval-tab').forEach(t => {
    const tt = t.dataset.target || t.dataset.tab;
    t.classList.toggle('active', tt === target);
    t.setAttribute('aria-selected', tt === target);
  });
  document.querySelectorAll('.eval-panel').forEach(p => {
    p.classList.toggle('active', p.id === 'panel-' + target);
  });
  document.querySelectorAll('.sidebar-subitem').forEach(a => {
    a.classList.toggle('active', a.dataset.mode === mode);
  });

  try {
    const u = new URL(window.location.href);
    u.searchParams.set('tab', target);
    history.replaceState(null, '', u);
  } catch (e) {}
}

document.querySelectorAll('.eval-tab').forEach(tab => {
  tab.addEventListener('click', () => switchEvalTab(tab.dataset.target || tab.dataset.tab));
});

document.querySelectorAll('.eval-mode-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const group = document.querySelector(`.eval-submodes[data-mode-group="${btn.dataset.mode}"]`);
    const first = group && (group.querySelector('.eval-tab.active') || group.querySelector('.eval-tab'));
    switchEvalTab(first ? first.dataset.target : EVAL_TAB_ALIASES[btn.dataset.mode]);
  });
});

/* ================================================================
   RUBRIC WEIGHT HELPERS
   ================================================================ */
function getCustomWeights(prefix = 'text') {
  const toggle = document.getElementById(`${prefix}-rubric-toggle`);
  if (!toggle || !toggle.checked) return null;

  const simW = parseFloat(document.getElementById(`${prefix}-w-sim`)?.value || 50) / 100;
  const kwW  = parseFloat(document.getElementById(`${prefix}-w-kw`)?.value || 35) / 100;
  const lenW = parseFloat(document.getElementById(`${prefix}-w-len`)?.value || 15) / 100;

  return {
    cosine_similarity: simW,
    keyword_coverage: kwW,
    length_adequacy: lenW
  };
}

/* ================================================================
   DRAG AND DROP FILE UPLOAD & PREVIEW
   ================================================================ */
const uploadZone = document.getElementById('upload-zone');
let currentSelectedFile = null;
let currentVerifiedText = '';

if (uploadZone) {
  uploadZone.addEventListener('dragover', e => {
    e.preventDefault();
    uploadZone.classList.add('drag-over');
  });
  uploadZone.addEventListener('dragleave', () => {
    uploadZone.classList.remove('drag-over');
  });
  uploadZone.addEventListener('drop', e => {
    e.preventDefault();
    uploadZone.classList.remove('drag-over');
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      document.getElementById('ocr-image-input').files = files;
      handleFileSelect(document.getElementById('ocr-image-input'));
    }
  });
}

async function handleFileSelect(input) {
  const file = input.files[0];
  if (!file) return;
  currentSelectedFile = file;
  currentVerifiedText = '';

  const preview = document.getElementById('upload-preview');
  document.getElementById('preview-name').textContent = file.name;
  document.getElementById('preview-size').textContent =
    (file.size / 1024).toFixed(1) + ' KB';
  preview.classList.add('visible');

  // Trigger preview in Side-by-Side Studio
  const studioContainer = document.getElementById('ocr-studio-container');
  if (studioContainer) {
    studioContainer.innerHTML = '<div class="studio-loading"><div class="spinner" style="display:inline-block"></div> <span>Extracting document & enhancing handwriting...</span></div>';
    studioContainer.style.display = 'block';

    try {
      const ocrPreviewData = await apiOcrPreview(file);
      currentVerifiedText = ocrPreviewData.extracted_text || '';
      renderOcrStudio(studioContainer, ocrPreviewData, (verifiedText) => {
        currentVerifiedText = verifiedText;
        submitOcrEval(verifiedText);
      });
    } catch (err) {
      studioContainer.innerHTML = `<div class="alert alert-warning"><span>⚠️</span> Could not generate live preview: ${escapeHtml(err.message)}. You can still click "Evaluate Answer Sheet" below.</div>`;
    }
  }
}

function clearFileUpload() {
  document.getElementById('ocr-image-input').value = '';
  document.getElementById('upload-preview').classList.remove('visible');
  const studio = document.getElementById('ocr-studio-container');
  if (studio) {
    studio.innerHTML = '';
    studio.style.display = 'none';
  }
  currentSelectedFile = null;
  currentVerifiedText = '';
}

/* ================================================================
   TEXT EVALUATION
   ================================================================ */
async function submitTextEval() {
  const btn      = document.getElementById('text-submit-btn');
  const question = document.getElementById('text-question').value.trim();
  const modelAns = document.getElementById('text-model-answer').value.trim();
  const studAns  = document.getElementById('text-student-answer').value.trim();
  const maxMarks = parseFloat(document.getElementById('text-max-marks').value) || 10;
  const studName = document.getElementById('text-student-name').value.trim();
  const examName = document.getElementById('text-exam-name').value.trim();
  const resultBox = document.getElementById('text-result-box');

  clearAlert('text-alerts');

  if (!question || !modelAns || !studAns) {
    showAlert('text-alerts', 'error', 'Please fill in the question, model answer, and student answer.');
    return;
  }

  const weights = getCustomWeights('text');
  setLoading(btn, true);
  resultBox.innerHTML = '';

  try {
    const data = await apiEvaluate(question, modelAns, studAns, maxMarks, weights);
    if (data && data.result) {
      data.result.model_answer = data.result.model_answer || modelAns;
      data.result.student_answer = data.result.student_answer || studAns;
    }
    renderSingleResult(resultBox, data.result, {
      studentName: studName,
      examName: examName,
      exportPayload: {
        student_name: studName,
        exam_title: examName,
        result: data.result
      }
    });

    // Auto-save to persistent database
    const subjName = examName && examName.includes('—') ? examName.split('—')[0].trim() : (examName || 'General Assessment');
    autoSaveEvaluationRecord({
      student_name: studName || 'Student',
      subject_name: subjName,
      exam_title: examName || 'Text Evaluation',
      total_obtained: data.result.obtained_marks,
      total_max: data.result.max_marks,
      percentage: data.result.percentage,
      grade: data.result.grade,
      category: data.result.category,
      feedback: data.result.feedback,
      scoring_method: data.result.scoring_method,
      detailed_results: [data.result],
      summary: {
        total_obtained: data.result.obtained_marks,
        total_max: data.result.max_marks,
        overall_percentage: data.result.percentage,
        overall_grade: data.result.grade,
        overall_category: data.result.category,
        overall_feedback: data.result.feedback
      }
    });

    resultBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  } catch (err) {
    showAlert('text-alerts', 'error', 'Evaluation failed: ' + err.message);
  } finally {
    setLoading(btn, false);
  }
}

function clearTextForm() {
  ['text-question', 'text-model-answer', 'text-student-answer',
   'text-student-name', 'text-exam-name'].forEach(id => {
    document.getElementById(id).value = '';
  });
  document.getElementById('text-max-marks').value = '10';
  document.getElementById('text-result-box').innerHTML = '';
  clearAlert('text-alerts');
}

/* Demo loader */
document.getElementById('text-load-demo')?.addEventListener('click', async () => {
  try {
    const data = await apiSamples();
    if (data.samples && data.samples.length > 0) {
      const s = data.samples[Math.floor(Math.random() * data.samples.length)];
      document.getElementById('text-question').value       = s.question || '';
      document.getElementById('text-model-answer').value   = s.model_answer || '';
      document.getElementById('text-student-answer').value = s.sample_student_answer || s.model_answer || '';
      document.getElementById('text-max-marks').value      = s.max_marks || 10;
    }
  } catch {
    showAlert('text-alerts', 'warning', 'Could not load demo — check that the backend is running.');
  }
});

/* ================================================================
   MODEL ANSWER INPUT MODE (TYPE vs UPLOAD)
   ================================================================ */
let modelInputMode = 'type';
let currentSelectedModelFile = null;
let currentVerifiedModelText = '';

function toggleModelInputMode(mode) {
  modelInputMode = mode;
  const btnType = document.getElementById('btn-model-type');
  const btnUpload = document.getElementById('btn-model-upload');
  const containerType = document.getElementById('model-type-container');
  const containerUpload = document.getElementById('model-upload-container');

  if (mode === 'type') {
    btnType.classList.add('active');
    btnUpload.classList.remove('active');
    containerType.style.display = 'block';
    containerUpload.style.display = 'none';
  } else {
    btnUpload.classList.add('active');
    btnType.classList.remove('active');
    containerType.style.display = 'none';
    containerUpload.style.display = 'block';
  }
}

const modelUploadZone = document.getElementById('model-upload-zone');
if (modelUploadZone) {
  modelUploadZone.addEventListener('dragover', e => {
    e.preventDefault();
    modelUploadZone.classList.add('drag-over');
  });
  modelUploadZone.addEventListener('dragleave', () => {
    modelUploadZone.classList.remove('drag-over');
  });
  modelUploadZone.addEventListener('drop', e => {
    e.preventDefault();
    modelUploadZone.classList.remove('drag-over');
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      document.getElementById('ocr-model-file-input').files = files;
      handleModelFileSelect(document.getElementById('ocr-model-file-input'));
    }
  });
  modelUploadZone.addEventListener('click', () => {
    document.getElementById('ocr-model-file-input').click();
  });
}

async function handleModelFileSelect(input) {
  const file = input.files[0];
  if (!file) return;
  currentSelectedModelFile = file;
  currentVerifiedModelText = '';

  const preview = document.getElementById('model-upload-preview');
  document.getElementById('model-preview-name').textContent = file.name;
  document.getElementById('model-preview-size').textContent = (file.size / 1024).toFixed(1) + ' KB';
  preview.classList.add('visible');

  // Trigger preview in Side-by-Side Studio for Model Answer
  const studioContainer = document.getElementById('ocr-model-studio-container');
  if (studioContainer) {
    studioContainer.innerHTML = '<div class="studio-loading"><div class="spinner" style="display:inline-block"></div> <span>Extracting model answer sheet text...</span></div>';
    studioContainer.style.display = 'block';

    try {
      const ocrPreviewData = await apiOcrPreview(file);
      currentVerifiedModelText = ocrPreviewData.extracted_text || '';
      renderOcrStudio(studioContainer, ocrPreviewData, (verifiedText) => {
        currentVerifiedModelText = verifiedText;
        showAlert('ocr-alerts', 'success', 'Model answer text confirmed and saved for evaluation!');
      });
    } catch (err) {
      studioContainer.innerHTML = `<div class="alert alert-warning"><span>⚠️</span> Could not generate live model preview: ${escapeHtml(err.message)}.</div>`;
    }
  }
}

function clearModelFileUpload() {
  document.getElementById('ocr-model-file-input').value = '';
  document.getElementById('model-upload-preview').classList.remove('visible');
  const studio = document.getElementById('ocr-model-studio-container');
  if (studio) {
    studio.innerHTML = '';
    studio.style.display = 'none';
  }
  currentSelectedModelFile = null;
  currentVerifiedModelText = '';
}

/* ================================================================
   OCR EVALUATION
   ================================================================ */
async function submitOcrEval(verifiedTextOverride = '') {
  const btn       = document.getElementById('ocr-submit-btn');
  const question  = document.getElementById('ocr-question').value.trim();
  const maxMarks  = parseFloat(document.getElementById('ocr-max-marks').value) || 10;
  const studName  = document.getElementById('ocr-student-name').value.trim();
  const examName  = document.getElementById('ocr-exam-name').value.trim();
  const fileInput = document.getElementById('ocr-image-input');
  const resultBox = document.getElementById('ocr-result-box');

  clearAlert('ocr-alerts');

  // 1. Model answer validation
  let modelAns = '';
  let modelFileToUpload = null;
  let modelVerifiedTextToUpload = '';

  if (modelInputMode === 'type') {
    modelAns = document.getElementById('ocr-model-answer').value.trim();
    if (!modelAns) {
      showAlert('ocr-alerts', 'error', 'Please enter the model answer text.');
      return;
    }
  } else {
    // Upload mode
    modelFileToUpload = currentSelectedModelFile;
    modelVerifiedTextToUpload = currentVerifiedModelText;
    if (!modelFileToUpload && !modelVerifiedTextToUpload) {
      showAlert('ocr-alerts', 'error', 'Please upload a model answer document (Word, Excel, PDF, or Photo).');
      return;
    }
  }

  // 2. Student answer file validation
  if (!fileInput.files || fileInput.files.length === 0) {
    showAlert('ocr-alerts', 'error', 'Please upload a student answer sheet (Word, Excel, OMR, PDF, or Photo).');
    return;
  }

  if (!question) {
    showAlert('ocr-alerts', 'error', 'Please enter the exam question.');
    return;
  }

  const weights = getCustomWeights('ocr');
  const finalAnswerText = verifiedTextOverride || currentVerifiedText || '';

  setLoading(btn, true);
  resultBox.innerHTML = '';

  try {
    const data = await apiEvaluateImage(
      fileInput.files[0],
      question,
      modelAns,
      maxMarks,
      weights,
      finalAnswerText,
      modelFileToUpload,
      modelVerifiedTextToUpload
    );
    const ocrData = data.ocr || {};
    const modelOcrData = data.result?.model_ocr || {};

    let extraOcrDetails = '';
    if (modelOcrData && modelOcrData.extracted_text) {
      extraOcrDetails = `Model Answer extracted via OCR (${modelOcrData.word_count} words). `;
    }

    renderSingleResult(resultBox, data.result, {
      studentName: studName,
      examName: examName,
      showOcrText: true,
      ocrText:   ocrData.extracted_text || finalAnswerText,
      ocrEngine: ocrData.engine || 'OCR Engine',
      ocrConf:   ocrData.confidence || 0,
      exportPayload: {
        student_name: studName,
        exam_title: examName,
        result: data.result
      }
    });
    if (extraOcrDetails) {
      showAlert('ocr-alerts', 'info', extraOcrDetails);
    }

    // Auto-save to persistent database
    const subjName = examName && examName.includes('—') ? examName.split('—')[0].trim() : (examName || 'Computer Networks');
    autoSaveEvaluationRecord({
      student_name: studName || 'Student',
      subject_name: subjName,
      exam_title: examName || 'OCR Answer Sheet Evaluation',
      total_obtained: data.result.obtained_marks,
      total_max: data.result.max_marks,
      percentage: data.result.percentage,
      grade: data.result.grade,
      category: data.result.category,
      feedback: data.result.feedback,
      scoring_method: data.result.scoring_method,
      detailed_results: [data.result],
      summary: {
        total_obtained: data.result.obtained_marks,
        total_max: data.result.max_marks,
        overall_percentage: data.result.percentage,
        overall_grade: data.result.grade,
        overall_category: data.result.category,
        overall_feedback: data.result.feedback
      }
    });

    resultBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  } catch (err) {
    showAlert('ocr-alerts', 'error', 'OCR evaluation failed: ' + err.message);
  } finally {
    setLoading(btn, false);
  }
}

function clearOcrForm() {
  ['ocr-question', 'ocr-model-answer', 'ocr-student-name', 'ocr-exam-name'].forEach(id => {
    document.getElementById(id).value = '';
  });
  document.getElementById('ocr-max-marks').value = '10';
  document.getElementById('ocr-result-box').innerHTML = '';
  clearFileUpload();
  clearModelFileUpload();
  clearAlert('ocr-alerts');
}

/* ================================================================
   FULL BOOKLET EVALUATION
   ================================================================ */
let currentBookletModelFile = null;
let currentBookletStudentFile = null;

function handleBookletModelSelect(input) {
  const file = input.files[0];
  if (!file) return;
  currentBookletModelFile = file;
  const preview = document.getElementById('booklet-model-preview');
  document.getElementById('booklet-model-name').textContent = file.name;
  const sizeEl = document.getElementById('booklet-model-size');
  if (sizeEl) sizeEl.textContent = (file.size / 1024).toFixed(1) + ' KB';
  preview.classList.add('visible');

  // Auto preview detected questions & marks scheme immediately upon upload
  previewBookletMarksSchema();
}

function clearBookletModelFile() {
  document.getElementById('booklet-model-file').value = '';
  document.getElementById('booklet-model-preview').classList.remove('visible');
  const schemaCont = document.getElementById('booklet-schema-container');
  if (schemaCont) {
    schemaCont.innerHTML = '';
    schemaCont.style.display = 'none';
  }
  currentBookletModelFile = null;
}

function handleBookletStudentSelect(input) {
  const file = input.files[0];
  if (!file) return;
  currentBookletStudentFile = file;
  const preview = document.getElementById('booklet-student-preview');
  document.getElementById('booklet-student-file-name').textContent = file.name;
  const sizeEl = document.getElementById('booklet-student-size');
  if (sizeEl) sizeEl.textContent = (file.size / 1024).toFixed(1) + ' KB';
  preview.classList.add('visible');
}

function clearBookletStudentFile() {
  document.getElementById('booklet-student-file').value = '';
  document.getElementById('booklet-student-preview').classList.remove('visible');
  currentBookletStudentFile = null;
}

const bookletModelZone = document.getElementById('booklet-model-zone');
if (bookletModelZone) {
  bookletModelZone.addEventListener('dragover', e => { e.preventDefault(); bookletModelZone.classList.add('drag-over'); });
  bookletModelZone.addEventListener('dragleave', () => bookletModelZone.classList.remove('drag-over'));
  bookletModelZone.addEventListener('drop', e => {
    e.preventDefault();
    bookletModelZone.classList.remove('drag-over');
    if (e.dataTransfer.files.length > 0) {
      const input = document.getElementById('booklet-model-file');
      input.files = e.dataTransfer.files;
      handleBookletModelSelect(input);
    }
  });
}

const bookletStudentZone = document.getElementById('booklet-student-zone');
if (bookletStudentZone) {
  bookletStudentZone.addEventListener('dragover', e => { e.preventDefault(); bookletStudentZone.classList.add('drag-over'); });
  bookletStudentZone.addEventListener('dragleave', () => bookletStudentZone.classList.remove('drag-over'));
  bookletStudentZone.addEventListener('drop', e => {
    e.preventDefault();
    bookletStudentZone.classList.remove('drag-over');
    if (e.dataTransfer.files.length > 0) {
      const input = document.getElementById('booklet-student-file');
      input.files = e.dataTransfer.files;
      handleBookletStudentSelect(input);
    }
  });
}

async function previewBookletMarksSchema() {
  const containerId = 'booklet-schema-container';
  const customMarksInput = document.getElementById('booklet-custom-marks');
  const marksPerQInput = document.getElementById('booklet-marks-per-q');
  const modelTextEl = document.getElementById('booklet-model-text');
  const defaultMarks = parseFloat(marksPerQInput ? marksPerQInput.value : 10) || 10;
  const customMarks = customMarksInput ? customMarksInput.value.trim() : '';
  const modelText = modelTextEl ? modelTextEl.value.trim() : '';

  const formData = new FormData();
  if (currentBookletModelFile) {
    formData.append('model_file', currentBookletModelFile);
  } else if (modelText) {
    formData.append('model_text', modelText);
  }
  formData.append('default_max_marks', defaultMarks);
  if (customMarks) {
    formData.append('custom_marks', customMarks);
  }

  try {
    showAlert('booklet-alerts', 'info', (currentBookletModelFile || modelText) ? 'Parsing questions and marks from Master Answer Key...' : 'Loading question marks configuration...');
    const data = await apiParseModelPaper(formData);
    clearAlert('booklet-alerts');
    if (data.success && data.questions) {
      renderMarksSchemaTable(containerId, data.questions);
      const note = (currentBookletModelFile || modelText)
        ? `✨ Auto-detected ${data.total_questions} questions (${data.total_max_marks} marks total). You can customize marks per question below.`
        : `📋 Loaded ${data.total_questions} questions. Customize marks per question below.`;
      showAlert('booklet-alerts', 'success', note);
    }
  } catch (err) {
    showAlert('booklet-alerts', 'error', 'Failed to preview questions: ' + err.message);
  }
}

async function submitBookletEval() {
  const btn = document.getElementById('booklet-submit-btn');
  const studName = (document.getElementById('booklet-student-name')?.value || '').trim();
  const rollNo = (document.getElementById('booklet-roll-no')?.value || '').trim();
  const examName = (document.getElementById('booklet-exam-name')?.value || document.getElementById('booklet-subject-name')?.value || '').trim();
  const marksPerQ = parseFloat(document.getElementById('booklet-marks-per-q')?.value || 10) || 10;
  const customMarksInput = document.getElementById('booklet-custom-marks');
  const customMarks = customMarksInput ? customMarksInput.value.trim() : '';
  const modelText = (document.getElementById('booklet-model-text')?.value || '').trim();
  const resultBox = document.getElementById('booklet-result-box');

  clearAlert('booklet-alerts');

  if (!currentBookletModelFile && !modelText) {
    showAlert('booklet-alerts', 'error', 'Please upload the Master Model Answer Key or click "Load BDA MSE-1 Key & Marks".');
    return;
  }
  if (!currentBookletStudentFile) {
    showAlert('booklet-alerts', 'error', 'Please upload the Student Answer Booklet (Word, Excel, OMR, PDF, or Image).');
    return;
  }

  const formData = new FormData();
  if (currentBookletModelFile) {
    formData.append('model_file', currentBookletModelFile);
  } else {
    formData.append('model_text', modelText);
  }
  formData.append('student_file', currentBookletStudentFile);
  formData.append('student_name', studName);
  formData.append('roll_no', rollNo);
  formData.append('exam_title', examName);
  formData.append('max_marks_per_q', marksPerQ);
  if (customMarks) {
    formData.append('custom_marks', customMarks);
  }

  const weights = getCustomWeights('booklet');
  if (weights) {
    formData.append('weights', JSON.stringify(weights));
  }

  setLoading(btn, true);
  resultBox.innerHTML = '';

  try {
    const data = await apiEvaluateBooklet(formData);
    renderBookletResults(resultBox, data);

    // Auto-save to persistent database
    const subjName = examName && examName.includes('—') ? examName.split('—')[0].trim() : (examName || 'Big Data Analytics (17CS61)');
    autoSaveEvaluationRecord({
      student_name: studName || 'Student',
      student_id: rollNo || null,
      subject_name: subjName,
      exam_title: examName || 'Booklet Evaluation',
      total_obtained: data.summary?.total_obtained || 0,
      total_max: data.summary?.total_max || 0,
      percentage: data.summary?.overall_percentage || 0,
      grade: data.summary?.overall_grade || 'A',
      category: data.summary?.overall_category || 'Good',
      feedback: data.summary?.overall_feedback || '',
      scoring_method: data.summary?.scoring_method || 'ML Ensemble',
      detailed_results: data.results || [],
      summary: data.summary || {}
    });

    resultBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  } catch (err) {
    showAlert('booklet-alerts', 'error', 'Booklet evaluation failed: ' + err.message);
  } finally {
    setLoading(btn, false);
  }
}

function clearBookletForm() {
  ['booklet-student-name', 'booklet-roll-no', 'booklet-exam-name', 'booklet-model-text'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.value = '';
  });
  const mpq = document.getElementById('booklet-marks-per-q');
  if (mpq) mpq.value = '7';
  const customMarksInput = document.getElementById('booklet-custom-marks');
  if (customMarksInput) customMarksInput.value = '';
  const schemaContainer = document.getElementById('booklet-schema-container');
  if (schemaContainer) {
    schemaContainer.innerHTML = '';
    schemaContainer.style.display = 'none';
  }
  document.getElementById('booklet-result-box').innerHTML = '';
  clearBookletModelFile();
  clearBookletStudentFile();
  clearAlert('booklet-alerts');
}

/* ================================================================
   CLASS / MULTI-STUDENT BATCH EVALUATION
   ================================================================ */
let currentClassModelFile = null;
let currentClassStudentFiles = [];

function handleClassModelSelect(input) {
  const file = input.files[0];
  if (!file) return;
  currentClassModelFile = file;
  const preview = document.getElementById('class-model-preview');
  document.getElementById('class-model-name').textContent = file.name;
  const sizeEl = document.getElementById('class-model-size');
  if (sizeEl) sizeEl.textContent = (file.size / 1024).toFixed(1) + ' KB';
  preview.classList.add('visible');

  // Auto preview detected questions & marks scheme immediately upon upload
  previewClassMarksSchema();
}

function clearClassModelFile() {
  const inp = document.getElementById('class-model-file');
  if (inp) inp.value = '';
  const preview = document.getElementById('class-model-preview');
  if (preview) preview.classList.remove('visible');
  const schemaCont = document.getElementById('class-schema-container');
  if (schemaCont) {
    schemaCont.innerHTML = '';
    schemaCont.style.display = 'none';
  }
  currentClassModelFile = null;
}

function handleClassStudentsSelect(input) {
  const files = Array.from(input.files || []);
  if (files.length === 0) return;
  currentClassStudentFiles = files;

  const preview = document.getElementById('class-students-preview');
  const countEl = document.getElementById('class-students-count');
  const listEl = document.getElementById('class-students-list');

  if (countEl) countEl.textContent = `📂 ${files.length} student answer sheet${files.length > 1 ? 's' : ''} selected`;
  if (listEl) {
    listEl.innerHTML = files.slice(0, 10).map(f => `<span class="class-file-pill">${escapeHtml(f.name)}</span>`).join('') +
                       (files.length > 10 ? `<span class="class-file-pill">+${files.length - 10} more</span>` : '');
  }
  if (preview) preview.classList.add('visible');
}

function clearClassStudentsFiles() {
  const inp = document.getElementById('class-students-files');
  if (inp) inp.value = '';
  const preview = document.getElementById('class-students-preview');
  if (preview) preview.classList.remove('visible');
  currentClassStudentFiles = [];
}

const classModelZone = document.getElementById('class-model-zone');
if (classModelZone) {
  classModelZone.addEventListener('dragover', e => { e.preventDefault(); classModelZone.classList.add('drag-over'); });
  classModelZone.addEventListener('dragleave', () => classModelZone.classList.remove('drag-over'));
  classModelZone.addEventListener('drop', e => {
    e.preventDefault();
    classModelZone.classList.remove('drag-over');
    if (e.dataTransfer.files.length > 0) {
      const inp = document.getElementById('class-model-file');
      handleClassModelSelect({ files: e.dataTransfer.files });
    }
  });
}

const classStudentsZone = document.getElementById('class-students-zone');
if (classStudentsZone) {
  classStudentsZone.addEventListener('dragover', e => { e.preventDefault(); classStudentsZone.classList.add('drag-over'); });
  classStudentsZone.addEventListener('dragleave', () => classStudentsZone.classList.remove('drag-over'));
  classStudentsZone.addEventListener('drop', e => {
    e.preventDefault();
    classStudentsZone.classList.remove('drag-over');
    if (e.dataTransfer.files.length > 0) {
      handleClassStudentsSelect({ files: e.dataTransfer.files });
    }
  });
}

async function previewClassMarksSchema() {
  const containerId = 'class-schema-container';
  const customMarksInput = document.getElementById('class-custom-marks');
  const marksPerQInput = document.getElementById('class-marks-per-q');
  const modelTextEl = document.getElementById('class-model-text');
  const defaultMarks = parseFloat(marksPerQInput ? marksPerQInput.value : 10) || 10;
  const customMarks = customMarksInput ? customMarksInput.value.trim() : '';
  const modelText = modelTextEl ? modelTextEl.value.trim() : '';

  const formData = new FormData();
  if (currentClassModelFile) {
    formData.append('model_file', currentClassModelFile);
  } else if (modelText) {
    formData.append('model_text', modelText);
  }
  formData.append('default_max_marks', defaultMarks);
  if (customMarks) {
    formData.append('custom_marks', customMarks);
  }

  try {
    showAlert('class-batch-alerts', 'info', (currentClassModelFile || modelText) ? 'Parsing questions and marks from Master Answer Paper...' : 'Loading question marks configuration...');
    const data = await apiParseModelPaper(formData);
    clearAlert('class-batch-alerts');
    if (data.success && data.questions) {
      renderMarksSchemaTable(containerId, data.questions);
      const note = (currentClassModelFile || modelText)
        ? `✨ Auto-detected ${data.total_questions} questions (${data.total_max_marks} marks total). You can customize marks below.`
        : `📋 Loaded ${data.total_questions} questions. Customize marks per question below.`;
      showAlert('class-batch-alerts', 'success', note);
    }
  } catch (err) {
    showAlert('class-batch-alerts', 'error', 'Failed to preview questions: ' + err.message);
  }
}

async function submitClassBatchEval() {
  const btn = document.getElementById('class-batch-submit-btn');
  const btnText = btn ? btn.querySelector('span') : null;
  const subjTitle = (document.getElementById('class-subject-name')?.value || '').trim();
  const examTitle = (document.getElementById('class-exam-title')?.value || '').trim() || subjTitle || 'Class Examination';
  const marksInput = document.getElementById('class-marks-per-q') || document.getElementById('class-max-marks');
  const marksPerQ = parseFloat(marksInput ? marksInput.value : 7) || 7;
  const customMarksInput = document.getElementById('class-custom-marks');
  const customMarks = customMarksInput ? customMarksInput.value.trim() : '';
  const modelText = (document.getElementById('class-model-text')?.value || '').trim();
  const resultBox = document.getElementById('class-batch-result-box');

  clearAlert('class-batch-alerts');

  if (!currentClassModelFile && !modelText) {
    showAlert('class-batch-alerts', 'error', 'Please upload the Master Model Answer Paper or click "Load BDA MSE-1 Key & Marks".');
    return;
  }
  if (!currentClassStudentFiles || currentClassStudentFiles.length === 0) {
    showAlert('class-batch-alerts', 'error', 'Please upload student answer sheet files (Word, Excel, OMR, PDFs, or Photos).');
    return;
  }

  const weights = getCustomWeights('class');
  setLoading(btn, true);
  if (resultBox) resultBox.innerHTML = '';


  try {
    const CHUNK_SIZE = 8;
    const totalFiles = currentClassStudentFiles.length;
    let allStudents = [];
    let combinedModelOcr = null;

    for (let i = 0; i < totalFiles; i += CHUNK_SIZE) {
      const chunk = currentClassStudentFiles.slice(i, i + CHUNK_SIZE);
      const startIdx = i + 1;
      const endIdx = Math.min(i + CHUNK_SIZE, totalFiles);

      if (btnText) {
        btnText.textContent = `Grading students ${startIdx} to ${endIdx} of ${totalFiles}...`;
      }

      const formData = new FormData();
      if (currentClassModelFile) {
        formData.append('model_file', currentClassModelFile);
      } else {
        formData.append('model_text', modelText);
      }
      chunk.forEach(f => {
        formData.append('student_files', f);
      });
      formData.append('exam_title', examTitle);
      formData.append('max_marks_per_q', marksPerQ);
      if (customMarks) {
        formData.append('custom_marks', customMarks);
      }
      if (weights) {
        formData.append('weights', JSON.stringify(weights));
      }

      const data = await apiEvaluateClassBatch(formData);
      if (data.students) {
        allStudents = allStudents.concat(data.students);
      }
      if (data.class_summary && data.class_summary.model_ocr) {
        combinedModelOcr = data.class_summary.model_ocr;
      }
    }

    // Re-index student IDs & calculate class-wide statistics
    allStudents.forEach((st, idx) => {
      st.student_id = `STD_${(idx + 1).toString().padStart(3, '0')}`;
    });

    const allPercentages = allStudents.map(s => s.percentage || 0);
    const avgPct = allPercentages.length ? (allPercentages.reduce((a, b) => a + b, 0) / allPercentages.length) : 0;
    const highestPct = allPercentages.length ? Math.max(...allPercentages) : 0;
    const lowestPct = allPercentages.length ? Math.min(...allPercentages) : 0;
    const passCount = allPercentages.filter(p => p >= 40).length;

    const gradeCounts = { 'A+': 0, 'A': 0, 'B': 0, 'C': 0, 'D': 0 };
    allStudents.forEach(st => {
      const g = st.grade || 'D';
      gradeCounts[g] = (gradeCounts[g] || 0) + 1;
    });

    const consolidatedData = {
      success: true,
      exam_title: examTitle,
      class_summary: {
        total_students: allStudents.length,
        class_average_pct: parseFloat(avgPct.toFixed(1)),
        highest_pct: parseFloat(highestPct.toFixed(1)),
        lowest_pct: parseFloat(lowestPct.toFixed(1)),
        pass_count: passCount,
        pass_rate_pct: allStudents.length ? parseFloat(((passCount / allStudents.length) * 100).toFixed(1)) : 100,
        grade_distribution: gradeCounts,
        exam_title: examTitle,
        model_ocr: combinedModelOcr
      },
      students: allStudents
    };

    renderClassBatchResults(resultBox, consolidatedData);

    // Auto-save batch evaluations to persistent database (omit heavy base64 images from DB payload)
    try {
      const subjName = examTitle && examTitle.includes('—') ? examTitle.split('—')[0].trim() : (examTitle || 'University Assessment');
      const dbStudents = allStudents.map(st => {
        const { page_images, ...rest } = st;
        return rest;
      });
      apiSaveBatchEvaluations({
        students: dbStudents,
        subject_name: subjName,
        exam_title: examTitle
      }).then(() => {
        loadGradebookRecords();
      }).catch(e => console.warn('Class auto-save notice:', e));
    } catch (e) {}

    resultBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  } catch (err) {
    showAlert('class-batch-alerts', 'error', 'Class evaluation failed: ' + err.message);
  } finally {
    setLoading(btn, false);
    if (btnText) {
      btnText.textContent = 'Evaluate Class';
    }
  }
}

function clearClassBatchForm() {
  const examTitleEl = document.getElementById('class-exam-title');
  if (examTitleEl) examTitleEl.value = 'Midterm Lab & Theory Exam';
  const subjectEl = document.getElementById('class-subject-name');
  if (subjectEl) subjectEl.value = '';
  const marksEl = document.getElementById('class-max-marks');
  if (marksEl) marksEl.value = '50';
  const customMarksInput = document.getElementById('class-custom-marks');
  if (customMarksInput) customMarksInput.value = '';
  const schemaContainer = document.getElementById('class-schema-container');
  if (schemaContainer) {
    schemaContainer.innerHTML = '';
    schemaContainer.style.display = 'none';
  }
  const resultBox = document.getElementById('class-batch-result-box');
  if (resultBox) resultBox.innerHTML = '';
  clearClassModelFile();
  clearClassStudentsFiles();
  clearAlert('class-batch-alerts');
}

// Window global bindings
window.handleClassModelSelect = handleClassModelSelect;
window.clearClassModelFile = clearClassModelFile;
window.handleClassStudentsSelect = handleClassStudentsSelect;
window.clearClassStudentsFiles = clearClassStudentsFiles;
window.submitClassBatchEval = submitClassBatchEval;
window.clearClassBatchForm = clearClassBatchForm;
window.openStudentDetailModal = openStudentDetailModal;
window.closeStudentDetailModal = closeStudentDetailModal;
window.filterClassTable = filterClassTable;

/* ================================================================
   BATCH EVALUATION
   ================================================================ */
let batchCount = 0;
let lastBatchData = null;

function addBatchQuestion() {
  batchCount++;
  document.getElementById('batch-count').textContent = batchCount;

  const card = document.createElement('div');
  card.className = 'batch-q-card';
  card.id = `bq-${batchCount}`;
  card.innerHTML = `
    <div class="batch-q-header">
      <span class="batch-q-num">Question ${batchCount}</span>
      <div style="display:flex;align-items:center;gap:0.75rem">
        <div class="form-group" style="margin:0;flex-direction:row;align-items:center;gap:0.5rem">
          <label class="form-label" style="margin:0;white-space:nowrap">Marks:</label>
          <input class="form-input" type="number" name="max_marks" value="10" min="1" max="100"
                 style="max-width:70px;padding:0.4rem 0.6rem"/>
        </div>
        ${batchCount > 1 ? `<button class="btn btn-danger" onclick="removeBatchQ(${batchCount})">✕ Remove</button>` : ''}
      </div>
    </div>
    <div class="form-group" style="margin-bottom:0.75rem">
      <label class="form-label">Question</label>
      <input class="form-input" name="question" placeholder="Enter question ${batchCount}…"/>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:1rem">
      <div class="form-group" style="margin:0">
        <label class="form-label">Model Answer</label>
        <textarea class="form-textarea" name="model_answer" rows="3" placeholder="Reference answer…"></textarea>
      </div>
      <div class="form-group" style="margin:0">
        <label class="form-label">Student's Answer</label>
        <textarea class="form-textarea" name="student_answer" rows="3" placeholder="Student's answer…"></textarea>
      </div>
    </div>`;
  document.getElementById('batch-questions').appendChild(card);
}

function removeBatchQ(num) {
  const card = document.getElementById(`bq-${num}`);
  if (card) card.remove();
  batchCount = document.querySelectorAll('.batch-q-card').length;
  document.getElementById('batch-count').textContent = batchCount;
}

async function submitBatchEval() {
  const btn       = document.getElementById('batch-submit-btn');
  const studName  = document.getElementById('batch-student-name').value.trim();
  const examName  = document.getElementById('batch-exam-name').value.trim();
  const resultBox = document.getElementById('batch-result-box');
  const cards     = document.querySelectorAll('.batch-q-card');

  clearAlert('batch-alerts');

  const questions = [];
  let valid = true;

  cards.forEach((card, i) => {
    const q   = card.querySelector('[name="question"]')?.value.trim();
    const ma  = card.querySelector('[name="model_answer"]')?.value.trim();
    const sa  = card.querySelector('[name="student_answer"]')?.value.trim();
    const mm  = parseFloat(card.querySelector('[name="max_marks"]')?.value) || 10;

    if (!q || !ma || !sa) { valid = false; }
    questions.push({ question: q || `Question ${i+1}`, model_answer: ma || '', student_answer: sa || '', max_marks: mm });
  });

  if (!valid) {
    showAlert('batch-alerts', 'error', 'Please fill in all question, model answer, and student answer fields.');
    return;
  }
  if (questions.length === 0) {
    showAlert('batch-alerts', 'error', 'Please add at least one question.');
    return;
  }

  const weights = getCustomWeights('batch');
  setLoading(btn, true);
  resultBox.innerHTML = '';

  try {
    const data = await apiBatchEvaluate(questions, weights);
    lastBatchData = data;
    renderBatchResults(resultBox, data, studName, examName);

    // Auto-save manual batch
    const subjName = examName && examName.includes('—') ? examName.split('—')[0].trim() : (examName || 'Computer Science');
    autoSaveEvaluationRecord({
      student_name: studName || 'Student',
      subject_name: subjName,
      exam_title: examName || 'Manual Batch Evaluation',
      total_obtained: data.summary?.total_obtained || 0,
      total_max: data.summary?.total_max || 0,
      percentage: data.summary?.overall_percentage || 0,
      grade: data.summary?.overall_grade || 'A',
      category: data.summary?.overall_category || 'Good',
      feedback: data.summary?.overall_feedback || '',
      scoring_method: data.summary?.scoring_method || 'ML Ensemble',
      detailed_results: data.results || [],
      summary: data.summary || {}
    });

    resultBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  } catch (err) {
    showAlert('batch-alerts', 'error', 'Batch evaluation failed: ' + err.message);
  } finally {
    setLoading(btn, false);
  }
}

function clearBatchForm() {
  document.getElementById('batch-questions').innerHTML = '';
  document.getElementById('batch-student-name').value = '';
  document.getElementById('batch-exam-name').value    = '';
  document.getElementById('batch-result-box').innerHTML = '';
  document.getElementById('batch-count').textContent = '0';
  clearAlert('batch-alerts');
  batchCount = 0;
  lastBatchData = null;
  addBatchQuestion();
}

/* ================================================================
   LOADING STATE HELPER
   ================================================================ */
function setLoading(btn, loading) {
  btn.disabled = loading;
  const spinner = btn.querySelector('.spinner');
  if (spinner) spinner.style.display = loading ? 'block' : 'none';
}

/* ================================================================
   AUTH & USER STATE MANAGEMENT
   ================================================================ */
const DEFAULT_TEACHER = {
  id: 1,
  username: 'teacher',
  full_name: 'Dr. Alok Verma',
  role: 'teacher',
  department: 'Computer Science & Engineering',
  email: 'alok.verma@university.edu'
};

function getCurrentUser() {
  try {
    const raw = sessionStorage.getItem('evalai_active_user') || localStorage.getItem('evalai_active_user');
    if (raw) return JSON.parse(raw);
  } catch (e) {}
  return DEFAULT_TEACHER;
}

function setCurrentUser(user) {
  try {
    sessionStorage.setItem('evalai_active_user', JSON.stringify(user));
    localStorage.setItem('evalai_active_user', JSON.stringify(user));
  } catch (e) {}
  updateAuthUI();
}

function updateAuthUI() {
  const user = getCurrentUser();
  const isStudent = user.role === 'student';

  const nameEl = document.getElementById('user-display-name');
  const roleIcon = document.getElementById('user-role-icon');
  const roleTag = document.getElementById('user-role-tag');
  if (nameEl) {
    nameEl.textContent = user.full_name || user.username || 'User';
  }
  if (roleIcon) {
    roleIcon.textContent = isStudent ? '🎓' : '👨‍🏫';
  }
  if (roleTag) {
    roleTag.textContent = isStudent ? (user.student_id || 'Student') : 'Faculty';
    roleTag.className = isStudent ? 'user-role-pill student' : 'user-role-pill';
  }

  // Role bar updates
  const roleBadge = document.getElementById('role-badge-pill');
  const roleText = document.getElementById('role-context-text');
  const quickMarksBtn = document.getElementById('btn-quick-view-marks');
  const quickEvalBtn = document.getElementById('btn-quick-eval');

  if (roleBadge) {
    roleBadge.className = isStudent ? 'role-badge-pill student' : 'role-badge-pill';
    roleBadge.textContent = isStudent ? '🎓 Student Mode' : '👨‍🏫 Teacher Mode';
  }

  if (roleText) {
    if (isStudent) {
      roleText.innerHTML = `Logged in as <b>${escapeHtml(user.full_name)}</b> (Roll: ${escapeHtml(user.student_id || user.username)}). Viewing your enrolled subject marks & reports.`;
    } else {
      roleText.innerHTML = `Logged in as <b>${escapeHtml(user.full_name)}</b>. You can evaluate student answer sheets & manage class gradebook.`;
    }
  }

  if (quickMarksBtn && quickEvalBtn) {
    if (isStudent) {
      quickMarksBtn.classList.add('active');
      quickEvalBtn.classList.remove('active');
    } else {
      quickMarksBtn.classList.remove('active');
      quickEvalBtn.classList.add('active');
    }
  }
}

async function quickLoginDemo(role, identifier, password) {
  const alerts = document.getElementById('auth-alerts');
  if (alerts) alerts.innerHTML = '<div class="alert alert-info" style="padding:0.6rem">Logging in...</div>';

  try {
    const res = await apiAuthLogin(identifier, password);
    if (res.success && res.user) {
      setCurrentUser(res.user);
      closeAuthModal();
      if (res.user.role === 'student') {
        switchPortalView('student');
        loadStudentMarks(res.user.student_id || res.user.username);
      } else {
        switchPortalView('teacher');
      }
    }
  } catch (err) {
    if (alerts) alerts.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
  }
}

async function handleAuthSubmit(event, role) {
  event.preventDefault();
  const alerts = document.getElementById('auth-alerts');
  const idInput = document.getElementById(role === 'student' ? 'auth-student-id' : 'auth-teacher-id');
  const pwInput = document.getElementById(role === 'student' ? 'auth-student-pw' : 'auth-teacher-pw');
  const btn = document.getElementById(role === 'student' ? 'btn-student-auth' : 'btn-teacher-auth');

  const identifier = idInput ? idInput.value.trim() : '';
  const password = pwInput ? pwInput.value.trim() : '';

  if (!identifier || !password) {
    if (alerts) alerts.innerHTML = '<div class="alert alert-error">Please fill in both fields.</div>';
    return;
  }

  if (alerts) alerts.innerHTML = '<div class="alert alert-info" style="padding:0.6rem">Authenticating...</div>';
  if (btn) btn.disabled = true;

  try {
    const res = await apiAuthLogin(identifier, password);
    if (res.success && res.user) {
      setCurrentUser(res.user);
      closeAuthModal();
      if (res.user.role === 'student') {
        switchPortalView('student');
        loadStudentMarks(res.user.student_id || res.user.username);
      } else {
        switchPortalView('teacher');
      }
    }
  } catch (err) {
    if (alerts) alerts.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function handleRegisterSubmit(event) {
  event.preventDefault();
  const alerts = document.getElementById('auth-alerts');
  const role = document.getElementById('reg-role').value;
  const fullName = document.getElementById('reg-fullname').value.trim();
  const username = document.getElementById('reg-username').value.trim();
  const studentId = document.getElementById('reg-studentid')?.value.trim() || '';
  const department = document.getElementById('reg-department')?.value.trim() || '';
  const email = document.getElementById('reg-email')?.value.trim() || '';
  const password = document.getElementById('reg-password').value.trim();
  const btn = document.getElementById('btn-register-submit');

  if (!fullName || !username || !password) {
    if (alerts) alerts.innerHTML = '<div class="alert alert-error">Please fill in all required fields.</div>';
    return;
  }

  if (alerts) alerts.innerHTML = '<div class="alert alert-info" style="padding:0.6rem">Creating account...</div>';
  if (btn) btn.disabled = true;

  try {
    const res = await apiAuthRegister({
      role,
      full_name: fullName,
      username,
      student_id: studentId || username,
      department,
      email,
      password
    });
    if (res.success && res.user) {
      setCurrentUser(res.user);
      closeAuthModal();
      if (res.user.role === 'student') {
        switchPortalView('student');
        loadStudentMarks(res.user.student_id || res.user.username);
      } else {
        switchPortalView('teacher');
      }
    }
  } catch (err) {
    if (alerts) alerts.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
  } finally {
    if (btn) btn.disabled = false;
  }
}

function switchPortalView(portal) {
  if (portal === 'student') {
    const sec = document.getElementById('student-portal');
    if (sec) sec.scrollIntoView({ behavior: 'smooth' });
    const user = getCurrentUser();
    if (user.role === 'student') {
      loadStudentMarks(user.student_id || user.username);
    }
  } else {
    const sec = document.getElementById('evaluate');
    if (sec) sec.scrollIntoView({ behavior: 'smooth' });
  }
}

function scrollToGradebook() {
  const sec = document.getElementById('gradebook');
  if (sec) sec.scrollIntoView({ behavior: 'smooth' });
  loadGradebookRecords();
}

function scrollToTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

/* ================================================================
   STUDENT MULTI-SUBJECT MARKS CONTROLLER
   ================================================================ */
let currentLoadedStudentReport = null;

async function loadStudentMarks(identifier = 'CS101') {
  const cleanId = String(identifier || 'CS101').trim();
  const lookupInput = document.getElementById('student-lookup-input');
  if (lookupInput) lookupInput.value = cleanId;

  // Update pills active status
  document.querySelectorAll('.btn-student-pill').forEach(btn => {
    btn.classList.toggle('active', btn.textContent.includes(cleanId));
  });

  const container = document.getElementById('student-subjects-container');
  if (container) {
    container.innerHTML = `
      <div style="grid-column:1/-1;background:rgba(255,255,255,0.04);border-radius:var(--r-lg);padding:2.5rem;text-align:center;border:1px solid rgba(255,255,255,0.08)">
        <div class="spinner" style="display:inline-block;margin-bottom:0.75rem"></div>
        <div style="font-weight:700;color:#ffffff">Loading All Subject Marks for ${escapeHtml(cleanId)}...</div>
      </div>`;
  }

  try {
    const report = await apiGetStudentReport(cleanId);
    currentLoadedStudentReport = report;
    renderStudentMultiSubjectPortal(report);
  } catch (err) {
    if (container) {
      container.innerHTML = `
        <div style="grid-column:1/-1;background:#fff;border-radius:var(--r-lg);padding:2.5rem;text-align:center;border:1.5px solid #fecaca">
          <div style="font-size:2rem;margin-bottom:0.5rem">⚠️</div>
          <div style="font-weight:700;color:#991b1b">Failed to Load Marks for ${escapeHtml(cleanId)}</div>
          <div style="font-size:0.85rem;color:var(--text-muted);margin-top:0.25rem">${escapeHtml(err.message)}</div>
        </div>`;
    }
  }
}

function handleStudentLookupSubmit() {
  const input = document.getElementById('student-lookup-input');
  const val = input ? input.value.trim() : '';
  if (val) loadStudentMarks(val);
}

function exportStudentTranscriptCsv() {
  if (!currentLoadedStudentReport || !currentLoadedStudentReport.records || !currentLoadedStudentReport.records.length) {
    alert('No evaluated subject records available to export for this student.');
    return;
  }

  const sName = currentLoadedStudentReport.student_name || 'Student';
  const sId = currentLoadedStudentReport.student_id || 'ID';
  const records = currentLoadedStudentReport.records;

  let csvContent = 'data:text/csv;charset=utf-8,';
  csvContent += 'Student Name,Roll Number,Subject,Assessment Title,Marks Obtained,Total Marks,Percentage,Grade,Performance,Date Evaluated\n';

  records.forEach(r => {
    const row = [
      `"${sName}"`,
      `"${sId}"`,
      `"${r.subject_name || ''}"`,
      `"${r.exam_title || ''}"`,
      r.total_obtained || 0,
      r.total_max || 0,
      `${r.percentage || 0}%`,
      `"${r.grade || ''}"`,
      `"${r.category || ''}"`,
      `"${r.created_at || ''}"`
    ];
    csvContent += row.join(',') + '\n';
  });

  const encodedUri = encodeURI(csvContent);
  const link = document.createElement('a');
  link.setAttribute('href', encodedUri);
  link.setAttribute('download', `Academic_Transcript_${sName.replace(/ /g, '_')}_${sId}.csv`);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

/* ================================================================
   TEACHER GRADEBOOK CONTROLLER
   ================================================================ */
let currentGradebookRecords = [];
let allRosterStudents = [];
let gradebookFilterTimer = null;
let rosterFilterTimer = null;

async function loadGradebookRecords() {
  const searchInput = document.getElementById('gb-search-input');
  const subjectSelect = document.getElementById('gb-subject-filter');
  const search = searchInput ? searchInput.value.trim() : '';
  const subject = subjectSelect ? subjectSelect.value : 'all';

  const tbody = document.getElementById('gradebook-table-body');
  if (tbody && (!currentGradebookRecords || currentGradebookRecords.length === 0)) {
    tbody.innerHTML = `<tr><td colspan="10" style="text-align:center;padding:2rem"><div class="spinner" style="display:inline-block"></div> Loading records...</td></tr>`;
  }

  try {
    const [evalData, stats, rosterData] = await Promise.all([
      apiGetEvaluationRecords({ search, subject }),
      apiGetSummaryStats(),
      apiGetStudentsRoster()
    ]);
    currentGradebookRecords = evalData.records || [];
    allRosterStudents = rosterData.students || [];

    renderGradebookTable(currentGradebookRecords, stats);
    renderRosterTable(allRosterStudents);
  } catch (err) {
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="10" style="text-align:center;color:#b91c1c;padding:2rem">Failed to load gradebook: ${escapeHtml(err.message)}</td></tr>`;
    }
  }
}

function switchGradebookTab(tab) {
  const tabs = ['records', 'roster', 'charts'];
  tabs.forEach(t => {
    const btn = document.getElementById(`gb-tab-${t}`) || document.getElementById(`btn-gb-tab-${t}`);
    const pane = document.getElementById(`gb-pane-${t}`) || document.getElementById(`gb-panel-${t}`);
    if (btn) {
      btn.classList.toggle('active', t === tab);
    }
    if (pane) {
      pane.style.display = (t === tab) ? 'block' : 'none';
      pane.classList.toggle('active', t === tab);
    }
  });
  if (tab === 'charts' && typeof renderGradebookDistChart === 'function') {
    renderGradebookDistChart(currentGradebookRecords);
  }
}

function handleRosterFilterChange() {
  clearTimeout(rosterFilterTimer);
  rosterFilterTimer = setTimeout(() => {
    const q = (document.getElementById('roster-search-input')?.value || '').trim().toLowerCase();
    if (!q) {
      renderRosterTable(allRosterStudents);
      return;
    }
    const filtered = allRosterStudents.filter(s =>
      (s.full_name && s.full_name.toLowerCase().includes(q)) ||
      (s.username && s.username.toLowerCase().includes(q)) ||
      (s.student_id && s.student_id.toLowerCase().includes(q)) ||
      (s.department && s.department.toLowerCase().includes(q)) ||
      (s.email && s.email.toLowerCase().includes(q))
    );
    renderRosterTable(filtered);
  }, 200);
}

function quickEvaluateForStudent(studentName, studentId) {
  try {
    sessionStorage.setItem('evalai_prefill_student', JSON.stringify({
      student_name: studentName || '',
      student_id: studentId || ''
    }));
  } catch (e) {}

  const nameInput = document.getElementById('text-student-name');
  if (nameInput && typeof switchEvalTab === 'function') {
    switchEvalTab('text');
    nameInput.value = studentName;
    nameInput.focus();
    const notif = document.getElementById('gradebook-alerts');
    if (notif) {
      notif.innerHTML = `<div class="alert alert-success">Switched to Evaluation form for <strong>${escapeHtml(studentName)} (${escapeHtml(studentId)})</strong>.</div>`;
    }
    return;
  }
  window.location.href = 'teacher-dashboard.html?tab=text';
}

function quickViewStudentTranscript(studentId) {
  const lookupInput = document.getElementById('student-lookup-input');
  if (lookupInput && typeof loadStudentMarks === 'function') {
    lookupInput.value = studentId;
    loadStudentMarks(studentId);
    return;
  }
  window.location.href = `student-dashboard.html?roll=${encodeURIComponent(studentId)}`;
}

function handleGradebookFilterChange() {
  clearTimeout(gradebookFilterTimer);
  gradebookFilterTimer = setTimeout(loadGradebookRecords, 250);
}

async function confirmDeleteRecord(recordId) {
  if (!confirm('Are you sure you want to delete this student evaluation record? This action cannot be undone.')) {
    return;
  }

  try {
    await apiDeleteEvaluation(recordId);
    loadGradebookRecords();
    const user = getCurrentUser();
    if (user.role === 'student') {
      loadStudentMarks(user.student_id || user.username);
    } else {
      const curInput = document.getElementById('student-lookup-input')?.value.trim();
      if (curInput) loadStudentMarks(curInput);
    }
  } catch (err) {
    alert('Delete failed: ' + err.message);
  }
}

function viewRecordDetails(recordId) {
  const matchFn = r => String(r.id) === String(recordId) || String(r.numeric_id) === String(recordId);
  const found = (currentGradebookRecords && currentGradebookRecords.find(matchFn)) ||
                (currentLoadedStudentReport && currentLoadedStudentReport.records?.find(matchFn));
  if (found) {
    openStudentDetailModal(found);
  } else {
    // Fetch directly
    apiGetEvaluationRecords({ limit: 500 }).then(data => {
      const match = data.records?.find(matchFn);
      if (match) openStudentDetailModal(match);
    }).catch(() => {});
  }
}

function downloadRecordPdf(recordId) {
  const matchFn = r => String(r.id) === String(recordId) || String(r.numeric_id) === String(recordId);
  const found = (currentGradebookRecords && currentGradebookRecords.find(matchFn)) ||
                (currentLoadedStudentReport && currentLoadedStudentReport.records?.find(matchFn));
  if (found) {
    triggerPdfExport({
      student_name: found.student_name,
      exam_title: `${found.subject_name || 'Subject'} • ${found.exam_title || 'Exam'}`,
      results: found.detailed_results || found.results || [],
      summary: found.summary || {
        total_obtained: found.total_obtained,
        total_max: found.total_max,
        overall_percentage: found.percentage,
        overall_grade: found.grade,
        overall_category: found.category,
        overall_feedback: found.feedback || ''
      }
    });
  }
}

function exportGradebookCsv() {
  if (!currentGradebookRecords.length) {
    alert('No records to export.');
    return;
  }
  triggerCsvExport(currentGradebookRecords);
}

/* ================================================================
   AUTO-PERSISTENCE HELPER FOR EVALUATION PIPELINE
   ================================================================ */
async function autoSaveEvaluationRecord(payload) {
  try {
    const user = getCurrentUser();
    payload.teacher_username = user.role === 'teacher' ? user.username : 'teacher';
    await apiSaveEvaluation(payload);
    
    // Background refresh
    loadGradebookRecords();
    const curLookup = document.getElementById('student-lookup-input')?.value.trim();
    if (curLookup && (curLookup.toLowerCase() === String(payload.student_name).toLowerCase() || curLookup.toLowerCase() === String(payload.student_id).toLowerCase())) {
      loadStudentMarks(curLookup);
    }
  } catch (err) {
    console.warn('Auto-save notice:', err);
  }
}

/* ================================================================
   AUTH GATEWAY CONTROLLER (DEDICATED FULL-SCREEN LOGIN / SIGNUP)
   ================================================================ */
function setGatewayAuthTab(tabName) {
  document.querySelectorAll('.auth-card-tab').forEach(btn => {
    btn.classList.toggle('active', btn.id === `tab-btn-${tabName}`);
  });

  const panes = ['student', 'teacher', 'signup'];
  panes.forEach(p => {
    const el = document.getElementById(`gateway-pane-${p}`);
    if (el) el.style.display = p === tabName ? 'block' : 'none';
  });

  const alerts = document.getElementById('gateway-alerts');
  if (alerts) alerts.innerHTML = '';
}

function toggleGwRegFields(role) {
  const rollGroup = document.getElementById('gw-reg-roll-group');
  if (rollGroup) {
    rollGroup.style.display = role === 'student' ? 'block' : 'none';
  }
}

async function fillAndLogin(role, identifier, password) {
  setGatewayAuthTab(role);
  if (role === 'teacher') {
    const idEl = document.getElementById('gw-teacher-id');
    const pwEl = document.getElementById('gw-teacher-pw');
    if (idEl) idEl.value = identifier;
    if (pwEl) pwEl.value = password;
    await executeGatewayAuth('teacher', identifier, password, 'btn-gw-teacher', 'gw-teacher-spinner');
  } else {
    const idEl = document.getElementById('gw-student-id');
    const pwEl = document.getElementById('gw-student-pw');
    if (idEl) idEl.value = identifier;
    if (pwEl) pwEl.value = password;
    await executeGatewayAuth('student', identifier, password, 'btn-gw-student', 'gw-student-spinner');
  }
}

async function handleGatewayLogin(event, role) {
  event.preventDefault();
  const idInput = document.getElementById(role === 'teacher' ? 'gw-teacher-id' : 'gw-student-id');
  const pwInput = document.getElementById(role === 'teacher' ? 'gw-teacher-pw' : 'gw-student-pw');
  const btnId = role === 'teacher' ? 'btn-gw-teacher' : 'btn-gw-student';
  const spinId = role === 'teacher' ? 'gw-teacher-spinner' : 'gw-student-spinner';

  const identifier = idInput ? idInput.value.trim() : '';
  const password = pwInput ? pwInput.value.trim() : '';

  await executeGatewayAuth(role, identifier, password, btnId, spinId);
}

async function executeGatewayAuth(role, identifier, password, btnId, spinnerId) {
  const alerts = document.getElementById('gateway-alerts');
  const btn = document.getElementById(btnId);
  const spinner = document.getElementById(spinnerId);

  if (!identifier || !password) {
    if (alerts) alerts.innerHTML = '<div class="alert alert-error">Please fill in both fields.</div>';
    return;
  }

  if (alerts) alerts.innerHTML = '';
  if (btn) btn.disabled = true;
  if (spinner) spinner.style.display = 'inline-block';

  try {
    const res = await apiAuthLogin(identifier, password);
    if (res.success && res.user) {
      // Save authenticated session
      localStorage.setItem('evalai_active_user', JSON.stringify(res.user));
      unlockMainApplication(res.user);
    }
  } catch (err) {
    if (alerts) {
      alerts.innerHTML = `<div class="alert alert-error"><strong>Authentication Failed:</strong> ${escapeHtml(err.message || 'Invalid login credentials.')}</div>`;
    }
  } finally {
    if (btn) btn.disabled = false;
    if (spinner) spinner.style.display = 'none';
  }
}

async function handleGatewaySignup(event) {
  event.preventDefault();
  const alerts = document.getElementById('gateway-alerts');
  const role = document.getElementById('gw-reg-role').value;
  const fullName = document.getElementById('gw-reg-fullname').value.trim();
  const username = document.getElementById('gw-reg-username').value.trim();
  const studentId = document.getElementById('gw-reg-studentid')?.value.trim() || '';
  const department = document.getElementById('gw-reg-department')?.value.trim() || '';
  const email = document.getElementById('gw-reg-email')?.value.trim() || '';
  const password = document.getElementById('gw-reg-password').value.trim();
  const btn = document.getElementById('btn-gw-signup');
  const spinner = document.getElementById('gw-signup-spinner');

  if (!fullName || !username || !password) {
    if (alerts) alerts.innerHTML = '<div class="alert alert-error">Please fill in all required fields.</div>';
    return;
  }

  if (alerts) alerts.innerHTML = '';
  if (btn) btn.disabled = true;
  if (spinner) spinner.style.display = 'inline-block';

  try {
    const res = await apiAuthRegister({
      role,
      full_name: fullName,
      username,
      student_id: studentId || username,
      department,
      email,
      password
    });
    if (res.success && res.user) {
      localStorage.setItem('evalai_active_user', JSON.stringify(res.user));
      unlockMainApplication(res.user);
    }
  } catch (err) {
    if (alerts) alerts.innerHTML = `<div class="alert alert-error"><strong>Registration Failed:</strong> ${escapeHtml(err.message)}</div>`;
  } finally {
    if (btn) btn.disabled = false;
    if (spinner) spinner.style.display = 'none';
  }
}

function unlockMainApplication(user) {
  const gateway = document.getElementById('auth-gateway-page');
  const mainContent = document.getElementById('app-main-content');

  if (gateway) gateway.style.display = 'none';
  if (mainContent) mainContent.style.display = 'block';

  updateAuthUI();

  if (user.role === 'student') {
    const studentSec = document.getElementById('student-portal');
    if (studentSec) studentSec.scrollIntoView({ behavior: 'smooth' });
    loadStudentMarks(user.student_id || user.username);
  } else {
    const evalSec = document.getElementById('evaluate');
    if (evalSec) evalSec.scrollIntoView({ behavior: 'smooth' });
    loadGradebookRecords();
    loadStudentMarks('CS101');
  }
}

function handleLogout() {
  localStorage.removeItem('evalai_active_user');
  sessionStorage.removeItem('evalai_active_user');
  window.location.href = 'index.html?logged_out=1';
}

/* ================================================================
   INIT & WINDOW BINDINGS
   ================================================================ */
window.handleBookletModelSelect = handleBookletModelSelect;
window.clearBookletModelFile = clearBookletModelFile;
window.handleBookletStudentSelect = handleBookletStudentSelect;
window.clearBookletStudentFile = clearBookletStudentFile;
window.submitBookletEval = submitBookletEval;
window.clearBookletForm = clearBookletForm;
window.previewBookletMarksSchema = previewBookletMarksSchema;
window.previewClassMarksSchema = previewClassMarksSchema;
window.toggleModelInputMode = toggleModelInputMode;
window.handleModelFileSelect = handleModelFileSelect;
window.clearModelFileUpload = clearModelFileUpload;
window.handleClassModelSelect = handleClassModelSelect;
window.clearClassModelFile = clearClassModelFile;
window.handleClassStudentsSelect = handleClassStudentsSelect;
window.clearClassStudentsFiles = clearClassStudentsFiles;
window.submitClassBatchEval = submitClassBatchEval;
window.clearClassBatchForm = clearClassBatchForm;
window.submitTextEval = submitTextEval;
window.clearTextForm = clearTextForm;
window.submitOcrEval = submitOcrEval;
window.clearOcrForm = clearOcrForm;
window.submitBatchEval = submitBatchEval;
window.clearBatchForm = clearBatchForm;
window.quickLoginDemo = quickLoginDemo;
window.handleAuthSubmit = handleAuthSubmit;
window.handleRegisterSubmit = handleRegisterSubmit;
window.switchPortalView = switchPortalView;
window.scrollToGradebook = scrollToGradebook;
window.scrollToTop = scrollToTop;
window.loadStudentMarks = loadStudentMarks;
window.handleStudentLookupSubmit = handleStudentLookupSubmit;
window.exportStudentTranscriptCsv = exportStudentTranscriptCsv;
window.loadGradebookRecords = loadGradebookRecords;
window.handleGradebookFilterChange = handleGradebookFilterChange;
window.confirmDeleteRecord = confirmDeleteRecord;
window.viewRecordDetails = viewRecordDetails;
window.downloadRecordPdf = downloadRecordPdf;
window.exportGradebookCsv = exportGradebookCsv;
window.setGatewayAuthTab = setGatewayAuthTab;
window.toggleGwRegFields = toggleGwRegFields;
window.fillAndLogin = fillAndLogin;
window.handleGatewayLogin = handleGatewayLogin;
window.handleGatewaySignup = handleGatewaySignup;
window.handleLogout = handleLogout;
window.unlockMainApplication = unlockMainApplication;
window.switchGradebookTab = switchGradebookTab;
window.handleRosterFilterChange = handleRosterFilterChange;
window.quickEvaluateForStudent = quickEvaluateForStudent;
window.quickViewStudentTranscript = quickViewStudentTranscript;


/* ================================================================
   COURSE SYLLABUS KEY PRESET LOADER
   ================================================================ */
async function loadBdaPreset(target = 'booklet') {
  const alertId = target === 'class' ? 'class-batch-alerts' : 'booklet-alerts';
  try {
    showAlert(alertId, 'info', 'Loading Big Data Analytics (17CS61) Answer Key & Variable Marks Scheme...');
    const res = await apiGetNewFolderAnswerKey();
    if (!res.success) throw new Error('Failed to load answer key');

    const marksStr = '1A:8, 1B:7, 2A:7, 2B:3, 2C:5, 3A:6, 3B:6, 3C:3';
    if (target === 'class') {
      const subjEl = document.getElementById('class-subject-name');
      const examEl = document.getElementById('class-exam-title');
      const textEl = document.getElementById('class-model-text');
      const marksEl = document.getElementById('class-custom-marks');
      if (subjEl) subjEl.value = 'Big Data Analytics (17CS61)';
      if (examEl) examEl.value = 'Internal Assessment Examination';
      if (textEl) textEl.value = res.formatted_text;
      if (marksEl) marksEl.value = marksStr;
      clearClassModelFile();
      await previewClassMarksSchema();
    } else {
      const examEl = document.getElementById('booklet-exam-name');
      const textEl = document.getElementById('booklet-model-text');
      const marksEl = document.getElementById('booklet-custom-marks');
      if (examEl) examEl.value = 'Big Data Analytics (17CS61)';
      if (textEl) textEl.value = res.formatted_text;
      if (marksEl) marksEl.value = marksStr;
      clearBookletModelFile();
      await previewBookletMarksSchema();
    }
  } catch (err) {
    showAlert(alertId, 'error', err.message);
  }
}

window.loadBdaPreset = loadBdaPreset;
window.switchEvalTab = switchEvalTab;

window.addEventListener('DOMContentLoaded', () => {
  // If batch questions container exists on this page, initialize first question
  const batchContainer = document.getElementById('batch-questions-container');
  if (batchContainer && batchContainer.children.length === 0) {
    if (typeof addBatchQuestion === 'function') addBatchQuestion();
  }

  // Handle ?tab= query parameter on teacher-dashboard.html
  try {
    const params = new URLSearchParams(window.location.search);
    const tabParam = params.get('tab');
    if (tabParam) {
      switchEvalTab(tabParam);
    }

    const prefillRaw = sessionStorage.getItem('evalai_prefill_student');
    if (prefillRaw) {
      const prefill = JSON.parse(prefillRaw);
      const tName = document.getElementById('text-student-name');
      const bName = document.getElementById('booklet-student-name');
      const bRoll = document.getElementById('booklet-roll-no');
      if (tName && prefill.student_name) tName.value = prefill.student_name;
      if (bName && prefill.student_name) bName.value = prefill.student_name;
      if (bRoll && prefill.student_id) bRoll.value = prefill.student_id;
      sessionStorage.removeItem('evalai_prefill_student');
    }
  } catch (e) {}
});
