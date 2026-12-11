/**
 * charts.js
 * ---------
 * Chart.js visualization for evaluation results.
 * Renders radar chart, doughnut chart for score breakdown.
 */

let radarChartInstance = null;
let doughnutChartInstance = null;

/** Destroy any existing Chart instances to prevent canvas reuse errors */
function destroyCharts() {
  if (radarChartInstance) { radarChartInstance.destroy(); radarChartInstance = null; }
  if (doughnutChartInstance) { doughnutChartInstance.destroy(); doughnutChartInstance = null; }
}

/**
 * Render the score breakdown radar chart.
 * @param {HTMLCanvasElement} canvas
 * @param {Object} breakdown - { cosine_similarity, keyword_coverage, length_adequacy } (0–100)
 */
function renderRadarChart(canvas, breakdown) {
  const ctx = canvas.getContext('2d');

  radarChartInstance = new Chart(ctx, {
    type: 'radar',
    data: {
      labels: ['Text Similarity', 'Keyword Coverage', 'Length Adequacy'],
      datasets: [{
        label: 'Score (%)',
        data: [
          breakdown.cosine_similarity,
          breakdown.keyword_coverage,
          breakdown.length_adequacy
        ],
        backgroundColor: 'rgba(245,200,66,0.12)',
        borderColor: 'rgba(245,200,66,0.8)',
        pointBackgroundColor: 'rgba(245,200,66,1)',
        pointBorderColor: 'rgba(7,21,40,0.8)',
        pointRadius: 5,
        borderWidth: 2,
        fill: true
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        r: {
          min: 0,
          max: 100,
          ticks: {
            stepSize: 25,
            color: 'rgba(148,163,184,0.7)',
            backdropColor: 'transparent',
            font: { size: 10 }
          },
          grid: { color: 'rgba(255,255,255,0.08)' },
          angleLines: { color: 'rgba(255,255,255,0.08)' },
          pointLabels: {
            color: '#cbd5e1',
            font: { size: 11, family: 'Inter, sans-serif', weight: '600' }
          }
        }
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: 'rgba(7,21,40,0.95)',
          borderColor: 'rgba(245,200,66,0.3)',
          borderWidth: 1,
          titleColor: '#f5c842',
          bodyColor: '#cbd5e1',
          callbacks: {
            label: ctx => ` ${ctx.parsed.r.toFixed(1)}%`
          }
        }
      }
    }
  });
}

/**
 * Render the batch summary doughnut chart.
 * @param {HTMLCanvasElement} canvas
 * @param {Array} results - Array of per-question result objects
 */
function renderDoughnutChart(canvas, results) {
  const ctx = canvas.getContext('2d');

  const gradeColors = {
    'A+': '#f5c842',
    'A':  '#10b981',
    'B':  '#3b82f6',
    'C':  '#f59e0b',
    'D':  '#ef4444'
  };

  const gradeCounts = {};
  results.forEach(r => {
    gradeCounts[r.grade] = (gradeCounts[r.grade] || 0) + 1;
  });

  const labels = Object.keys(gradeCounts);
  const values = Object.values(gradeCounts);
  const colors = labels.map(g => gradeColors[g] || '#64748b');

  doughnutChartInstance = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: colors.map(c => c + '30'),
        borderColor: colors,
        borderWidth: 2,
        hoverBackgroundColor: colors.map(c => c + '50'),
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '70%',
      plugins: {
        legend: {
          position: 'right',
          labels: {
            color: '#cbd5e1',
            font: { size: 12, family: 'Inter, sans-serif' },
            padding: 16,
            usePointStyle: true
          }
        },
        tooltip: {
          backgroundColor: 'rgba(7,21,40,0.95)',
          borderColor: 'rgba(245,200,66,0.3)',
          borderWidth: 1,
          titleColor: '#f5c842',
          bodyColor: '#cbd5e1',
          callbacks: {
            label: ctx => ` Grade ${ctx.label}: ${ctx.parsed} question(s)`
          }
        }
      }
    }
  });
}

export { renderRadarChart, renderDoughnutChart, destroyCharts };
