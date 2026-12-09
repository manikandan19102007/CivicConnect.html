/* ==========================================================================
   USER AUTHENTICATION, PROFILE & NOTIFICATIONS (JWT)
   ========================================================================== */
let authMode = 'login';

function updateAuthUI() {
  const guest = document.getElementById('authGuestActions');
  const userBox = document.getElementById('authUserActions');
  const adminBtn = document.getElementById('navAdminBtn');
  const mGuest = document.getElementById('mobileAuthGuest');
  const mUser = document.getElementById('mobileAuthUser');
  const mAdminBtn = document.getElementById('mobileAdminBtn');
  const jarvisRole = document.getElementById('jarvisRoleLabel');

  if (currentUser && authToken) {
    guest.classList.add('hidden');
    userBox.classList.remove('hidden');
    if (mGuest) mGuest.classList.add('hidden');
    if (mUser) mUser.classList.remove('hidden');
    document.getElementById('navUserName').textContent = currentUser.full_name.split(' ')[0];
    adminBtn.classList.toggle('hidden', currentUser.role !== 'admin');
    if (mAdminBtn) mAdminBtn.classList.toggle('hidden', currentUser.role !== 'admin');
    jarvisRole.textContent = currentUser.role === 'admin' ? 'Admin Mode (Website Control Active)' : `Citizen: ${currentUser.full_name}`;
    refreshNotificationBadge();
  } else {
    guest.classList.remove('hidden');
    userBox.classList.add('hidden');
    if (mGuest) mGuest.classList.remove('hidden');
    if (mUser) mUser.classList.add('hidden');
    adminBtn.classList.add('hidden');
    if (mAdminBtn) mAdminBtn.classList.add('hidden');
    jarvisRole.textContent = 'CivicConnect AI Assistant';
  }
  if (window.lucide) lucide.createIcons();
}

function clearSession() {
  authToken = '';
  currentUser = null;
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  updateAuthUI();
}

function openAuthModal(tab) {
  document.getElementById('authModal').classList.add('is-open');
  switchAuthTab(tab || 'login');
}

function closeAuthModal() {
  document.getElementById('authModal').classList.remove('is-open');
}

function switchAuthTab(tab) {
  authMode = tab;
  const loginF = document.getElementById('loginForm');
  const regF = document.getElementById('registerForm');
  document.getElementById('tabLoginBtn').classList.toggle('is-active', tab === 'login');
  document.getElementById('tabRegisterBtn').classList.toggle('is-active', tab === 'register');
  document.getElementById('tabAdminBtn').classList.toggle('is-active', tab === 'admin');
  document.getElementById('err-login').textContent = '';
  document.getElementById('err-register').textContent = '';

  if (tab === 'register') {
    loginF.classList.add('hidden');
    regF.classList.remove('hidden');
    document.getElementById('authModalHeading').textContent = 'Create Citizen Account';
  } else if (tab === 'admin') {
    regF.classList.add('hidden');
    loginF.classList.remove('hidden');
    document.getElementById('authModalHeading').textContent = 'Administrator Sign In';
    document.getElementById('loginSubmitBtn').textContent = 'Sign In as Administrator';
  } else {
    regF.classList.add('hidden');
    loginF.classList.remove('hidden');
    document.getElementById('authModalHeading').textContent = 'Citizen Sign In';
    document.getElementById('loginSubmitBtn').textContent = 'Sign In';
  }
}

async function logoutAccount() {
  try {
    if (authToken) await apiFetch('/api/auth/logout', { method: 'POST' });
  } catch (e) {}
  clearSession();
  document.getElementById('adminShell').classList.add('hidden');
  document.getElementById('publicShell').classList.remove('hidden');
  navigateTo('home');
  showToast('Logged out successfully.');
}

async function refreshNotificationBadge() {
  if (!authToken) return;
  try {
    const list = await apiFetch('/api/notifications');
    const unread = list.filter((n) => !n.is_read).length;
    document.getElementById('navNotifBadge').textContent = String(unread);
    const mBadge = document.getElementById('mobileNotifBadge');
    if (mBadge) mBadge.textContent = String(unread);
  } catch (e) {}
}

async function openProfileModal() {
  if (!currentUser) {
    openAuthModal('login');
    return;
  }
  document.getElementById('profName').value = currentUser.full_name;
  document.getElementById('profMobile').value = currentUser.mobile;
  document.getElementById('profileModal').classList.add('is-open');

  try {
    const [mine, notifs] = await Promise.all([apiFetch('/api/complaints/mine'), apiFetch('/api/notifications')]);
    document.getElementById('myComplaintsList').innerHTML = mine.length
      ? mine.map((c) => `
        <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:8px; padding:8px 10px; border:1px solid var(--border); border-radius:8px; font-size:13px;">
          <div><strong>${esc(c.complaint_code)}</strong> &middot; ${esc(c.title)}</div>
          <div style="display:flex; gap:8px; align-items:center;">${statusBadge(c.status)} <button class="btn btn-outline-navy btn-sm" onclick="closeProfileModal(); trackById('${esc(c.complaint_code)}')">Track</button></div>
        </div>`).join('')
      : '<div style="font-size:13px; color:var(--text-muted);">No complaints submitted under this account yet.</div>';

    document.getElementById('myNotificationsList').innerHTML = notifs.length
      ? notifs.map((n) => `
        <div style="padding:8px 10px; border:1px solid var(--border); border-radius:8px; background:${n.is_read ? 'transparent' : 'var(--teal-soft)'}; font-size:13px;">
          <strong>${esc(n.title)}</strong> <span style="font-size:11.5px; color:var(--text-muted);">(${new Date(n.created_at).toLocaleString()})</span>
          <div>${esc(n.message)}</div>
          ${n.is_read ? '' : `<button class="link-btn" style="color:var(--teal); font-size:12px; font-weight:600; margin-top:4px;" onclick="markNotifRead(${n.id})">Mark as read</button>`}
        </div>`).join('')
      : '<div style="font-size:13px; color:var(--text-muted);">No notifications yet.</div>';
  } catch (err) {
    showToast(err.message);
  }
}

function closeProfileModal() {
  document.getElementById('profileModal').classList.remove('is-open');
}

async function markNotifRead(id) {
  await apiFetch(`/api/notifications/${id}/read`, { method: 'PATCH' });
  openProfileModal();
  refreshNotificationBadge();
}

function initAuthListeners() {
  document.getElementById('loginForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const errEl = document.getElementById('err-login');
    errEl.textContent = '';
    try {
      const data = await apiFetch('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({
          identifier: document.getElementById('loginIdentifier').value.trim(),
          password: document.getElementById('loginPassword').value
        })
      });
      if (authMode === 'admin' && data.user.role !== 'admin') {
        errEl.textContent = 'This account does not have administrator privileges.';
        return;
      }
      authToken = data.access_token;
      currentUser = data.user;
      localStorage.setItem(TOKEN_KEY, authToken);
      localStorage.setItem(USER_KEY, JSON.stringify(currentUser));
      updateAuthUI();
      closeAuthModal();
      e.target.reset();
      showToast(`Signed in as ${currentUser.full_name}`);
      if (currentUser.role === 'admin' && authMode === 'admin') {
        enterAdminDashboard();
      }
    } catch (err) {
      errEl.textContent = err.message;
    }
  });

  document.getElementById('registerForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const errEl = document.getElementById('err-register');
    errEl.textContent = '';
    try {
      const data = await apiFetch('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify({
          full_name: document.getElementById('regName').value.trim(),
          email: document.getElementById('regEmail').value.trim(),
          mobile: document.getElementById('regMobile').value.trim(),
          password: document.getElementById('regPwd').value
        })
      });
      authToken = data.access_token;
      currentUser = data.user;
      localStorage.setItem(TOKEN_KEY, authToken);
      localStorage.setItem(USER_KEY, JSON.stringify(currentUser));
      updateAuthUI();
      closeAuthModal();
      e.target.reset();
      loadPublicStats();
      showToast(`Welcome, ${currentUser.full_name}! Account created.`);
    } catch (err) {
      errEl.textContent = err.message;
    }
  });

  document.getElementById('profileForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      const updated = await apiFetch('/api/users/me', {
        method: 'PUT',
        body: JSON.stringify({
          full_name: document.getElementById('profName').value.trim(),
          mobile: document.getElementById('profMobile').value.trim()
        })
      });
      currentUser = updated;
      localStorage.setItem(USER_KEY, JSON.stringify(currentUser));
      updateAuthUI();
      showToast('Profile updated.');
    } catch (err) {
      showToast(err.message);
    }
  });
}
