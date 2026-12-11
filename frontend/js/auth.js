/**
 * auth.js
 * -------
 * Shared Authentication, Session Management, Route Protection, and Navbar Controller.
 */

const AUTH_STORAGE_KEY = 'evalai_active_user';
const UNIV_STORAGE_KEY = 'unieval_active_university';

const PARTNER_UNIVERSITIES = [
  { code: 'VTU', name: 'Visvesvaraya Technological University (VTU)' },
  { code: 'NMIT', name: 'Nitte Meenakshi Institute of Technology' },
  { code: 'AU', name: 'Anna University, Chennai' },
  { code: 'MU', name: 'University of Mumbai' },
  { code: 'DU', name: 'University of Delhi' },
  { code: 'AKTU', name: 'Dr. A.P.J. Abdul Kalam Technical University' },
  { code: 'SRMIST', name: 'SRM Institute of Science & Technology' }
];

function _cleanUnivName(name) {
  if (!name) return name;
  return name.replace(/^Nitte Meenakshi Institute of Technology\s*\(Autonomous\)$/i, 'Nitte Meenakshi Institute of Technology');
}

function getActiveUniversity() {
  try {
    const raw = localStorage.getItem(UNIV_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed && parsed.name) {
        parsed.name = _cleanUnivName(parsed.name);
        return parsed;
      }
    }
  } catch (e) {}
  const user = getCurrentUser();
  if (user && user.university_name) {
    return { code: user.university_code || 'UNIV', name: _cleanUnivName(user.university_name) };
  }
  return PARTNER_UNIVERSITIES[0];
}

function setActiveUniversity(univObj) {
  if (!univObj || !univObj.name) return;
  const cleaned = _cleanUnivName(univObj.name.trim());
  const payload = {
    code: univObj.code || cleaned.split(/\s+/).map(w => w[0]).join('').toUpperCase().slice(0, 6) || 'UNIV',
    name: cleaned
  };
  try {
    localStorage.setItem(UNIV_STORAGE_KEY, JSON.stringify(payload));
  } catch (e) {}
  const user = getCurrentUser();
  if (user) {
    user.university_name = payload.name;
    user.university_code = payload.code;
    setCurrentUser(user);
  }
  document.querySelectorAll('[data-univ-name]').forEach(el => {
    el.textContent = payload.name;
  });
  document.querySelectorAll('[data-univ-code]').forEach(el => {
    el.textContent = payload.code;
  });
}

/**
 * Retrieve the current authenticated user from storage.
 */
function getCurrentUser() {
  try {
    const raw = sessionStorage.getItem(AUTH_STORAGE_KEY) || localStorage.getItem(AUTH_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed && parsed.university_name) parsed.university_name = _cleanUnivName(parsed.university_name);
      return parsed;
    }
  } catch (e) {}
  return null;
}

/**
 * Persist current authenticated user.
 */
function setCurrentUser(user) {
  try {
    sessionStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(user));
    localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(user));
  } catch (e) {}
}

/**
 * Clear session and log out.
 */
function handleLogout() {
  localStorage.removeItem(AUTH_STORAGE_KEY);
  sessionStorage.removeItem(AUTH_STORAGE_KEY);
  window.location.href = 'index.html?logged_out=1';
}

/**
 * Route protection guard. Call at top of protected pages.
 * @param {Array<string>} allowedRoles e.g. ['teacher'], ['student'], or ['teacher', 'student']
 */
function requireAuth(allowedRoles = null) {
  const user = getCurrentUser();
  if (!user) {
    window.location.href = 'index.html?unauth=1';
    return null;
  }

  if (allowedRoles && allowedRoles.length > 0) {
    if (!allowedRoles.includes(user.role)) {
      if (user.role === 'student') {
        window.location.href = 'student-home.html';
      } else {
        window.location.href = 'teacher-home.html';
      }
      return null;
    }
  }

  return user;
}

/**
 * Log in a user and redirect to their appropriate dashboard home page.
 */
function routeAfterLogin(user) {
  setCurrentUser(user);
  if (user.role === 'student') {
    window.location.href = 'student-home.html';
  } else {
    window.location.href = 'teacher-home.html';
  }
}

/**
 * Initialize Navbar and Active User Information across pages.
 */
function initNavbar(activePageKey = '') {
  const user = getCurrentUser();

  // Populate User Badge
  const nameEl = document.getElementById('user-display-name');
  const roleIcon = document.getElementById('user-role-icon');
  const roleTag = document.getElementById('user-role-tag');

  if (user) {
    const isStudent = user.role === 'student';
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
  }

  // Active Link
  if (activePageKey) {
    document.querySelectorAll('.nav-links a').forEach(a => {
      if (a.getAttribute('data-page') === activePageKey) {
        a.classList.add('active');
      } else {
        a.classList.remove('active');
      }
    });
  }

  // Hamburger menu
  const hamburger = document.getElementById('hamburger');
  const navLinks = document.getElementById('nav-links');
  if (hamburger && navLinks) {
    hamburger.addEventListener('click', () => {
      navLinks.classList.toggle('open');
    });
    document.addEventListener('click', (e) => {
      if (!hamburger.contains(e.target) && !navLinks.contains(e.target)) {
        navLinks.classList.remove('open');
      }
    });
  }

  // Scroll effect
  const navbar = document.getElementById('navbar');
  if (navbar) {
    window.addEventListener('scroll', () => {
      if (window.scrollY > 30) {
        navbar.classList.add('scrolled');
      } else {
        navbar.classList.remove('scrolled');
      }
    });
  }

  // Health Check
  checkBackendHealth();
  setInterval(checkBackendHealth, 25000);
}

/**
 * System health checker for navbar status dot.
 */
async function checkBackendHealth() {
  const statusDot = document.getElementById('status-dot');
  const statusLabel = document.getElementById('nav-label');
  if (!statusDot || !statusLabel) return;

  try {
    if (typeof apiHealth === 'function') {
      const result = await apiHealth();
      if (result.online) {
        statusDot.classList.add('online');
        statusDot.classList.remove('error');
        const engine = result.primaryEngine || 'OCR Engine';
        let label = `Online · ${engine}`;
        if (result.cvEnhancer) label += ' · CV Deskew ✓';
        if (result.mlReady) label += ' · ML ✓';
        statusLabel.textContent = label;
      } else {
        statusDot.classList.add('error');
        statusDot.classList.remove('online');
        statusLabel.textContent = 'Backend Offline';
      }
    }
  } catch {
    statusDot.classList.add('error');
    statusDot.classList.remove('online');
    statusLabel.textContent = 'Backend Offline';
  }
}

// Window bindings
window.PARTNER_UNIVERSITIES = PARTNER_UNIVERSITIES;
window.getActiveUniversity = getActiveUniversity;
window.setActiveUniversity = setActiveUniversity;
window.getCurrentUser = getCurrentUser;
window.setCurrentUser = setCurrentUser;
window.handleLogout = handleLogout;
window.requireAuth = requireAuth;
window.routeAfterLogin = routeAfterLogin;
window.initNavbar = initNavbar;
