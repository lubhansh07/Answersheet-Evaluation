/**
 * sidebar.js
 * ----------
 * Sidebar Controller with Role-Based Navigation, SVG Icons, and Live Badge Counters.
 */

const SIDEBAR_ICONS = {
  home: '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
  evaluate: '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14 2 14 8 20 8"/><path d="m9 15 2 2 4-4"/>',
  typed: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M6 8h.01M10 8h.01M14 8h.01M18 8h.01M8 12h.01M12 12h.01M16 12h.01M7 16h10"/>',
  handwritten: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
  gradebook: '<line x1="12" y1="20" x2="12" y2="10"/><line x1="18" y1="20" x2="18" y2="4"/><line x1="6" y1="20" x2="6" y2="16"/>',
  reviews: '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
  accuracy: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
  specs: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
  logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
  brand: '<path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>',
  results: '<path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>'
};

function svgIcon(name) {
  const paths = SIDEBAR_ICONS[name] || SIDEBAR_ICONS.home;
  return `<svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`;
}

function userInitials(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return 'U';
  return parts.slice(0, 2).map(p => p[0]).join('').toUpperCase();
}

function safeEscapeHtml(str) {
  if (typeof escapeHtml === 'function') return escapeHtml(str);
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function renderTopbarUser(user) {
  const topbarRight = document.querySelector('.topbar-right');
  if (!topbarRight) return;

  if (!topbarRight.querySelector('.univ-pill-wrap') && typeof getActiveUniversity === 'function' && typeof PARTNER_UNIVERSITIES !== 'undefined') {
    const activeUniv = getActiveUniversity();
    const wrap = document.createElement('div');
    wrap.className = 'univ-pill-wrap';
    wrap.title = 'Select University / Autonomous Institution';
    const sel = document.createElement('select');
    sel.className = 'univ-topbar-select';
    sel.setAttribute('aria-label', 'Select University');
    const seen = new Set();
    PARTNER_UNIVERSITIES.forEach(u => {
      seen.add(u.name);
      const opt = document.createElement('option');
      opt.value = u.code;
      opt.textContent = u.name;
      if (u.name === activeUniv.name) opt.selected = true;
      sel.appendChild(opt);
    });
    if (!seen.has(activeUniv.name)) {
      const customOpt = document.createElement('option');
      customOpt.value = activeUniv.code || 'CUSTOM';
      customOpt.textContent = activeUniv.name;
      customOpt.selected = true;
      sel.appendChild(customOpt);
    }
    const otherOpt = document.createElement('option');
    otherOpt.value = '__CUSTOM__';
    otherOpt.textContent = '+ Add Other University...';
    sel.appendChild(otherOpt);

    sel.addEventListener('change', () => {
      if (sel.value === '__CUSTOM__') {
        const customName = prompt('Enter University / Institution Name:');
        if (customName && customName.trim()) {
          const cleanName = customName.trim();
          const code = cleanName.split(/\s+/).map(w => w[0]).join('').toUpperCase().slice(0, 6) || 'UNIV';
          setActiveUniversity({ code, name: cleanName });
          const opt = document.createElement('option');
          opt.value = code;
          opt.textContent = cleanName;
          sel.insertBefore(opt, otherOpt);
          sel.value = code;
        } else {
          sel.value = getActiveUniversity().code;
        }
        return;
      }
      const selectedOpt = sel.options[sel.selectedIndex];
      setActiveUniversity({ code: sel.value, name: selectedOpt.textContent });
    });

    const dot = document.createElement('span');
    dot.className = 'univ-pill-dot';
    wrap.appendChild(dot);
    wrap.appendChild(sel);
    topbarRight.insertBefore(wrap, topbarRight.firstChild);
  }

  if (topbarRight.querySelector('.topbar-user')) return;
  const isTeacher = user.role === 'teacher';
  const name = user.full_name || user.username || (isTeacher ? 'Faculty' : 'Student');
  const roleLabel = isTeacher ? 'Faculty' : `Student · ${user.student_id || user.username || 'Roll'}`;
  const chip = document.createElement('div');
  chip.className = 'topbar-user';
  chip.innerHTML = `
    <div class="topbar-avatar">${safeEscapeHtml(userInitials(name))}</div>
    <div class="topbar-user-meta">
      <div class="topbar-user-name">${safeEscapeHtml(name)}</div>
      <div class="topbar-user-role">${safeEscapeHtml(roleLabel)}</div>
    </div>
  `;
  topbarRight.appendChild(chip);
}

function ensureAppFooter() {
  const mainView = document.querySelector('.app-main-view');
  if (!mainView || mainView.querySelector('.app-footer')) return;
  const year = new Date().getFullYear();
  const univ = typeof getActiveUniversity === 'function' ? getActiveUniversity().name : 'Multi-University Portal';
  const footer = document.createElement('footer');
  footer.className = 'app-footer';
  footer.innerHTML = `
    <span>&copy; ${year} UniEval Academic Portal &middot; <span data-univ-name>${safeEscapeHtml(univ)}</span></span>
    <span>Multi-University Answer Script Examination Suite</span>
  `;
  mainView.appendChild(footer);
}

function renderAppSidebar(activePageKey = '') {
  const sidebarContainer = document.getElementById('app-sidebar');
  if (!sidebarContainer) return;

  const user = getCurrentUser();
  if (!user) return;

  const isTeacher = user.role === 'teacher';
  const displayName = user.full_name || user.username || 'User';
  const roleDisplay = isTeacher ? 'Faculty' : `Student · ${user.student_id || user.username || 'Roll'}`;

  const teacherSections = [
    {
      title: 'Workspace',
      items: [
        { key: 'teacher-home', label: 'Dashboard', icon: 'home', url: 'teacher-home.html' },
        {
          key: 'evaluate',
          label: 'Answer Sheet Evaluation',
          icon: 'evaluate',
          url: 'teacher-dashboard.html?tab=typed',
          children: [
            { mode: 'typed', label: 'Typed Answer Sheet', icon: 'typed', url: 'teacher-dashboard.html?tab=typed' },
            { mode: 'handwritten', label: 'Handwritten Answer Sheet', icon: 'handwritten', url: 'teacher-dashboard.html?tab=booklet' }
          ]
        },
        { key: 'gradebook', label: 'Gradebook', icon: 'gradebook', url: 'gradebook.html' },
        { key: 'reviews', label: 'Review Requests', icon: 'reviews', url: 'teacher-reviews.html', badgeId: 'sidebar-pending-reviews-badge' }
      ]
    },
    {
      title: 'System',
      items: [
        { key: 'specs', label: 'Architecture & Specs', icon: 'specs', url: 'specs.html' }
      ]
    }
  ];

  const studentSections = [
    {
      title: 'Workspace',
      items: [
        { key: 'student-home', label: 'My Results', icon: 'results', url: 'student-home.html' },
        { key: 'student-reviews', label: 'Request Re-evaluation', icon: 'handwritten', url: 'student-reviews.html' }
      ]
    },
    {
      title: 'Insights',
      items: [
        { key: 'specs', label: 'System Overview', icon: 'specs', url: 'specs.html' }
      ]
    }
  ];

  const sections = isTeacher ? teacherSections : studentSections;

  let activeMode = '';
  if (activePageKey === 'evaluate') {
    const tabParam = new URLSearchParams(window.location.search).get('tab');
    activeMode = ['ocr', 'booklet', 'class-batch', 'handwritten'].includes(tabParam) ? 'handwritten' : 'typed';
  }

  let navSectionsHtml = '';
  sections.forEach(sec => {
    let itemsHtml = '';
    sec.items.forEach(item => {
      const isActive = item.key === activePageKey;
      const badgeHtml = item.badgeId ? `<span class="sidebar-nav-badge" id="${item.badgeId}" style="display:none">0</span>` : '';
      if (item.children && item.children.length) {
        const childrenHtml = item.children.map(ch => {
          const childActive = isActive && ch.mode === activeMode;
          return `
            <li>
              <a href="${ch.url}" class="sidebar-subitem ${childActive ? 'active' : ''}" data-mode="${ch.mode}">
                ${svgIcon(ch.icon)}
                <span>${ch.label}</span>
              </a>
            </li>
          `;
        }).join('');
        itemsHtml += `
          <li>
            <a href="${item.url}" class="sidebar-nav-item sidebar-group-parent ${isActive ? 'active' : ''}">
              <div class="nav-item-left">
                <span class="nav-item-icon">${svgIcon(item.icon)}</span>
                <span>${item.label}</span>
              </div>
              ${badgeHtml}
            </a>
            <ul class="sidebar-subnav">${childrenHtml}</ul>
          </li>
        `;
      } else {
        itemsHtml += `
          <li>
            <a href="${item.url}" class="sidebar-nav-item ${isActive ? 'active' : ''}">
              <div class="nav-item-left">
                <span class="nav-item-icon">${svgIcon(item.icon)}</span>
                <span>${item.label}</span>
              </div>
              ${badgeHtml}
            </a>
          </li>
        `;
      }
    });
    navSectionsHtml += `<div class="sidebar-nav-section-title">${sec.title}</div><ul class="sidebar-nav">${itemsHtml}</ul>`;
  });

  sidebarContainer.innerHTML = `
    <div class="sidebar-top">
      <div class="sidebar-brand">
        <div class="sidebar-brand-icon">${svgIcon('brand')}</div>
        <div>
          <div class="sidebar-brand-name">UniEval</div>
          <div class="sidebar-brand-sub" data-univ-code>${safeEscapeHtml(typeof getActiveUniversity === 'function' ? getActiveUniversity().code : 'UNIV')} Portal</div>
        </div>
      </div>

      ${navSectionsHtml}
    </div>

    <div class="sidebar-bottom">
      <div class="sidebar-user-card">
        <div class="sidebar-user-avatar initials">${safeEscapeHtml(userInitials(displayName))}</div>
        <div class="sidebar-user-info">
          <div class="sidebar-user-name">${safeEscapeHtml(displayName)}</div>
          <span class="sidebar-user-role-badge ${isTeacher ? 'teacher' : 'student'}">${safeEscapeHtml(roleDisplay)}</span>
        </div>
      </div>

      <div class="sidebar-health-pill">
        <div class="status-dot online" id="sidebar-status-dot"></div>
        <span id="sidebar-status-label">AI Engine Online</span>
      </div>
      <button type="button" class="btn-sidebar-logout" onclick="handleLogout()" title="Sign out of current session">
        ${svgIcon('logout')} Sign out
      </button>
    </div>
  `;

  sidebarContainer.querySelectorAll('.sidebar-subitem').forEach(a => {
    a.addEventListener('click', (e) => {
      if (typeof switchEvalTab === 'function' && document.querySelector('.eval-mode-btn')) {
        e.preventDefault();
        switchEvalTab(a.dataset.mode);
      }
      sidebarContainer.classList.remove('sidebar-open');
      const bd = document.getElementById('sidebar-backdrop');
      if (bd) bd.classList.remove('active');
    });
  });

  // Attach backdrop and mobile toggle
  setupMobileSidebarToggle();

  // Topbar chip & footer
  renderTopbarUser(user);
  ensureAppFooter();

  // If teacher, poll pending reviews count
  if (isTeacher) {
    updatePendingReviewsBadge();
  }

  // Update health status
  updateSidebarHealth();
}

function setupMobileSidebarToggle() {
  const sidebar = document.getElementById('app-sidebar');
  const toggleBtn = document.getElementById('mobile-sidebar-toggle');
  let backdrop = document.getElementById('sidebar-backdrop');

  if (!backdrop) {
    backdrop = document.createElement('div');
    backdrop.id = 'sidebar-backdrop';
    backdrop.className = 'sidebar-backdrop';
    document.body.appendChild(backdrop);
  }

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
      sidebar.classList.toggle('sidebar-open');
      backdrop.classList.toggle('active', sidebar.classList.contains('sidebar-open'));
    });
  }

  if (backdrop && sidebar) {
    backdrop.addEventListener('click', () => {
      sidebar.classList.remove('sidebar-open');
      backdrop.classList.remove('active');
    });
  }
}

async function updatePendingReviewsBadge() {
  const badge = document.getElementById('sidebar-pending-reviews-badge');
  if (!badge) return;

  try {
    if (typeof apiGetAllReviews === 'function') {
      const res = await apiGetAllReviews('Pending');
      if (res.success && res.reviews) {
        const pendingCount = res.reviews.filter(r => r.status === 'Pending').length;
        if (pendingCount > 0) {
          badge.textContent = pendingCount;
          badge.style.display = 'inline-block';
        } else {
          badge.style.display = 'none';
        }
      }
    }
  } catch (e) {}
}

async function updateSidebarHealth() {
  const dot = document.getElementById('sidebar-status-dot');
  const label = document.getElementById('sidebar-status-label');
  if (!dot || !label) return;

  try {
    if (typeof apiHealth === 'function') {
      const res = await apiHealth();
      if (res.online) {
        dot.className = 'status-dot online';
        label.textContent = `Online · ${res.primaryEngine || 'OCR + ML'}`;
      } else {
        dot.className = 'status-dot error';
        label.textContent = 'Backend Offline';
      }
    }
  } catch (e) {
    dot.className = 'status-dot error';
    label.textContent = 'Backend Offline';
  }
}

// Window bindings
window.renderAppSidebar = renderAppSidebar;
window.updatePendingReviewsBadge = updatePendingReviewsBadge;
