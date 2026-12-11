/**
 * ui.js
 * -----
 * Handles all DOM result rendering, animated SVG meters, breakdown charts,
 * Side-by-Side OCR Studio, and PDF/CSV export handlers.
 */

/* ── Grade & Color Helpers ──────────────────────────────────── */
function gradeClass(grade) {
  const map = { 'A+': 'ap', 'A': 'a', 'B': 'b', 'C': 'c', 'D': 'd' };
  return map[grade] || 'd';
}

function gradeColor(pct) {
  if (pct >= 90) return 'green';
  if (pct >= 75) return 'blue';
  if (pct >= 50) return 'yellow';
  return 'red';
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/* ── SVG Circular Score Meter ───────────────────────────────── */
const CIRC = 283;

function buildScoreDonut(pct, colorClass) {
  const offset = CIRC - (CIRC * pct / 100);
  return `
    <div class="score-donut">
      <svg viewBox="0 0 100 100" width="110" height="110">
        <circle class="score-track" cx="50" cy="50" r="45"/>
        <circle class="score-ring ${colorClass}" cx="50" cy="50" r="45"
                stroke-dasharray="${CIRC}"
                stroke-dashoffset="${CIRC}"
                data-offset="${offset}"
                id="score-ring-${Date.now()}"/>
      </svg>
      <div class="score-text">
        <div class="score-pct">${Math.round(pct)}%</div>
        <div class="score-label">Score</div>
      </div>
    </div>`;
}

function animateRings() {
  document.querySelectorAll('.score-ring[data-offset]').forEach(ring => {
    const target = parseFloat(ring.getAttribute('data-offset'));
    setTimeout(() => { ring.style.strokeDashoffset = target; }, 50);
    ring.removeAttribute('data-offset');
  });
}

/* ── Breakdown Bar ──────────────────────────────────────────── */
function buildBreakdownBar(label, value, colorClass) {
  return `
    <div class="breakdown-item">
      <div class="breakdown-row">
        <span class="breakdown-name">${label}</span>
        <span class="breakdown-val">${value.toFixed(1)}%</span>
      </div>
      <div class="breakdown-track">
        <div class="breakdown-fill ${colorClass}" data-width="${value}" style="width:0%"></div>
      </div>
    </div>`;
}

function animateBars() {
  document.querySelectorAll('.breakdown-fill[data-width]').forEach(bar => {
    const target = bar.getAttribute('data-width');
    setTimeout(() => { bar.style.width = target + '%'; }, 80);
    bar.removeAttribute('data-width');
  });
}

/* ── Keyword Chips with Synonyms ────────────────────────────── */
function buildKeywordSection(matched = [], missing = [], synonymMatched = []) {
  const matchChips = matched.map(k =>
    `<span class="keyword-chip matched">✓ ${escapeHtml(k)}</span>`).join('');
  const missChips = missing.map(k =>
    `<span class="keyword-chip missing">✗ ${escapeHtml(k)}</span>`).join('');
  const synChips = synonymMatched.map(s =>
    `<span class="keyword-chip syn">✦ ${escapeHtml(s)}</span>`).join('');

  return `
    <div class="keyword-section">
      ${matched.length ? `
        <div>
          <div class="keyword-group-title">Matched Concepts (${matched.length})</div>
          <div class="keyword-chips">${matchChips}</div>
        </div>` : ''}
      ${synonymMatched.length ? `
        <div style="margin-top:0.75rem">
          <div class="keyword-group-title">Recognized Synonyms (${synonymMatched.length})</div>
          <div class="keyword-chips">${synChips}</div>
        </div>` : ''}
      ${missing.length ? `
        <div style="margin-top:${matched.length || synonymMatched.length ? '0.75rem' : '0'}">
          <div class="keyword-group-title">Missing Concepts (${missing.length})</div>
          <div class="keyword-chips">${missChips}</div>
        </div>` : ''}
      ${!matched.length && !missing.length ? '<div style="font-size:0.82rem;color:var(--text-muted)">No keywords extracted.</div>' : ''}
    </div>`;
}

/* ── Actionable Pedagogical Feedback List ────────────────────── */
function buildFeedbackList(points = []) {
  if (!points || !points.length) return '';
  const listItems = points.map(p => `<li>${escapeHtml(p)}</li>`).join('');
  return `
    <div class="feedback-points-card">
      <div class="feedback-points-title">💡 Pedagogical Feedback & Improvement Points</div>
      <ul class="feedback-points-list">${listItems}</ul>
    </div>`;
}

/* ── Structured Question Answer Brief Card ──────────────────── */
function buildAnswerBriefCard(r) {
  const brief = r.answer_brief || {};
  const attended = r.attended !== undefined ? r.attended : !r.is_unattempted;
  const strengths = brief.strengths || '';
  const gaps = brief.gaps || '';
  const rationale = brief.marks_rationale || r.feedback || '';

  return `
    <div style="background:rgba(99,102,241,0.08);border:1px solid rgba(99,102,241,0.25);border-left:4px solid ${attended ? '#6366f1' : '#ef4444'};border-radius:10px;padding:0.9rem 1rem;margin-top:0.85rem">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;margin-bottom:0.55rem">
        <div style="font-size:0.8rem;font-weight:700;color:#a5b4fc;letter-spacing:0.03em;text-transform:uppercase">
          Evaluation Brief (${attended ? 'Attempted' : 'Unattempted'})
        </div>
        <span style="font-size:0.75rem;font-weight:700;padding:0.2rem 0.6rem;border-radius:99px;background:rgba(16,185,129,0.16);color:#6ee7b7;border:1px solid rgba(16,185,129,0.35)">
          Score: ${r.obtained_marks} / ${r.max_marks} Marks
        </span>
      </div>
      ${!attended ? `<div style="font-size:0.84rem;color:#fca5a5;margin-bottom:0.4rem">No written response was found for this question in the submitted script.</div>` : ''}
      ${strengths ? `
        <div style="font-size:0.82rem;color:#a7f3d0;line-height:1.45;margin-bottom:0.35rem">
          <strong>Covered Concepts:</strong> ${escapeHtml(strengths)}
        </div>` : ''}
      ${gaps ? `
        <div style="font-size:0.82rem;color:#fde68a;line-height:1.45;margin-bottom:0.35rem">
          <strong>Missing / To Improve:</strong> ${escapeHtml(gaps)}
        </div>` : ''}
      ${rationale ? `
        <div style="font-size:0.81rem;color:#cbd5e1;line-height:1.45;padding-top:0.35rem;border-top:1px solid rgba(255,255,255,0.08)">
          <strong>Marks Rationale:</strong> ${escapeHtml(rationale)}
        </div>` : ''}
    </div>`;
}

function buildScannedSheetGallery(pageImages = [], fullStudentText = '') {
  const hasImgs = Array.isArray(pageImages) && pageImages.length > 0;
  const hasFullText = Boolean(fullStudentText && fullStudentText.trim());
  if (!hasImgs && !hasFullText) return '';

  const wordCount = hasFullText ? fullStudentText.trim().split(/\s+/).filter(Boolean).length : 0;
  let out = '';

  if (hasImgs) {
    const thumbs = pageImages.map((p, idx) => `
      <div class="handwritten-thumb-card" onclick="openSheetLightbox(window._modalPageImages[${idx}].image, ${p.page || (idx + 1)})" title="Click to enlarge handwritten sheet page">
        <img src="${p.image}" alt="Answer Sheet Page ${p.page || (idx + 1)}" loading="lazy" />
        <div class="handwritten-thumb-cap">Page ${p.page || (idx + 1)} · Click to zoom</div>
      </div>
    `).join('');
    window._modalPageImages = pageImages;
    out += `
      <div class="handwritten-gallery">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem">
          <div style="font-family:var(--font-head);font-size:0.9rem;font-weight:700;color:#ffffff">
            Original Scanned Answer Script (${pageImages.length} Pages)
          </div>
          <span style="font-size:0.76rem;color:#38bdf8">Click any sheet to view full-resolution handwriting &amp; diagrams</span>
        </div>
        <div class="handwritten-thumbs">${thumbs}</div>
      </div>
    `;
  }

  if (hasFullText) {
    out += `
      <details class="handwritten-gallery" style="cursor:pointer">
        <summary style="font-family:var(--font-head);font-size:0.9rem;font-weight:700;color:#ffffff;list-style:none;display:flex;justify-content:space-between;align-items:center">
          <span>Complete Transcribed Answer Script (${wordCount} words across all answer pages)</span>
          <span style="font-size:0.75rem;color:#38bdf8;font-weight:600">Click to view</span>
        </summary>
        <div class="compare-pane-scroll" style="margin-top:0.75rem;background:rgba(15,23,42,0.85);padding:0.9rem 1rem;border-radius:8px;border:1px solid rgba(148,163,184,0.16)">${escapeHtml(fullStudentText)}</div>
      </details>
    `;
  }
  return out;
}

function openSheetLightbox(src, pageNum = 1) {
  let lb = document.getElementById('sheet-lightbox');
  if (lb) lb.remove();
  lb = document.createElement('div');
  lb.id = 'sheet-lightbox';
  lb.className = 'sheet-lightbox';
  lb.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;width:92vw;max-width:1100px;margin-bottom:0.75rem">
      <div style="color:#ffffff;font-family:var(--font-head);font-weight:700">Scanned Answer Sheet — Page ${pageNum}</div>
      <button type="button" class="btn btn-ghost btn-sm" onclick="closeSheetLightbox()" style="color:#fff;border-color:rgba(255,255,255,0.25)">Close ✕</button>
    </div>
    <img src="${src}" alt="Scanned Sheet Page ${pageNum}" />
  `;
  lb.addEventListener('click', (e) => {
    if (e.target === lb) closeSheetLightbox();
  });
  document.body.appendChild(lb);
}

function closeSheetLightbox() {
  const lb = document.getElementById('sheet-lightbox');
  if (lb) lb.remove();
}

/* ── Single Result Card ─────────────────────────────────────── */
function renderSingleResult(container, result, options = {}) {
  const {
    studentName = '',
    examName    = '',
    showOcrText = false,
    ocrText     = '',
    ocrEngine   = '',
    ocrConf     = 0,
    exportPayload = null
  } = options;

  const pct = result.percentage || 0;
  const color = gradeColor(pct);
  const gc = gradeClass(result.grade);
  const bd = result.breakdown || {};
  const kw = result.keywords || {};
  const fbDetails = result.feedback_details || [];

  const titleParts = [];
  if (studentName) titleParts.push(escapeHtml(studentName));
  if (examName)    titleParts.push(escapeHtml(examName));
  const titleStr = titleParts.join(' — ') || 'Evaluation Result';

  // Store for export buttons
  window._lastEvaluationData = exportPayload || {
    student_name: studentName,
    exam_title: examName,
    result: result
  };

  container.innerHTML = `
    <div class="result-card">
      <div class="result-head">
        <div class="result-head-title">📊 ${titleStr}</div>
        <span class="grade-pill ${gc}">Grade ${escapeHtml(result.grade)} — ${escapeHtml(result.category)}</span>
        ${result.scoring_method
          ? `<span class="method-tag">🧠 ${escapeHtml(result.scoring_method)}</span>`
          : ''}
      </div>

      <div class="result-body">
        ${showOcrText && ocrText ? `
          <div style="margin-bottom:1.25rem">
            <div class="breakdown-title" style="margin-bottom:0.5rem">✍️ OCR Extracted & Verified Text</div>
            <div class="ocr-extracted">${escapeHtml(ocrText)}</div>
            <div class="ocr-meta">
              <span class="ocr-badge">Engine: ${escapeHtml(ocrEngine)}</span>
              <span class="ocr-badge">Confidence: ${ocrConf}%</span>
              <span class="ocr-badge">CV Enhanced: Yes</span>
            </div>
          </div>
          <div class="result-divider"></div>` : ''}

        <!-- Score + Marks -->
        <div class="result-score-row">
          ${buildScoreDonut(pct, color)}
          <div class="result-info">
            <div class="result-marks">
              ${result.obtained_marks} <span>/ ${result.max_marks}</span>
            </div>
            <div class="result-cat" style="color:${color === 'green' ? 'var(--green)' : color === 'blue' ? 'var(--primary)' : color === 'yellow' ? 'var(--amber)' : 'var(--red)'}">
              ${escapeHtml(result.category)}
            </div>
            <div class="result-feedback">${escapeHtml(result.feedback)}</div>
          </div>
        </div>

        <!-- Detailed Answer Brief & Feedback Points -->
        ${buildAnswerBriefCard(result)}
        ${buildFeedbackList(fbDetails)}

        <div class="result-divider"></div>

        <!-- Breakdown -->
        <div class="result-breakdown">
          <div class="breakdown-title">Multi-Dimensional Score Breakdown</div>
          ${buildBreakdownBar('Semantic Similarity', bd.cosine_similarity || 0, 'primary')}
          ${buildBreakdownBar('Keyword Coverage', bd.keyword_coverage || 0, 'cyan')}
          ${buildBreakdownBar('Length Adequacy', bd.length_adequacy || 0, 'amber')}
        </div>

        <div class="result-divider"></div>

        <!-- Keywords -->
        ${buildKeywordSection(kw.matched || [], kw.missing || [], kw.synonym_matched || [])}

        <div class="result-divider"></div>

        <!-- Export Actions -->
        <div class="export-actions-row">
          <button class="btn btn-export-pdf" onclick="triggerPdfExport()">
            📄 Download PDF Scorecard
          </button>
          <button class="btn btn-export-csv" onclick="triggerCsvExport()">
            📊 Download CSV Gradebook
          </button>
          <button class="btn btn-secondary" onclick="triggerTxtExport()">
            📝 Text Report
          </button>
        </div>

      </div>
    </div>`;

  requestAnimationFrame(() => {
    animateRings();
    animateBars();
  });
}

/* ── Side-by-Side OCR Studio Preview ────────────────────────── */
function renderOcrStudio(container, ocrData, onConfirm) {
  const previewImg = ocrData.preview_image;
  const extractedText = ocrData.extracted_text || '';
  const conf = ocrData.confidence || 0;
  const engine = ocrData.engine || 'OCR';
  const segments = ocrData.segments || [];

  container.innerHTML = `
    <div class="ocr-studio-box">
      <div class="ocr-studio-header">
        <div class="ocr-studio-title">
          <span>🔍</span> Side-by-Side OCR Verification Studio
        </div>
        <div class="ocr-meta">
          <span class="ocr-badge">Engine: ${escapeHtml(engine)}</span>
          <span class="ocr-badge">Confidence: ${conf}%</span>
          <span class="ocr-badge">OpenCV Enhanced</span>
        </div>
      </div>

      <div class="ocr-studio-grid">
        <!-- Left: Scanned Image Preview -->
        <div class="ocr-studio-pane">
          <div class="studio-pane-label">📸 Scanned Document (CV-Enhanced)</div>
          <div class="studio-img-container">
            ${previewImg ? `<img src="${previewImg}" alt="Document Preview" class="studio-img" />` : '<div class="no-img">No preview available</div>'}
          </div>
        </div>

        <!-- Right: Editable Extracted Text -->
        <div class="ocr-studio-pane">
          <div class="studio-pane-label">
            ✏️ Extracted Text (Verify & Edit Before Grading)
          </div>
          <textarea id="studio-editable-text" class="studio-textarea" rows="12">${escapeHtml(extractedText)}</textarea>
          
          ${segments.length > 1 ? `
            <div class="segments-bar">
              <span style="font-size:0.75rem;color:var(--text-muted)">Detected Questions:</span>
              ${segments.map(s => `<button type="button" class="btn-segment" onclick="insertSegmentText('${escapeHtml(s.text.replace(/'/g, "\\'"))}')">${escapeHtml(s.question_id)}</button>`).join('')}
            </div>
          ` : ''}
          
          <div style="display:flex;justify-content:space-between;align-items:center;margin-top:0.75rem">
            <span style="font-size:0.78rem;color:var(--text-muted)" id="studio-word-count">${extractedText.split(/\s+/).filter(Boolean).length} words</span>
            <button type="button" class="btn btn-primary" id="btn-studio-confirm">
              ✓ Confirm & Evaluate Answer
            </button>
          </div>
        </div>
      </div>
    </div>
  `;

  const textarea = document.getElementById('studio-editable-text');
  if (textarea) {
    textarea.addEventListener('input', () => {
      const words = textarea.value.trim().split(/\s+/).filter(Boolean).length;
      const countEl = document.getElementById('studio-word-count');
      if (countEl) countEl.innerText = `${words} words`;
    });
  }

  const confirmBtn = document.getElementById('btn-studio-confirm');
  if (confirmBtn && onConfirm) {
    confirmBtn.onclick = () => {
      const finalVal = textarea ? textarea.value.trim() : extractedText;
      onConfirm(finalVal);
    };
  }
}

function insertSegmentText(text) {
  const textarea = document.getElementById('studio-editable-text');
  if (textarea) {
    textarea.value = text;
    const words = text.trim().split(/\s+/).filter(Boolean).length;
    const countEl = document.getElementById('studio-word-count');
    if (countEl) countEl.innerText = `${words} words`;
  }
}

/* ── Batch Result ──────────────────────────────────────────── */
function renderBatchResults(container, data, studentName, examName) {
  const summary = data.summary || {};
  const results = data.results || [];
  const pct = summary.overall_percentage || 0;
  const gc = gradeClass(summary.overall_grade);

  window._lastEvaluationData = {
    student_name: studentName,
    exam_title: examName,
    results: results,
    summary: summary
  };

  const qRows = results.map((r, i) => {
    const qPct = r.percentage || 0;
    return `
      <div class="batch-q-result">
        <span class="bqr-num">Q${i+1}</span>
        <span class="bqr-q">${escapeHtml(r.question || '')}</span>
        <div class="bqr-bar">
          <div class="bqr-track">
            <div class="bqr-fill" data-width="${qPct}" style="width:0%"></div>
          </div>
        </div>
        <div style="text-align:right;flex-shrink:0">
          <div class="bqr-marks">${r.obtained_marks} / ${r.max_marks}</div>
          <div class="bqr-pct">${qPct.toFixed(1)}%
            <span class="grade-pill ${gradeClass(r.grade)}" style="margin-left:4px;font-size:0.68rem;padding:0.15rem 0.6rem">
              ${escapeHtml(r.grade)}
            </span>
          </div>
        </div>
      </div>`;
  }).join('');

  const headerParts = [];
  if (studentName) headerParts.push(escapeHtml(studentName));
  if (examName)    headerParts.push(escapeHtml(examName));

  container.innerHTML = `
    <div class="batch-summary">
      <div>
        <div class="batch-sum-score">${pct.toFixed(1)}<span>%</span></div>
        <div style="font-size:0.78rem;color:var(--text-dim);margin-top:0.25rem">Overall Score</div>
      </div>
      <div class="batch-sum-info">
        <div class="batch-sum-grade grade-pill ${gc}" style="display:inline-block;margin-bottom:0.5rem">
          Grade ${escapeHtml(summary.overall_grade)} — ${escapeHtml(summary.overall_category)}
        </div>
        <div class="batch-sum-sub">${summary.total_obtained} / ${summary.total_max} marks across ${summary.num_questions} questions</div>
        ${headerParts.length ? `<div class="batch-sum-sub" style="margin-top:0.3rem">${headerParts.join(' — ')}</div>` : ''}
        ${summary.scoring_method ? `<div style="margin-top:0.5rem"><span class="method-tag" style="background:rgba(79,70,229,.2)">🧠 ${escapeHtml(summary.scoring_method)}</span></div>` : ''}
      </div>
    </div>
    <div class="batch-q-results">${qRows}</div>
    
    <div class="export-actions-row" style="margin-top:1.5rem">
      <button class="btn btn-export-pdf" onclick="triggerPdfExport()">
        📄 Download PDF Exam Scorecard
      </button>
      <button class="btn btn-export-csv" onclick="triggerCsvExport()">
        📊 Export Class Gradebook (CSV)
      </button>
      <button class="btn btn-secondary" onclick="triggerTxtExport()">
        📝 Plain-Text Report
      </button>
    </div>
  `;

  requestAnimationFrame(() => {
    document.querySelectorAll('.bqr-fill[data-width]').forEach(el => {
      const w = el.getAttribute('data-width');
      setTimeout(() => { el.style.width = w + '%'; }, 80);
      el.removeAttribute('data-width');
    });
  });
}

/* ── Full Booklet Result Studio ────────────────────────────── */
function renderBookletResults(container, data) {
  const summary = data.summary || {};
  const results = data.results || [];
  const pct = summary.overall_percentage || 0;
  const gc = gradeClass(summary.overall_grade);
  const studentName = data.student_name || 'Student';
  const examTitle = data.exam_title || 'Exam Booklet';
  const modelOcr = data.model_ocr || {};
  const studentOcr = data.student_ocr || {};

  window._lastEvaluationData = {
    student_name: studentName,
    exam_title: examTitle,
    results: results,
    summary: summary
  };

  const questionCards = results.map((r, i) => {
    const qPct = r.percentage || 0;
    const qGc = gradeClass(r.grade);
    const bd = r.breakdown || {};
    const kw = r.keywords || {};
    const fbList = r.feedback_details || [];
    const isUnattempted = r.is_unattempted || (!r.student_answer && qPct === 0);
    const modelWc = r.model_answer ? String(r.model_answer).trim().split(/\s+/).filter(Boolean).length : 0;
    const studWc = r.student_answer ? String(r.student_answer).trim().split(/\s+/).filter(Boolean).length : 0;

    return `
      <div class="booklet-q-card ${isUnattempted ? 'unattempted' : ''}">
        <div class="booklet-q-header" onclick="this.parentElement.classList.toggle('collapsed')">
          <div style="display:flex;align-items:center;gap:0.75rem">
            <span class="booklet-q-badge">${escapeHtml(r.question || 'Q' + (i+1))}</span>
            <span class="grade-pill ${qGc}">${isUnattempted ? 'Unattempted' : `Grade ${escapeHtml(r.grade)}`}</span>
          </div>
          <div style="display:flex;align-items:center;gap:1.5rem">
            <div style="text-align:right">
              <span class="booklet-q-marks">${r.obtained_marks} / ${r.max_marks} marks</span>
              <span style="font-size:0.8rem;color:var(--text-muted);margin-left:6px">(${qPct.toFixed(1)}%)</span>
            </div>
            <span class="booklet-accordion-arrow">▼</span>
          </div>
        </div>

        <div class="booklet-q-body">
          ${buildFullCompareToggle(r.model_answer, r.student_answer, 'No model answer provided', '(No written response recorded for this question)')}

          <!-- Multi-dimensional Breakdown -->
          <div style="margin-top:1rem">
            <div class="breakdown-title" style="margin-bottom:0.4rem">Evaluation Breakdown</div>
            ${buildBreakdownBar('Semantic Similarity', bd.cosine_similarity || 0, 'primary')}
            ${buildBreakdownBar('Keyword Coverage', bd.keyword_coverage || 0, 'cyan')}
            ${buildBreakdownBar('Length Adequacy', bd.length_adequacy || 0, 'amber')}
          </div>

          <!-- Keywords -->
          ${buildKeywordSection(kw.matched || [], kw.missing || [], kw.synonym_matched || [])}

          <!-- Structured Per-Question Answer Brief & Feedback -->
          ${buildAnswerBriefCard(r)}
          ${buildFeedbackList(fbList)}
        </div>
      </div>
    `;
  }).join('');

  container.innerHTML = `
    <div class="booklet-result-wrapper">
      <!-- Booklet Overview Header Card -->
      <div class="batch-summary">
        <div>
          <div class="batch-sum-score">${pct.toFixed(1)}<span>%</span></div>
          <div style="font-size:0.78rem;color:var(--text-dim);margin-top:0.25rem">Booklet Grade Score</div>
        </div>
        <div class="batch-sum-info">
          <div class="batch-sum-grade grade-pill ${gc}" style="display:inline-block;margin-bottom:0.5rem">
            Grade ${escapeHtml(summary.overall_grade)} — ${escapeHtml(summary.overall_category)}
          </div>
          <div class="batch-sum-sub"><b>${escapeHtml(studentName)}</b> &bull; ${escapeHtml(examTitle)}</div>
          <div class="batch-sum-sub" style="margin-top:0.25rem">
            Total Score: <b>${summary.total_obtained} / ${summary.total_max} marks</b> across <b>${results.length} questions evaluated</b>
          </div>
          
          <div style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-top:0.6rem">
            ${summary.scoring_method ? `<span class="method-tag">${escapeHtml(summary.scoring_method)}</span>` : ''}
            ${studentOcr.confidence ? `<span class="ocr-badge">Student OCR: ${studentOcr.confidence}%</span>` : ''}
            ${modelOcr.confidence ? `<span class="ocr-badge">Model OCR: ${modelOcr.confidence}%</span>` : ''}
          </div>
        </div>
      </div>

      ${buildScannedSheetGallery(data.page_images || [], data.full_student_text || '')}

      <!-- Action Export Buttons -->
      <div class="export-actions-row" style="margin:1.25rem 0">
        <button class="btn btn-export-pdf" onclick="triggerPdfExport()">
          Download Full Booklet PDF Scorecard
        </button>
        <button class="btn btn-export-csv" onclick="triggerCsvExport()">
          Export Class Gradebook (CSV)
        </button>
        <button class="btn btn-secondary" onclick="triggerTxtExport()">
          Text Summary
        </button>
      </div>

      <!-- Question Cards List -->
      <div class="booklet-questions-list">
        ${questionCards}
      </div>
    </div>
  `;

  requestAnimationFrame(() => {
    document.querySelectorAll('.breakdown-fill[data-width]').forEach(bar => {
      const target = bar.getAttribute('data-width');
      setTimeout(() => { bar.style.width = target + '%'; }, 80);
      bar.removeAttribute('data-width');
    });
  });
}

/* ── Class / Multi-Student Evaluation Results ──────────────── */
function renderClassBatchResults(container, data) {
  const cs = data.class_summary || {};
  const students = data.students || [];
  const examTitle = data.exam_title || cs.exam_title || 'Class Exam';

  window._currentClassData = data;
  window._lastEvaluationData = {
    student_name: examTitle,
    exam_title: examTitle,
    results: students.map(s => ({
      question: s.student_name,
      obtained_marks: s.total_obtained,
      max_marks: s.total_max,
      percentage: s.percentage,
      grade: s.grade,
      category: s.category,
      feedback: s.overall_feedback
    })),
    summary: {
      total_obtained: students.reduce((acc, s) => acc + s.total_obtained, 0),
      total_max: students.reduce((acc, s) => acc + s.total_max, 0),
      overall_percentage: cs.class_average_pct,
      overall_grade: cs.class_average_pct >= 75 ? 'A' : (cs.class_average_pct >= 60 ? 'B' : 'C'),
      overall_category: 'Class Summary',
      overall_feedback: `Evaluated ${students.length} student answer sheets. Class average: ${cs.class_average_pct}%.`,
      scoring_method: 'ML Scorer Ensemble'
    }
  };

  const studentRows = students.map((st, i) => {
    const gc = gradeClass(st.grade);
    const results = st.results || [];
    
    // Build mini-pills for each question
    const qPills = results.slice(0, 15).map((r, qidx) => {
      const isUn = r.is_unattempted || (!r.student_answer && (r.percentage || 0) === 0);
      const pillClass = isUn ? 'unattempted' : (r.percentage >= 75 ? 'high' : (r.percentage >= 50 ? 'med' : 'low'));
      const qLabel = r.question || `Q${qidx + 1}`;
      return `<span class="class-q-score-pill ${pillClass}" title="${escapeHtml(qLabel)}: ${r.obtained_marks}/${r.max_marks} marks">${escapeHtml(qLabel)}: <b>${r.obtained_marks}/${r.max_marks}</b></span>`;
    }).join('') + (results.length > 15 ? `<span class="class-q-score-pill" style="background:#e2e8f0">+${results.length - 15} more</span>` : '');

    return `
      <tr class="class-student-row" data-name="${escapeHtml(st.student_name.toLowerCase())}">
        <td style="font-weight:700;color:var(--text-muted)">${i + 1}</td>
        <td>
          <div style="font-weight:700;color:#ffffff">${escapeHtml(st.student_name)}</div>
          <div style="font-size:0.75rem;color:#94a3b8">${escapeHtml(st.filename || '')}</div>
          ${st.segmentation_warning ? `<div style="font-size:0.75rem;color:#fbbf24;margin-top:0.25rem">⚠ ${escapeHtml(st.segmentation_warning)}</div>` : ''}
        </td>
        <td>
          <div style="font-weight:700;font-size:0.95rem;color:#ffffff">${st.total_obtained} / ${st.total_max}</div>
          <div style="font-size:0.75rem;color:#94a3b8">${st.questions_count || results.length} Qs</div>
        </td>
        <td>
          <span style="font-weight:700;font-size:0.95rem">${st.percentage.toFixed(1)}%</span>
        </td>
        <td>
          <span class="grade-pill ${gc}">${escapeHtml(st.grade)}</span>
        </td>
        <td style="max-width:320px">
          <div class="class-q-pills-container">
            ${qPills || '<span style="color:var(--text-muted);font-size:0.75rem">No question details</span>'}
          </div>
        </td>
        <td>
          <button type="button" class="btn-view-brief" onclick="openClassStudentModal(${i})">
            Compare Answers
          </button>
        </td>
      </tr>
    `;
  }).join('');

  container.innerHTML = `
    <div class="class-dashboard-wrapper">
      <!-- Top Stat Widgets -->
      <div class="class-stats-grid">
        <div class="stat-widget">
          <div class="stat-val">${cs.total_students || students.length}</div>
          <div class="stat-label">Students Graded</div>
        </div>
        <div class="stat-widget">
          <div class="stat-val">${(cs.class_average_pct || 0).toFixed(1)}%</div>
          <div class="stat-label">Class Average</div>
        </div>
        <div class="stat-widget">
          <div class="stat-val" style="color:#10b981">${(cs.highest_pct || 0).toFixed(1)}%</div>
          <div class="stat-label">Top Score</div>
        </div>
        <div class="stat-widget">
          <div class="stat-val" style="color:#6366f1">${(cs.pass_rate_pct || 100).toFixed(1)}%</div>
          <div class="stat-label">Pass Rate (&ge;40%)</div>
        </div>
      </div>

      <!-- Action Bar -->
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1rem;margin-bottom:0.75rem">
        <div style="font-family:var(--font-head);font-size:1.1rem;font-weight:700;color:#ffffff">
          📋 Individual Student Marksheet & Per-Question Marks
        </div>
        <div style="display:flex;gap:0.75rem;align-items:center">
          <input class="form-input" style="padding:0.45rem 0.8rem;font-size:0.8rem;width:200px" placeholder="Filter student name…" oninput="filterClassTable(this.value)" />
          <button type="button" class="btn btn-export-csv" onclick="triggerCsvExport()">
            📊 Export Class Gradebook (CSV)
          </button>
        </div>
      </div>

      <!-- Class Table -->
      <div class="class-table-wrapper">
        <table class="class-table">
          <thead>
            <tr>
              <th>#</th>
              <th>Student Name</th>
              <th>Total Marks</th>
              <th>Percentage</th>
              <th>Grade</th>
              <th>Per-Question Marks Breakdown</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody id="class-table-body">
            ${studentRows}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function filterClassTable(query) {
  const q = (query || '').toLowerCase().trim();
  document.querySelectorAll('.class-student-row').forEach(row => {
    const name = row.getAttribute('data-name') || '';
    row.style.display = name.includes(q) ? '' : 'none';
  });
}

/* ── Individual Class Batch Student Modal Brief ───────────────── */
function openClassStudentModal(studentIndex) {
  const data = window._currentClassData;
  if (!data || !data.students || !data.students[studentIndex]) return;

  const st = data.students[studentIndex];
  openStudentDetailModal({
    ...st,
    subject_name: data.exam_title || 'Class Examination',
    exam_title: data.exam_title || 'Examination'
  });
}

function closeStudentDetailModal() {
  const modal = document.getElementById('student-detail-modal');
  if (modal) modal.style.display = 'none';
  closeSheetLightbox();
}

function toggleInlineOcrEdit(idx) {
  const box = document.getElementById(`inline-ocr-edit-${idx}`);
  if (box) {
    box.style.display = box.style.display === 'none' ? 'block' : 'none';
  }
}

async function rescoreQuestionInModal(idx) {
  if (!currentModalItem) return;
  const results = currentModalItem.results || currentModalItem.detailed_results || [];
  const q = results[idx];
  const ta = document.getElementById(`inline-ocr-textarea-${idx}`);
  const btn = document.getElementById(`inline-rescore-btn-${idx}`);
  if (!q || !ta) return;

  const newText = ta.value.trim();
  if (!newText) {
    alert('Please enter the student written answer text before re-evaluating.');
    return;
  }

  if (btn) { btn.disabled = true; btn.textContent = 'Re-evaluating...'; }
  try {
    const res = await apiEvaluate(
      q.question || '',
      q.model_answer || currentModalItem.model_answer || '',
      newText,
      parseFloat(q.max_marks) || 10.0
    );
    const updated = res.result || res;
    results[idx] = {
      ...q,
      ...updated,
      student_answer: newText,
      model_answer: q.model_answer || ''
    };
    const newTotal = results.reduce((acc, r) => acc + (parseFloat(r.obtained_marks) || 0), 0);
    const newMax = results.reduce((acc, r) => acc + (parseFloat(r.max_marks) || 0), 0);
    const newPct = newMax > 0 ? Math.round((newTotal / newMax) * 1000) / 10 : 0;
    const newGrade = newPct >= 90 ? 'A+' : (newPct >= 75 ? 'A' : (newPct >= 60 ? 'B' : (newPct >= 40 ? 'C' : 'D')));
    currentModalItem.total_obtained = Math.round(newTotal * 100) / 100;
    currentModalItem.total_max = newMax;
    currentModalItem.percentage = newPct;
    currentModalItem.grade = newGrade;
    if (currentModalItem.summary) {
      currentModalItem.summary.total_obtained = currentModalItem.total_obtained;
      currentModalItem.summary.total_max = newMax;
      currentModalItem.summary.overall_percentage = newPct;
      currentModalItem.summary.overall_grade = newGrade;
    }
    openStudentDetailModal(currentModalItem);
  } catch (err) {
    alert('Re-evaluation failed: ' + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Save & Re-Evaluate Question'; }
  }
}

/* ── Export Triggers ────────────────────────────────────────── */
async function triggerPdfExport() {
  if (!window._lastEvaluationData) return;
  try {
    const blob = await apiExportPdf(window._lastEvaluationData);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Scorecard_${(window._lastEvaluationData.student_name || 'Student').replace(/\s+/g, '_')}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    alert('Failed to generate PDF: ' + err.message);
  }
}

async function triggerCsvExport() {
  if (!window._lastEvaluationData) return;
  try {
    const blob = await apiExportCsv(window._lastEvaluationData);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Gradebook_${(window._lastEvaluationData.student_name || 'Class').replace(/\s+/g, '_')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    alert('Failed to generate CSV: ' + err.message);
  }
}

async function triggerTxtExport() {
  if (!window._lastEvaluationData) return;
  try {
    const blob = await apiExportReport(window._lastEvaluationData);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Evaluation_${(window._lastEvaluationData.student_name || 'Report').replace(/\s+/g, '_')}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    alert('Failed to download report: ' + err.message);
  }
}

/* ── Alert Helper ──────────────────────────────────────────── */
function showAlert(containerId, type, message) {
  const el = document.getElementById(containerId);
  if (!el) return;
  const icons = { info: 'ℹ️', success: '✅', error: '❌', warning: '⚠️' };
  el.innerHTML = `
    <div class="alert alert-${type}">
      <span class="alert-icon">${icons[type] || 'ℹ️'}</span>
      <div>${message}</div>
    </div>`;
}

function clearAlert(containerId) {
  const el = document.getElementById(containerId);
  if (el) el.innerHTML = '';
}

/* ── Marks Schema Table Preview & Interactive Editor ────────── */
function renderMarksSchemaTable(containerId, questions, onMarksUpdate) {
  const container = document.getElementById(containerId);
  if (!container) return;

  if (!questions || questions.length === 0) {
    container.style.display = 'none';
    container.innerHTML = '';
    return;
  }

  const rowsHtml = questions.map((q, idx) => {
    const isDetected = q.detected_from_paper;
    const tag = isDetected
      ? '<span class="marks-detected-tag">✨ Auto-Detected</span>'
      : '<span class="marks-custom-tag">⚙️ Custom / Fallback</span>';

    const qid = q.question_id || ('Q' + (idx + 1));

    return `
      <tr id="${containerId}-row-${idx}">
        <td style="font-weight:700;color:#a5b4fc;width:75px">
          ${escapeHtml(qid)}
        </td>
        <td style="max-width:300px;line-height:1.35">
          <div style="font-size:0.8rem;color:#e2e8f0">${escapeHtml(q.preview_text || q.text || 'Question ' + (idx + 1))}</div>
        </td>
        <td style="width:125px;text-align:center">
          ${tag}
        </td>
        <td style="width:140px;text-align:right">
          <div style="display:flex;align-items:center;justify-content:flex-end;gap:4px">
            <input
              type="number"
              class="marks-schema-input"
              data-qid="${escapeHtml(qid)}"
              data-idx="${idx}"
              value="${q.max_marks}"
              min="0.5"
              max="100"
              step="0.5"
              oninput="handleSchemaMarkInput(this, '${containerId}')"
              onchange="handleSchemaMarkInput(this, '${containerId}')"
              style="width:65px;padding:0.25rem 0.4rem;font-size:0.85rem;font-weight:700;text-align:right;background:rgba(15,23,42,0.9);color:#ffffff;border:1.5px solid rgba(99,102,241,0.5);border-radius:6px"
            />
            <span style="font-size:0.75rem;font-weight:600;color:#94a3b8">Marks</span>
            <button type="button" class="btn btn-danger btn-sm" style="padding:0.15rem 0.35rem;font-size:0.7rem;margin-left:4px" title="Remove question" onclick="removeSchemaQuestionRow(this, '${containerId}')">✕</button>
          </div>
        </td>
      </tr>
    `;
  }).join('');

  const totalMarks = questions.reduce((sum, q) => sum + (parseFloat(q.max_marks) || 0), 0);

  container.style.display = 'block';
  container.innerHTML = `
    <div style="margin-top:0.75rem;background:rgba(15,23,42,0.75);border:1px solid rgba(99,102,241,0.35);border-radius:var(--r-md);padding:1rem;box-shadow:0 8px 24px rgba(0,0,0,0.25)">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.65rem;flex-wrap:wrap;gap:0.5rem">
        <div>
          <span style="font-size:0.92rem;font-weight:700;color:#ffffff">📋 Variable Question Marks & Weightage (<span id="${containerId}-qcount">${questions.length}</span> Questions)</span>
          <div style="font-size:0.76rem;color:#94a3b8">Each question can carry different marks. Edit any mark below before grading.</div>
        </div>
        <div style="display:flex;gap:0.5rem">
          <button type="button" class="btn btn-secondary btn-sm" style="padding:0.25rem 0.6rem;font-size:0.75rem" onclick="addSchemaQuestionRow('${containerId}')">➕ Add Question</button>
          <button type="button" class="btn btn-ghost btn-sm" style="padding:0.25rem 0.5rem;font-size:0.75rem" onclick="document.getElementById('${containerId}').style.display='none'">✕ Hide</button>
        </div>
      </div>

      <div class="marks-schema-table-wrapper" style="max-height:280px;overflow-y:auto">
        <table class="marks-schema-table" id="${containerId}-table">
          <thead>
            <tr>
              <th>Question ID</th>
              <th>Question / Topic</th>
              <th style="text-align:center">Source</th>
              <th style="text-align:right">Max Marks</th>
            </tr>
          </thead>
          <tbody id="${containerId}-tbody">
            ${rowsHtml}
          </tbody>
        </table>
      </div>

      <div class="marks-total-bar" id="${containerId}-total-bar" style="margin-top:0.65rem;padding:0.55rem 0.85rem;background:rgba(99,102,241,0.16);border:1px solid rgba(99,102,241,0.3);border-radius:var(--r-sm);display:flex;justify-content:space-between;align-items:center">
        <span style="font-size:0.85rem;font-weight:600;color:#c7d2fe">Total Configured Paper Marks:</span>
        <b id="${containerId}-total-val" style="font-size:1rem;color:#ffffff">${totalMarks.toFixed(1)} Marks</b>
      </div>
    </div>
  `;

  // Initialize input state
  handleSchemaMarkInput(null, containerId);
}

function addSchemaQuestionRow(containerId) {
  const tbody = document.getElementById(`${containerId}-tbody`);
  if (!tbody) return;

  const rows = tbody.querySelectorAll('tr');
  const nextIdx = rows.length + 1;
  const qid = `Q${nextIdx}`;
  const defaultM = 10;

  const tr = document.createElement('tr');
  tr.id = `${containerId}-row-${nextIdx}`;
  tr.innerHTML = `
    <td style="font-weight:700;color:var(--text-dark);width:70px">
      ${qid}
    </td>
    <td style="max-width:300px;line-height:1.3">
      <div style="font-size:0.8rem;color:var(--text-body)">Question ${nextIdx} (Added)</div>
    </td>
    <td style="width:120px;text-align:center">
      <span class="marks-custom-tag">⚙️ Custom</span>
    </td>
    <td style="width:130px;text-align:right">
      <div style="display:flex;align-items:center;justify-content:flex-end;gap:4px">
        <input
          type="number"
          class="marks-schema-input"
          data-qid="${qid}"
          data-idx="${nextIdx - 1}"
          value="${defaultM}"
          min="0.5"
          max="100"
          step="0.5"
          oninput="handleSchemaMarkInput(this, '${containerId}')"
          onchange="handleSchemaMarkInput(this, '${containerId}')"
          style="width:65px;padding:0.25rem 0.4rem;font-size:0.85rem;font-weight:700;text-align:right;border:1.5px solid var(--primary-light);border-radius:4px"
        />
        <span style="font-size:0.75rem;font-weight:600;color:var(--text-muted)">Marks</span>
        <button type="button" class="btn btn-danger btn-sm" style="padding:0.15rem 0.35rem;font-size:0.7rem;margin-left:4px" title="Remove question" onclick="removeSchemaQuestionRow(this, '${containerId}')">✕</button>
      </div>
    </td>
  `;
  tbody.appendChild(tr);

  const countEl = document.getElementById(`${containerId}-qcount`);
  if (countEl) countEl.textContent = rows.length + 1;

  handleSchemaMarkInput(null, containerId);
}

function removeSchemaQuestionRow(btn, containerId) {
  const row = btn.closest('tr');
  if (row) {
    row.remove();
    const tbody = document.getElementById(`${containerId}-tbody`);
    const countEl = document.getElementById(`${containerId}-qcount`);
    if (tbody && countEl) {
      countEl.textContent = tbody.querySelectorAll('tr').length;
    }
    handleSchemaMarkInput(null, containerId);
  }
}

function handleSchemaMarkInput(input, containerId) {
  const container = document.getElementById(containerId);
  if (!container) return;

  const inputs = container.querySelectorAll('.marks-schema-input');
  let total = 0;
  const customMap = {};

  inputs.forEach(inp => {
    const qid = inp.getAttribute('data-qid');
    const val = parseFloat(inp.value) || 0;
    total += val;
    customMap[qid] = val;
  });

  const totalEl = document.getElementById(`${containerId}-total-val`);
  if (totalEl) {
    totalEl.textContent = total.toFixed(1) + ' Marks';
  }

  // Update custom marks string input
  const mapStr = Object.entries(customMap).map(([k, v]) => `${k}:${v}`).join(', ');
  if (containerId.includes('booklet')) {
    window._bookletCustomMarksMap = customMap;
    const customInput = document.getElementById('booklet-custom-marks');
    if (customInput) {
      customInput.value = mapStr;
    }
  } else if (containerId.includes('class')) {
    window._classCustomMarksMap = customMap;
    const customInput = document.getElementById('class-custom-marks');
    if (customInput) {
      customInput.value = mapStr;
    }
  }
}

/* ================================================================
   STUDENT DETAIL MODAL
   ================================================================ */
let currentModalItem = null;

function openStudentDetailModal(item) {
  if (!item) return;
  currentModalItem = item;

  let modal = document.getElementById('student-detail-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'modal-backdrop';
    modal.id = 'student-detail-modal';
    modal.style.display = 'none';
    modal.innerHTML = `
      <div class="modal-content modal-lg">
        <div class="modal-header">
          <div>
            <div class="modal-title" id="modal-student-name" style="color:#ffffff;font-size:1.2rem;font-weight:700">Student Breakdown</div>
            <div class="modal-sub" id="modal-exam-title" style="color:#94a3b8;font-size:0.85rem">Subject Assessment Details</div>
          </div>
          <div style="display:flex;align-items:center;gap:0.75rem">
            <span class="grade-pill" id="modal-grade-pill">Grade A</span>
            <button type="button" class="modal-close-btn" onclick="closeStudentDetailModal()">✕</button>
          </div>
        </div>
        <div class="modal-body" id="modal-student-body">
          <div style="text-align:center;padding:2rem;color:#94a3b8">Loading question breakdown...</div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-ghost" onclick="closeStudentDetailModal()">Close</button>
          <button type="button" class="btn btn-primary" id="modal-export-pdf-btn">📄 Download PDF Report</button>
        </div>
      </div>
    `;
    document.body.appendChild(modal);
  }

  const sName = item.student_name || 'Student';
  const sId = item.student_id ? ` (Roll: ${item.student_id})` : '';
  const subj = item.subject_name ? `${item.subject_name} • ` : '';
  const exam = item.exam_title || 'Examination';
  const pct = item.percentage != null ? item.percentage : 0;
  const grade = item.grade || 'A';
  const cat = item.category || 'Evaluated';

  const nameEl = document.getElementById('modal-student-name');
  if (nameEl) nameEl.textContent = sName + sId;

  const titleEl = document.getElementById('modal-exam-title');
  if (titleEl) titleEl.textContent = `${subj}${exam}`;
  
  const pill = document.getElementById('modal-grade-pill');
  if (pill) {
    pill.className = `grade-pill grade-${gradeClass(grade)}`;
    pill.textContent = `Grade ${grade} — ${cat} (${Math.round(pct)}%)`;
  }

  const results = item.results || item.detailed_results || [];
  const body = document.getElementById('modal-student-body');
  if (body) {
    if (!results.length) {
      body.innerHTML = `
        <div class="alert alert-info">
          <div>
            <strong>Evaluation Summary:</strong> Total Marks: ${item.total_obtained || 0} / ${item.total_max || 10} (${pct}%).<br/>
            <strong>Feedback:</strong> ${escapeHtml(item.feedback || item.overall_feedback || 'Assessment evaluated and recorded.')}
          </div>
        </div>`;
    } else {
      let html = `
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.75rem;margin-bottom:1.1rem;background:rgba(255,255,255,0.05);padding:0.85rem 1.1rem;border-radius:var(--r-md);border:1px solid rgba(255,255,255,0.1)">
          <div style="display:flex;gap:1.25rem;align-items:center;flex-wrap:wrap">
            <div>
              <div style="font-size:0.72rem;color:#94a3b8;text-transform:uppercase;letter-spacing:0.04em">Total Score Evaluated</div>
              <b style="font-size:1.15rem;color:#6ee7b7">${item.total_obtained != null ? item.total_obtained : 0} / ${item.total_max || 0} Marks (${pct}%)</b>
            </div>
          </div>
          <div style="font-size:0.82rem;color:#cbd5e1">
            <b>${results.length}</b> Questions &bull; <b>${escapeHtml(item.scoring_method || 'ML Ensemble')}</b>
          </div>
        </div>

        ${buildScannedSheetGallery(item.page_images || [], item.full_student_text || '')}

        <div style="background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.08);border-radius:var(--r-md);padding:0.85rem 1rem;margin-bottom:1.25rem;overflow-x:auto">
          <div style="font-family:var(--font-head);font-size:0.88rem;font-weight:700;color:#ffffff;margin-bottom:0.6rem">
            Per-Question Marks Summary
          </div>
          <table class="class-table" style="width:100%;font-size:0.82rem">
            <thead>
              <tr>
                <th>Question</th>
                <th>Marks Scored</th>
                <th>Score %</th>
                <th>Grade</th>
              </tr>
            </thead>
            <tbody>
              ${results.map((q, idx) => {
                const qid = q.question_id || `Q${idx + 1}`;
                const qMarks = q.obtained_marks != null ? q.obtained_marks : 0;
                const qMax = q.max_marks != null ? q.max_marks : 10;
                const qPct = q.percentage != null ? q.percentage : (qMax ? (qMarks / qMax) * 100 : 0);
                const qGrade = q.grade || 'A';
                return `
                  <tr>
                    <td style="font-weight:700;color:#a5b4fc">${escapeHtml(qid)}</td>
                    <td style="color:#6ee7b7;font-weight:700">${qMarks} / ${qMax}</td>
                    <td style="color:#f1f5f9">${Number(qPct).toFixed(1)}%</td>
                    <td><span class="grade-pill ${gradeClass(qGrade)}" style="font-size:0.7rem;padding:0.15rem 0.55rem">Grade ${escapeHtml(qGrade)}</span></td>
                  </tr>`;
              }).join('')}
            </tbody>
          </table>
        </div>
        <div style="display:flex;flex-direction:column;gap:1.1rem">`;

      results.forEach((q, idx) => {
        const qid = q.question_id || `Q${idx + 1}`;
        const qText = q.question || `Question ${idx + 1}`;
        const qMarks = q.obtained_marks != null ? q.obtained_marks : 0;
        const qMax = q.max_marks != null ? q.max_marks : 10;
        const qGrade = q.grade || 'A';
        const bd = q.breakdown || {};
        const kw = q.keywords || {};
        const modelWc = q.model_answer ? String(q.model_answer).trim().split(/\s+/).filter(Boolean).length : 0;
        const studWc = q.student_answer ? String(q.student_answer).trim().split(/\s+/).filter(Boolean).length : 0;

        html += `
          <div class="q-card" id="modal-q-card-${idx}" style="border:1px solid rgba(255,255,255,0.1);border-radius:var(--r-md);padding:1.25rem;background:rgba(15,23,42,0.7)">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;margin-bottom:0.75rem;border-bottom:1px solid rgba(255,255,255,0.08);padding-bottom:0.6rem">
              <div style="font-weight:700;color:#ffffff;font-family:var(--font-head);font-size:0.95rem;flex:1">
                <span style="color:var(--primary-light)">${escapeHtml(qid)}:</span> ${escapeHtml(qText.replace(new RegExp('^' + qid.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ':\\s*', 'i'), ''))}
              </div>
              <div style="display:flex;align-items:center;gap:0.5rem;flex-shrink:0">
                <button type="button" class="btn btn-ghost btn-sm" onclick="toggleInlineOcrEdit(${idx})" style="font-size:0.74rem;padding:0.25rem 0.6rem">Edit &amp; Re-Score</button>
                <span class="grade-pill ${gradeClass(qGrade)}">Grade ${escapeHtml(qGrade)}</span>
                <b style="font-size:1rem;color:#ffffff">${qMarks} / ${qMax}</b>
              </div>
            </div>

            ${buildFullCompareToggle(q.model_answer, q.student_answer, '—', '(No written response detected)')}

            <div id="inline-ocr-edit-${idx}" class="inline-ocr-edit-box" style="display:none">
              <label class="form-label" style="font-size:0.78rem;margin-bottom:0.35rem">Verify or correct student's written answer text for ${escapeHtml(qid)}:</label>
              <textarea id="inline-ocr-textarea-${idx}" class="form-textarea" rows="5" style="font-size:0.84rem">${escapeHtml(q.student_answer || '')}</textarea>
              <div style="display:flex;justify-content:flex-end;gap:0.5rem;margin-top:0.5rem">
                <button type="button" class="btn btn-ghost btn-sm" onclick="toggleInlineOcrEdit(${idx})">Cancel</button>
                <button type="button" class="btn btn-primary btn-sm" id="inline-rescore-btn-${idx}" onclick="rescoreQuestionInModal(${idx})">Save &amp; Re-Evaluate Question</button>
              </div>
            </div>

            ${buildAnswerBriefCard(q)}

            <div style="display:grid;grid-template-columns:repeat(3, 1fr);gap:0.75rem;margin-top:0.85rem">
              <div style="background:rgba(255,255,255,0.04);padding:0.55rem;border-radius:8px;text-align:center;font-size:0.78rem;border:1px solid rgba(255,255,255,0.08)">
                <span style="color:#94a3b8;font-size:0.72rem">Semantic Similarity</span>
                <div style="font-weight:700;color:#818cf8;font-size:0.95rem">${bd.cosine_similarity != null ? bd.cosine_similarity + '%' : '—'}</div>
              </div>
              <div style="background:rgba(255,255,255,0.04);padding:0.55rem;border-radius:8px;text-align:center;font-size:0.78rem;border:1px solid rgba(255,255,255,0.08)">
                <span style="color:#94a3b8;font-size:0.72rem">Keyword Match</span>
                <div style="font-weight:700;color:#22d3ee;font-size:0.95rem">${bd.keyword_coverage != null ? bd.keyword_coverage + '%' : '—'}</div>
              </div>
              <div style="background:rgba(255,255,255,0.04);padding:0.55rem;border-radius:8px;text-align:center;font-size:0.78rem;border:1px solid rgba(255,255,255,0.08)">
                <span style="color:#94a3b8;font-size:0.72rem">Length Adequacy</span>
                <div style="font-weight:700;color:#34d399;font-size:0.95rem">${bd.length_adequacy != null ? bd.length_adequacy + '%' : '—'}</div>
              </div>
            </div>

            ${buildKeywordSection(kw.matched || [], kw.missing || [], kw.synonym_matched || [])}
          </div>
        `;
      });
      html += `</div>`;
      body.innerHTML = html;
    }
  }

  // Setup PDF download button
  const pdfBtn = document.getElementById('modal-export-pdf-btn');
  if (pdfBtn) {
    pdfBtn.onclick = () => {
      triggerPdfExport({
        student_name: sName,
        exam_title: `${subj}${exam}`,
        results: results,
        summary: item.summary || {
          total_obtained: item.total_obtained || 0,
          total_max: item.total_max || 0,
          overall_percentage: pct,
          overall_grade: grade,
          overall_category: cat,
          overall_feedback: item.feedback || item.overall_feedback || ''
        }
      });
    };
  }

  modal.style.display = 'flex';
}

function closeStudentDetailModal() {
  const modal = document.getElementById('student-detail-modal');
  if (modal) modal.style.display = 'none';
  closeSheetLightbox();
}

function toggleInlineOcrEdit(idx) {
  const box = document.getElementById(`inline-ocr-edit-${idx}`);
  if (box) {
    box.style.display = box.style.display === 'none' ? 'block' : 'none';
  }
}

async function rescoreQuestionInModal(idx) {
  if (!currentModalItem) return;
  const results = currentModalItem.results || currentModalItem.detailed_results || [];
  const q = results[idx];
  const ta = document.getElementById(`inline-ocr-textarea-${idx}`);
  const btn = document.getElementById(`inline-rescore-btn-${idx}`);
  if (!q || !ta) return;

  const newText = ta.value.trim();
  if (!newText) {
    alert('Please enter the student written answer text before re-evaluating.');
    return;
  }

  if (btn) { btn.disabled = true; btn.textContent = 'Re-evaluating...'; }
  try {
    const res = await apiEvaluate(
      q.question || '',
      q.model_answer || currentModalItem.model_answer || '',
      newText,
      parseFloat(q.max_marks) || 10.0
    );
    const updated = res.result || res;
    results[idx] = {
      ...q,
      ...updated,
      student_answer: newText,
      model_answer: q.model_answer || ''
    };
    const newTotal = results.reduce((acc, r) => acc + (parseFloat(r.obtained_marks) || 0), 0);
    const newMax = results.reduce((acc, r) => acc + (parseFloat(r.max_marks) || 0), 0);
    const newPct = newMax > 0 ? Math.round((newTotal / newMax) * 1000) / 10 : 0;
    const newGrade = newPct >= 90 ? 'A+' : (newPct >= 75 ? 'A' : (newPct >= 60 ? 'B' : (newPct >= 40 ? 'C' : 'D')));
    currentModalItem.total_obtained = Math.round(newTotal * 100) / 100;
    currentModalItem.total_max = newMax;
    currentModalItem.percentage = newPct;
    currentModalItem.grade = newGrade;
    if (currentModalItem.summary) {
      currentModalItem.summary.total_obtained = currentModalItem.total_obtained;
      currentModalItem.summary.total_max = newMax;
      currentModalItem.summary.overall_percentage = newPct;
      currentModalItem.summary.overall_grade = newGrade;
    }
    openStudentDetailModal(currentModalItem);
  } catch (err) {
    alert('Re-evaluation failed: ' + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Save & Re-Evaluate Question'; }
  }
}

/* ================================================================
   STUDENT MULTI-SUBJECT PORTAL RENDERER
   ================================================================ */
let studentChartInstance = null;

function renderStudentMultiSubjectPortal(report) {
  if (!report) return;

  const sName = report.student_name || 'Student';
  const sId = report.student_id || 'ID_N/A';
  const dept = report.department || 'Computer Science & Engineering';
  const email = report.email || `${sId.toLowerCase()}@student.edu`;
  const records = report.records || [];
  const avgPct = report.overall_average_pct != null ? report.overall_average_pct : 0;
  const grade = report.overall_grade || 'A';

  // 1. Profile banner updates (support both old and new layout element IDs)
  const nameEl = document.getElementById('student-view-name') || document.getElementById('sp-student-name');
  if (nameEl) nameEl.textContent = sName;

  const idEl = document.getElementById('student-view-id') || document.getElementById('sp-student-id');
  if (idEl) idEl.textContent = `Roll: ${sId}`;

  const deptEl = document.getElementById('student-view-dept') || document.getElementById('sp-department');
  if (deptEl) deptEl.textContent = dept;

  const emailEl = document.getElementById('sp-email');
  if (emailEl) emailEl.textContent = email;

  const avatarEl = document.getElementById('student-avatar-letter');
  if (avatarEl) {
    const initials = sName.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2) || '🎓';
    avatarEl.textContent = initials;
  }

  const overviewCard = document.getElementById('student-overview-card');
  if (overviewCard) overviewCard.style.display = 'block';

  const subHeader = document.getElementById('student-subjects-header');
  if (subHeader) subHeader.style.display = 'flex';

  const countBadge = document.getElementById('subject-count-badge');
  if (countBadge) countBadge.textContent = records.length;

  // 2. KPI metrics
  const totSubjEl = document.getElementById('kpi-total-subjects') || document.getElementById('sp-total-subjects');
  if (totSubjEl) totSubjEl.textContent = `${report.total_subjects_count || records.length || 0}`;

  const avgScoreEl = document.getElementById('kpi-avg-score') || document.getElementById('sp-avg-pct');
  if (avgScoreEl) avgScoreEl.textContent = `${avgPct}%`;

  const cgpaEl = document.getElementById('kpi-cgpa');
  if (cgpaEl) cgpaEl.textContent = `${(avgPct / 10).toFixed(2)} / 10.0`;

  const topSubjEl = document.getElementById('kpi-top-subject') || document.getElementById('sp-top-subject');
  if (topSubjEl) topSubjEl.textContent = report.top_subject ? report.top_subject.split('(')[0].trim() : 'N/A';

  const topScoreEl = document.getElementById('kpi-top-score');
  if (topScoreEl && report.top_subject && report.top_subject.includes('(')) {
    topScoreEl.textContent = report.top_subject.split('(')[1].replace(')', '');
  }

  // 3. Multi-Subject Cards Grid
  const container = document.getElementById('student-subjects-container');
  if (container) {
    if (!records.length) {
      container.innerHTML = `
        <div style="grid-column:1/-1;background:rgba(255,255,255,0.03);border-radius:var(--r-lg);padding:3rem 2rem;text-align:center;border:1.5px dashed rgba(255,255,255,0.12)">
          <div style="font-size:3rem;margin-bottom:0.75rem">📚</div>
          <div style="font-weight:700;font-size:1.1rem;color:#ffffff">No Evaluated Subjects Recorded Yet</div>
          <div style="font-size:0.85rem;color:var(--text-dim);margin-top:0.35rem">
            Once your course instructors evaluate your answer sheets, all subject scorecards will automatically appear here.
          </div>
        </div>`;
    } else {
      const subjectIcons = {
        'machine learning': '🤖',
        'big data': '📊',
        'data structures': '🌲',
        'operating systems': '⚙️',
        'computer networks': '🌐',
        'database': '💾',
        'artificial intelligence': '🧠',
        'software engineering': '📐',
        'cloud computing': '☁️',
        'math': '📐'
      };

      let cardsHtml = '';
      records.forEach((rec, idx) => {
        const subjName = rec.subject_name || 'Subject Assessment';
        const examTitle = rec.exam_title || 'Examination';
        const obt = rec.total_obtained != null ? rec.total_obtained : 0;
        const maxM = rec.total_max != null ? rec.total_max : 10;
        const pct = rec.percentage != null ? rec.percentage : 0;
        const g = rec.grade || 'A';
        const cat = rec.category || 'Evaluated';
        const fb = rec.feedback || 'Answer sheet evaluated with AI model.';
        const dateStr = rec.created_at ? rec.created_at.split(' ')[0] : 'Recent';

        // Select matching icon
        let icon = '📖';
        for (const [key, ic] of Object.entries(subjectIcons)) {
          if (subjName.toLowerCase().includes(key)) {
            icon = ic;
            break;
          }
        }

        cardsHtml += `
          <div class="subject-mark-card">
            <div class="subject-card-header">
              <div class="subject-title-group">
                <div class="subject-icon-box">${icon}</div>
                <div>
                  <h4 class="subject-name-h4">${escapeHtml(subjName)}</h4>
                  <div class="subject-exam-tag">${escapeHtml(examTitle)} • <span style="color:#94a3b8">${dateStr}</span></div>
                </div>
              </div>
              <span class="subject-grade-badge grade-${gradeClass(g)}">Grade ${g}</span>
            </div>

            <div class="subject-card-body">
              <div class="subject-score-row">
                <div>
                  <div style="font-size:0.75rem;color:var(--text-muted);text-transform:uppercase;letter-spacing:0.04em">Marks Scored</div>
                  <div class="subject-score-big">${obt} <span>/ ${maxM}</span></div>
                </div>
                <div style="text-align:right">
                  <div style="font-size:0.75rem;color:var(--text-muted);text-transform:uppercase;letter-spacing:0.04em">Percentage</div>
                  <div style="font-size:1.4rem;font-weight:800;color:var(--primary);font-family:var(--font-head)">${pct}%</div>
                </div>
              </div>

              <!-- Visual Progress Bar -->
              <div>
                <div style="display:flex;justify-content:space-between;font-size:0.75rem;color:var(--text-muted);margin-bottom:0.25rem">
                  <span>Performance Tier</span>
                  <span><b>${cat}</b></span>
                </div>
                <div class="subject-progress-track">
                  <div class="subject-progress-fill" style="width:${pct}%"></div>
                </div>
              </div>

              <!-- Teacher Feedback block -->
              <div class="subject-feedback-box">
                "${escapeHtml(fb)}"
              </div>
            </div>

            <div class="subject-card-footer">
              <button type="button" class="btn-card-breakdown" onclick="viewRecordDetails(${rec.id})">
                <span>🔍</span> Breakdown
              </button>
              <a href="student-reviews.html" class="btn-card-pdf" style="color:#fcd34d;border-color:rgba(245,158,11,0.35);background:rgba(245,158,11,0.12);text-decoration:none;" title="Request Marks Re-evaluation from Teacher">
                <span>✍️</span> Request Review
              </a>
              <button type="button" class="btn-card-pdf" onclick="downloadRecordPdf(${rec.id})" title="Download PDF Scorecard">
                📄 PDF
              </button>
            </div>
          </div>
        `;
      });

      container.innerHTML = cardsHtml;
    }
  }

  // 4. Marksheet Table
  const tbody = document.getElementById('student-summary-table-body');
  if (tbody) {
    if (!records.length) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:1.5rem">No records available</td></tr>`;
    } else {
      tbody.innerHTML = records.map(r => `
        <tr>
          <td><b>${escapeHtml(r.subject_name)}</b></td>
          <td><span style="font-size:0.78rem;color:var(--text-muted)">${escapeHtml(r.exam_title)}</span></td>
          <td><b>${r.total_obtained} / ${r.total_max}</b></td>
          <td><span style="font-weight:700;color:var(--primary)">${r.percentage}%</span></td>
          <td><span class="subject-grade-badge grade-${gradeClass(r.grade)}" style="padding:0.15rem 0.5rem;font-size:0.72rem">Grade ${r.grade}</span></td>
          <td>
            <button type="button" class="btn-table-action" onclick="viewRecordDetails(${r.id})">View</button>
            <button type="button" class="btn-table-action" onclick="downloadRecordPdf(${r.id})">PDF</button>
          </td>
        </tr>
      `).join('');
    }
  }

  // 5. Chart.js Multi-Subject Comparison Bar Chart
  renderStudentSubjectsChart(records);
}

function renderStudentSubjectsChart(records) {
  const canvas = document.getElementById('student-subjects-chart');
  if (!canvas || typeof Chart === 'undefined') return;

  if (studentChartInstance) {
    studentChartInstance.destroy();
    studentChartInstance = null;
  }

  if (!records || !records.length) return;

  const labels = records.map(r => r.subject_name || 'Subject');
  const percentages = records.map(r => r.percentage || 0);
  const colors = percentages.map(p => p >= 90 ? '#10b981' : p >= 80 ? '#6366f1' : p >= 70 ? '#06b6d4' : '#f59e0b');

  const ctx = canvas.getContext('2d');
  studentChartInstance = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Subject Score (%)',
        data: percentages,
        backgroundColor: colors,
        borderRadius: 6,
        borderSkipped: false,
        barPercentage: 0.55
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => `Score: ${ctx.raw}%`
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          max: 100,
          ticks: {
            stepSize: 20,
            color: '#94a3b8',
            callback: (v) => `${v}%`,
            font: { size: 11 }
          },
          grid: {
            color: 'rgba(255,255,255,0.06)'
          }
        },
        x: {
          ticks: {
            color: '#cbd5e1',
            font: { size: 11, weight: '600' }
          },
          grid: { display: false }
        }
      }
    }
  });
}

/* ================================================================
   TEACHER GRADEBOOK RENDERER (Aligned to 8-col Records & 7-col Roster)
   ================================================================ */
let gradebookChartInstance = null;

function renderGradebookTable(records = [], stats = null) {
  const realRecords = records.filter(r => !r.is_pending);
  if (stats) {
    const totEvals = document.getElementById('gb-total-evals');
    if (totEvals) totEvals.textContent = `${stats.total_evaluations || realRecords.length || 0}`;

    const avgP = document.getElementById('gb-avg-score') || document.getElementById('gb-avg-pct');
    if (avgP) avgP.textContent = `${stats.overall_average_percentage || 0}%`;

    const distCount = realRecords.filter(r => r.grade === 'A+' || r.grade === 'A').length;
    const distRate = realRecords.length ? Math.round((distCount / realRecords.length) * 100) : 0;
    const topRateEl = document.getElementById('gb-top-grade-pct');
    if (topRateEl) topRateEl.textContent = `${distRate}%`;

    const totSub = document.getElementById('gb-total-subjects');
    if (totSub) totSub.textContent = `${stats.total_subjects || (stats.subjects_list ? stats.subjects_list.length : 0)}`;

    const select = document.getElementById('gb-subject-filter');
    if (select && stats.subjects_list) {
      const curVal = select.value;
      select.innerHTML = '<option value="all">📚 All Subjects</option>' +
        stats.subjects_list.map(s => `<option value="${escapeHtml(s)}">${escapeHtml(s)}</option>`).join('');
      if (curVal) select.value = curVal;
    }
  }

  const badgeCount = document.getElementById('badge-records-count');
  if (badgeCount) badgeCount.textContent = records.length;

  const tbody = document.getElementById('gradebook-table-body');
  if (!tbody) return;

  if (!records.length) {
    tbody.innerHTML = `
      <tr>
        <td colspan="8" style="text-align:center;padding:3rem 1.5rem;color:#94a3b8">
          <div style="font-size:2rem;margin-bottom:0.5rem">📂</div>
          <div style="font-weight:700;color:#ffffff">No Evaluation Records Found</div>
          <div style="font-size:0.8rem;margin-top:0.25rem">Run a typed, OCR, booklet, or cross-check evaluation to record student marks.</div>
        </td>
      </tr>`;
    return;
  }

  tbody.innerHTML = records.map((r, idx) => {
    const dateStr = r.created_at ? String(r.created_at).split(' ')[0] : '—';
    const isPending = !!r.is_pending;

    const marksHtml = isPending ? `<span style="color:#94a3b8;font-style:italic">— / 10</span>` : `<b style="color:#ffffff">${r.total_obtained} / ${r.total_max}</b>`;
    const pctHtml = isPending ? `<span style="color:#94a3b8;font-size:0.8rem">Pending</span>` : `<b style="color:#a5b4fc">${r.percentage}%</b>`;
    const gradeHtml = isPending
      ? `<span class="grade-pill b" style="font-size:0.72rem;padding:0.15rem 0.55rem">⏳ Ready</span>`
      : `<span class="grade-pill ${gradeClass(r.grade)}" style="font-size:0.72rem;padding:0.15rem 0.55rem">Grade ${escapeHtml(r.grade)}</span>`;

    const actionsHtml = isPending
      ? `<button type="button" class="btn-table-action" onclick="window.location.href='teacher-dashboard.html'">⚡ Evaluate</button>`
      : `
          <button type="button" class="btn-table-action view" onclick="viewRecordDetails(${r.id})" title="Inspect Q&A Answer Briefs">🔍 Briefs</button>
          <button type="button" class="btn-table-action" onclick="downloadRecordPdf(${r.id})" title="Download PDF Scorecard">📄 PDF</button>
          <button type="button" class="btn-table-action delete" onclick="confirmDeleteRecord(${r.id})" title="Delete record">🗑</button>
        `;

    return `
      <tr>
        <td style="color:#94a3b8;font-size:0.8rem">#${idx + 1}</td>
        <td>
          <div style="font-weight:700;color:#ffffff">${escapeHtml(r.student_name)}</div>
          <div style="font-size:0.75rem;color:#94a3b8">Roll: ${escapeHtml(r.student_id || '—')}</div>
        </td>
        <td>
          <div style="font-weight:600;color:#f1f5f9">${escapeHtml(r.subject_name)}</div>
          <div style="font-size:0.75rem;color:#94a3b8">${escapeHtml(r.exam_title)}</div>
        </td>
        <td>${marksHtml}</td>
        <td>${pctHtml}</td>
        <td>${gradeHtml}</td>
        <td style="font-size:0.8rem;color:#94a3b8">${escapeHtml(dateStr)}</td>
        <td style="white-space:nowrap">${actionsHtml}</td>
      </tr>
    `;
  }).join('');

  renderGradebookDistChart(records);
}

function renderGradebookDistChart(records = []) {
  const canvas = document.getElementById('gradebook-dist-chart');
  if (!canvas || typeof Chart === 'undefined') return;
  if (gradebookChartInstance) {
    gradebookChartInstance.destroy();
    gradebookChartInstance = null;
  }

  const counts = { 'A+': 0, 'A': 0, 'B': 0, 'C': 0, 'D': 0 };
  records.filter(r => !r.is_pending).forEach(r => {
    const g = r.grade in counts ? r.grade : 'D';
    counts[g] += 1;
  });

  gradebookChartInstance = new Chart(canvas.getContext('2d'), {
    type: 'bar',
    data: {
      labels: ['A+ (≥90%)', 'A (75–89%)', 'B (60–74%)', 'C (40–59%)', 'D (<40%)'],
      datasets: [{
        label: 'Students / Assessments',
        data: [counts['A+'], counts['A'], counts['B'], counts['C'], counts['D']],
        backgroundColor: ['#10b981', '#6366f1', '#06b6d4', '#f59e0b', '#ef4444'],
        borderRadius: 8,
        barPercentage: 0.55
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, ticks: { stepSize: 1, color: '#cbd5e1' }, grid: { color: 'rgba(255,255,255,0.06)' } },
        x: { ticks: { color: '#f1f5f9', font: { weight: '600' } }, grid: { display: false } }
      }
    }
  });
}

function renderRosterTable(students = []) {
  const tbody = document.getElementById('roster-table-body');
  if (!tbody) return;

  if (!students.length) {
    tbody.innerHTML = `
      <tr>
        <td colspan="7" style="text-align:center;padding:3rem 1.5rem;color:#94a3b8">
          <div style="font-size:2rem;margin-bottom:0.5rem">🎓</div>
          <div style="font-weight:700;color:#ffffff">No Student Accounts Registered Yet</div>
        </td>
      </tr>`;
    return;
  }

  tbody.innerHTML = students.map(s => {
    const isEvaluated = s.total_evaluations > 0;
    const avgScoreStr = isEvaluated ? `<b style="color:#6ee7b7">${s.average_percentage}%</b>` : `<span style="color:#94a3b8">No marks yet</span>`;
    const statusBadge = isEvaluated
      ? `<span class="grade-pill a" style="font-size:0.72rem;padding:0.15rem 0.55rem">✅ ${s.total_evaluations} Evaluated</span>`
      : `<span class="grade-pill c" style="font-size:0.72rem;padding:0.15rem 0.55rem">⏳ Ready</span>`;

    return `
      <tr>
        <td><span class="roll-badge" style="font-size:0.78rem">${escapeHtml(s.student_id || s.username || '—')}</span></td>
        <td>
          <div style="font-weight:700;color:#ffffff">${escapeHtml(s.full_name || 'Student')}</div>
          <div style="font-size:0.74rem;color:#94a3b8">${escapeHtml(s.email || '@' + (s.username || ''))}</div>
        </td>
        <td style="font-size:0.82rem;color:#cbd5e1">${escapeHtml(s.department || 'Computer Science')}</td>
        <td style="color:#f1f5f9"><b>${s.total_evaluations || 0} Paper${s.total_evaluations === 1 ? '' : 's'}</b></td>
        <td>${avgScoreStr}</td>
        <td>${statusBadge}</td>
        <td style="white-space:nowrap">
          <a href="teacher-dashboard.html" class="btn-table-action" title="Evaluate paper">⚡ Evaluate</a>
          <a href="student-dashboard.html?roll=${encodeURIComponent(s.student_id || s.username || '')}" class="btn-table-action view" title="View marks">📊 Marks</a>
        </td>
      </tr>
    `;
  }).join('');
}

/* ── End Class Table Utilities ─────────────────────────────── */


/* ================================================================
   AUTH MODAL CONTROLLERS
   ================================================================ */
function openAuthModal() {
  const modal = document.getElementById('auth-modal');
  if (modal) modal.style.display = 'flex';
}

function closeAuthModal() {
  const modal = document.getElementById('auth-modal');
  if (modal) modal.style.display = 'none';
}

function switchAuthTab(tabName) {
  document.querySelectorAll('.auth-tab').forEach(btn => {
    btn.classList.toggle('active', btn.getAttribute('data-authtab') === tabName);
  });

  const panels = ['student', 'teacher', 'register'];
  panels.forEach(p => {
    const el = document.getElementById(`auth-panel-${p}`);
    if (el) el.style.display = p === tabName ? 'block' : 'none';
  });

  const alerts = document.getElementById('auth-alerts');
  if (alerts) alerts.innerHTML = '';
}

function toggleRegFields(role) {
  const rollGroup = document.getElementById('reg-roll-group');
  if (rollGroup) {
    rollGroup.style.display = role === 'student' ? 'block' : 'none';
  }
}

// Global window bindings
window.openStudentDetailModal = openStudentDetailModal;
window.openClassStudentModal = openClassStudentModal;
window.openSheetLightbox = openSheetLightbox;
function buildFullCompareToggle(modelAns, studentAns, emptyModel = '—', emptyStudent = '(No written response detected)') {
  const modelWc = modelAns ? String(modelAns).trim().split(/\s+/).filter(Boolean).length : 0;
  const studWc = studentAns ? String(studentAns).trim().split(/\s+/).filter(Boolean).length : 0;
  return `
    <div class="compare-toggle-wrap" style="margin-bottom:0.75rem">
      <button type="button" class="btn btn-ghost btn-sm" onclick="toggleFullCompareSection(this)" data-stud-words="${studWc}" style="font-size:0.78rem;border:1px solid rgba(148,163,184,0.28);color:#e2e8f0;background:rgba(15,23,42,0.55)">
        View Model Key &amp; Student Written Answer (${studWc} words)
      </button>
      <div class="full-compare-grid is-hidden" style="margin-top:0.65rem">
        <div class="compare-answer-pane model-pane">
          <div class="compare-pane-head">
            <span class="compare-pane-title" style="color:#a5b4fc">Model Answer Key (Complete)</span>
            <span class="compare-pane-meta">${modelWc} words</span>
          </div>
          <div class="compare-pane-scroll">${escapeHtml(modelAns || emptyModel)}</div>
        </div>
        <div class="compare-answer-pane student-pane">
          <div class="compare-pane-head">
            <span class="compare-pane-title" style="color:#6ee7b7">Complete Student Written Answer</span>
            <span class="compare-pane-meta">${studWc} words</span>
          </div>
          <div class="compare-pane-scroll">${escapeHtml(studentAns || emptyStudent)}</div>
        </div>
      </div>
    </div>
  `;
}

function toggleFullCompareSection(btn) {
  const wrap = btn ? btn.closest('.compare-toggle-wrap') : null;
  const grid = wrap ? wrap.querySelector('.full-compare-grid') : null;
  if (!grid) return;
  const isHidden = grid.classList.contains('is-hidden');
  grid.classList.toggle('is-hidden', !isHidden);
  const wc = btn.getAttribute('data-stud-words') || '0';
  btn.textContent = isHidden
    ? 'Hide Model Key & Student Written Answer'
    : `View Model Key & Student Written Answer (${wc} words)`;
}

window.toggleFullCompareSection = toggleFullCompareSection;
window.closeSheetLightbox = closeSheetLightbox;
window.toggleInlineOcrEdit = toggleInlineOcrEdit;
window.rescoreQuestionInModal = rescoreQuestionInModal;
window.renderGradebookDistChart = renderGradebookDistChart;
window.closeStudentDetailModal = closeStudentDetailModal;
window.renderClassBatchResults = renderClassBatchResults;
window.filterClassTable = filterClassTable;
window.triggerPdfExport = triggerPdfExport;
window.triggerCsvExport = triggerCsvExport;
window.triggerTxtExport = triggerTxtExport;
window.renderMarksSchemaTable = renderMarksSchemaTable;
window.handleSchemaMarkInput = handleSchemaMarkInput;
window.addSchemaQuestionRow = addSchemaQuestionRow;
window.removeSchemaQuestionRow = removeSchemaQuestionRow;
window.renderStudentMultiSubjectPortal = renderStudentMultiSubjectPortal;
window.renderGradebookTable = renderGradebookTable;
window.renderRosterTable = renderRosterTable;
window.openAuthModal = openAuthModal;
window.closeAuthModal = closeAuthModal;
window.switchAuthTab = switchAuthTab;
window.toggleRegFields = toggleRegFields;



