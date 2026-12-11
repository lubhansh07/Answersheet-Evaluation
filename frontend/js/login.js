/**
 * login.js
 * --------
 * Logic for the dedicated Login & Signup Gateway (index.html).
 */

function handleGwUniversityChange(val) {
  const customInput = document.getElementById('gw-custom-university');
  if (!customInput) return;
  if (val === '__CUSTOM__') {
    customInput.style.display = 'block';
    customInput.required = true;
    customInput.focus();
  } else {
    customInput.style.display = 'none';
    customInput.required = false;
  }
}

function resolveSelectedUniversity() {
  const sel = document.getElementById('gw-university-select');
  const customInput = document.getElementById('gw-custom-university');
  if (!sel) return typeof getActiveUniversity === 'function' ? getActiveUniversity() : { code: 'VTU', name: 'Visvesvaraya Technological University (VTU)' };
  if (sel.value === '__CUSTOM__') {
    const cname = (customInput?.value || '').trim() || 'University Examination Portal';
    const ccode = cname.split(/\s+/).map(w => w[0]).join('').toUpperCase().slice(0, 6) || 'UNIV';
    return { code: ccode, name: cname };
  }
  const [code, name] = sel.value.split('|');
  return { code: code || 'UNIV', name: name || sel.options[sel.selectedIndex]?.textContent || 'University Portal' };
}

function setGatewayAuthTab(tab) {
  const tabs = ['student', 'teacher', 'signup'];
  tabs.forEach(t => {
    const btn = document.getElementById(`tab-btn-${t}`);
    const pane = document.getElementById(`gateway-pane-${t}`);
    if (btn) btn.classList.toggle('active', t === tab);
    if (pane) {
      pane.style.display = (t === tab) ? 'block' : 'none';
      pane.classList.toggle('active', t === tab);
    }
  });
  const alerts = document.getElementById('gateway-alerts');
  if (alerts) alerts.innerHTML = '';
}

function toggleGwRegFields(role) {
  const rollGroup = document.getElementById('gw-reg-roll-group');
  const rollInput = document.getElementById('gw-reg-studentid');
  if (role === 'student') {
    if (rollGroup) rollGroup.style.display = 'block';
    if (rollInput) rollInput.required = true;
  } else {
    if (rollGroup) rollGroup.style.display = 'none';
    if (rollInput) rollInput.required = false;
  }
}

async function fillAndLogin(role, identifier, password) {
  setGatewayAuthTab(role);
  if (role === 'student') {
    const idEl = document.getElementById('gw-student-id');
    const pwEl = document.getElementById('gw-student-pw');
    if (idEl) idEl.value = identifier;
    if (pwEl) pwEl.value = password;
  } else if (role === 'teacher') {
    const idEl = document.getElementById('gw-teacher-id');
    const pwEl = document.getElementById('gw-teacher-pw');
    if (idEl) idEl.value = identifier;
    if (pwEl) pwEl.value = password;
  }

  const alerts = document.getElementById('gateway-alerts');
  if (alerts) alerts.innerHTML = '<div class="alert alert-info" style="padding:0.65rem">Authenticating demo credentials...</div>';

  try {
    const univ = resolveSelectedUniversity();
    if (typeof setActiveUniversity === 'function') setActiveUniversity(univ);
    const res = await apiAuthLogin(identifier, password);
    if (res.success && res.user) {
      res.user.university_name = univ.name;
      res.user.university_code = univ.code;
      if (alerts) alerts.innerHTML = '<div class="alert alert-success" style="padding:0.65rem">Login successful! Redirecting to dashboard...</div>';
      setTimeout(() => {
        routeAfterLogin(res.user);
      }, 300);
    } else {
      if (alerts) alerts.innerHTML = `<div class="alert alert-error" style="padding:0.65rem">${res.error || 'Authentication failed'}</div>`;
    }
  } catch (err) {
    if (alerts) alerts.innerHTML = `<div class="alert alert-error" style="padding:0.65rem">${err.message}</div>`;
  }
}

async function handleGatewayLogin(e, role) {
  e.preventDefault();
  const alerts = document.getElementById('gateway-alerts');
  const spinner = document.getElementById(`gw-${role}-spinner`);
  const btn = document.getElementById(`btn-gw-${role}`);

  const identifier = role === 'student'
    ? document.getElementById('gw-student-id')?.value?.trim()
    : document.getElementById('gw-teacher-id')?.value?.trim();

  const password = role === 'student'
    ? document.getElementById('gw-student-pw')?.value
    : document.getElementById('gw-teacher-pw')?.value;

  if (!identifier || !password) {
    if (alerts) alerts.innerHTML = '<div class="alert alert-warning" style="padding:0.65rem">Please fill in all required fields.</div>';
    return;
  }

  if (btn) btn.disabled = true;
  if (spinner) spinner.style.display = 'inline-block';
  if (alerts) alerts.innerHTML = '<div class="alert alert-info" style="padding:0.65rem">Logging in...</div>';

  try {
    const univ = resolveSelectedUniversity();
    if (typeof setActiveUniversity === 'function') setActiveUniversity(univ);
    const res = await apiAuthLogin(identifier, password);
    if (res.success && res.user) {
      res.user.university_name = univ.name;
      res.user.university_code = univ.code;
      if (alerts) alerts.innerHTML = '<div class="alert alert-success" style="padding:0.65rem">Authenticated. Opening portal...</div>';
      setTimeout(() => {
        routeAfterLogin(res.user);
      }, 300);
    } else {
      if (alerts) alerts.innerHTML = `<div class="alert alert-error" style="padding:0.65rem">${res.error || 'Invalid credentials'}</div>`;
    }
  } catch (err) {
    if (alerts) alerts.innerHTML = `<div class="alert alert-error" style="padding:0.65rem">${err.message}</div>`;
  } finally {
    if (btn) btn.disabled = false;
    if (spinner) spinner.style.display = 'none';
  }
}

async function handleGatewaySignup(e) {
  e.preventDefault();
  const alerts = document.getElementById('gateway-alerts');
  const spinner = document.getElementById('gw-signup-spinner');
  const btn = document.getElementById('btn-gw-signup');

  const role = document.getElementById('gw-reg-role')?.value || 'student';
  const fullName = document.getElementById('gw-reg-fullname')?.value?.trim();
  const username = document.getElementById('gw-reg-username')?.value?.trim();
  const studentId = document.getElementById('gw-reg-studentid')?.value?.trim();
  const department = document.getElementById('gw-reg-department')?.value?.trim();
  const email = document.getElementById('gw-reg-email')?.value?.trim();
  const password = document.getElementById('gw-reg-password')?.value;

  if (!fullName || !username || !password || (role === 'student' && !studentId)) {
    if (alerts) alerts.innerHTML = '<div class="alert alert-warning" style="padding:0.65rem">Please complete all required fields.</div>';
    return;
  }

  if (btn) btn.disabled = true;
  if (spinner) spinner.style.display = 'inline-block';
  if (alerts) alerts.innerHTML = '<div class="alert alert-info" style="padding:0.65rem">Creating your account...</div>';

  try {
    const univ = resolveSelectedUniversity();
    if (typeof setActiveUniversity === 'function') setActiveUniversity(univ);
    const res = await apiAuthRegister({
      role,
      full_name: fullName,
      username,
      student_id: studentId,
      department,
      email,
      password
    });

    if (res.success && res.user) {
      res.user.university_name = univ.name;
      res.user.university_code = univ.code;
      if (alerts) alerts.innerHTML = '<div class="alert alert-success" style="padding:0.65rem">Account created successfully. Launching workspace...</div>';
      setTimeout(() => {
        routeAfterLogin(res.user);
      }, 400);
    } else {
      if (alerts) alerts.innerHTML = `<div class="alert alert-error" style="padding:0.65rem">${res.error || 'Registration failed'}</div>`;
    }
  } catch (err) {
    if (alerts) alerts.innerHTML = `<div class="alert alert-error" style="padding:0.65rem">${err.message}</div>`;
  } finally {
    if (btn) btn.disabled = false;
    if (spinner) spinner.style.display = 'none';
  }
}

// Window bindings
window.handleGwUniversityChange = handleGwUniversityChange;
window.setGatewayAuthTab = setGatewayAuthTab;
window.toggleGwRegFields = toggleGwRegFields;
window.fillAndLogin = fillAndLogin;
window.handleGatewayLogin = handleGatewayLogin;
window.handleGatewaySignup = handleGatewaySignup;

// Auto-check on load
document.addEventListener('DOMContentLoaded', () => {
  const univSel = document.getElementById('gw-university-select');
  if (univSel) {
    Array.from(univSel.options).forEach(opt => {
      if (opt.textContent && /Nitte Meenakshi Institute of Technology\s*\(Autonomous\)/i.test(opt.textContent)) {
        opt.textContent = 'Nitte Meenakshi Institute of Technology';
      }
      if (opt.value && /Nitte Meenakshi Institute of Technology\s*\(Autonomous\)/i.test(opt.value)) {
        opt.value = opt.value.replace(/\s*\(Autonomous\)/i, '');
      }
    });
  }
  const user = getCurrentUser();
  const params = new URLSearchParams(window.location.search);
  const isLoggedOut = params.get('logged_out');
  const isUnauth = params.get('unauth');

  const alerts = document.getElementById('gateway-alerts');
  if (isLoggedOut && alerts) {
    alerts.innerHTML = '<div class="alert alert-info" style="padding:0.65rem">You have been logged out safely.</div>';
  } else if (isUnauth && alerts) {
    alerts.innerHTML = '<div class="alert alert-warning" style="padding:0.65rem">Please log in to access that page.</div>';
  }

  const existingSessionBox = document.getElementById('active-session-banner');
  if (user && !isLoggedOut && existingSessionBox) {
    const isStudent = user.role === 'student';
    existingSessionBox.style.display = 'block';
    existingSessionBox.innerHTML = `
      <div style="background:rgba(99,102,241,0.18);border:1px solid rgba(99,102,241,0.35);border-radius:var(--r-md);padding:0.9rem 1.1rem;margin-bottom:1.25rem;display:flex;align-items:center;justify-content:space-between;gap:1rem;flex-wrap:wrap;">
        <div>
          <div style="font-size:0.8rem;color:#a5b4fc;font-weight:600">Active Session Detected</div>
          <div style="font-size:0.95rem;font-weight:700;color:#fff">${isStudent ? '🎓' : '👨‍🏫'} ${escapeHtml(user.full_name || user.username)} <span style="font-size:0.75rem;padding:0.1rem 0.4rem;background:rgba(255,255,255,0.1);border-radius:99px;margin-left:0.3rem">${isStudent ? 'Student' : 'Teacher'}</span></div>
        </div>
        <div style="display:flex;gap:0.5rem;align-items:center">
          <button type="button" class="btn btn-primary btn-sm" onclick="routeAfterLogin(getCurrentUser())">Continue to Dashboard &rarr;</button>
          <button type="button" class="btn btn-ghost btn-sm" onclick="handleLogout()" style="color:#fca5a5;border:1px solid rgba(239,68,68,0.3)">Switch Account</button>
        </div>
      </div>
    `;
  }
});
