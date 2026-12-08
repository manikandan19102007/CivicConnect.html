/* ==========================================================================
   ADMIN DASHBOARD: ANALYTICS CHARTS, COMPLAINT MANAGEMENT, USERS & LOGS
   ========================================================================== */
let adminComplaints = [];
let adminAnalyticsData = null;
let activeAdminTab = 'overview';
let editingAdminCode = null;

function toggleAdminSidebar(forceState) {
  const sidebar = document.getElementById('adminSidebar');
  if (!sidebar) return;
  if (typeof forceState === 'boolean') {
    sidebar.classList.toggle('is-mobile-open', forceState);
  } else {
    sidebar.classList.toggle('is-mobile-open');
  }
}

function enterAdminDashboard() {
  if (!currentUser || currentUser.role !== 'admin' || !authToken) {
    openAuthModal('admin');
    return;
  }
  document.getElementById('publicShell').classList.add('hidden');
  document.getElementById('adminShell').classList.remove('hidden');
  switchAdminTab('overview');
}

function logoutAdmin() {
  toggleAdminSidebar(false);
  document.getElementById('adminShell').classList.add('hidden');
  document.getElementById('publicShell').classList.remove('hidden');
  navigateTo('home');
}

function switchAdminTab(tab) {
  activeAdminTab = tab;
  toggleAdminSidebar(false);
  document.querySelectorAll('[data-admin-tab]').forEach((b) => b.classList.toggle('is-active', b.dataset.adminTab === tab));

  const titles = {
    overview: 'Dashboard Overview & Analytics',
    all: 'All Complaints',
    pending: 'Pending Complaints',
    progress: 'In Progress Complaints',
    resolved: 'Resolved Complaints',
    users: 'Registered Users',
    departments: 'Municipal Departments',
    reports: 'Analytics & Reports',
    versions: 'Website Versions & Rollback',
    audit: 'Security Audit Logs',
    password: 'Change Account Password'
  };
  document.getElementById('adminPageTitle').textContent = titles[tab] || 'Dashboard';

  [
    'adminOverviewSection',
    'adminTableSection',
    'adminUsersSection',
    'adminDeptsSection',
    'adminReportsSection',
    'adminVersionsSection',
    'adminAuditSection',
    'adminPasswordSection'
  ].forEach((id) => document.getElementById(id).classList.add('hidden'));

  if (tab === 'users') {
    document.getElementById('adminUsersSection').classList.remove('hidden');
    loadAdminUsers();
  } else if (tab === 'departments') {
    document.getElementById('adminDeptsSection').classList.remove('hidden');
    loadAdminAnalyticsAndDepts();
  } else if (tab === 'reports') {
    document.getElementById('adminReportsSection').classList.remove('hidden');
    loadAdminAnalyticsAndDepts();
  } else if (tab === 'versions') {
    document.getElementById('adminVersionsSection').classList.remove('hidden');
    loadSiteVersions();
  } else if (tab === 'audit') {
    document.getElementById('adminAuditSection').classList.remove('hidden');
    loadAuditLogs();
  } else if (tab === 'password') {
    document.getElementById('adminPasswordSection').classList.remove('hidden');
  } else {
    if (tab === 'overview') {
      document.getElementById('adminOverviewSection').classList.remove('hidden');
      loadAdminAnalyticsAndDepts();
    }
    document.getElementById('adminTableSection').classList.remove('hidden');
    loadAdminComplaints();
  }
  if (window.lucide) lucide.createIcons();
}

async function loadAdminComplaints() {
  const qs = new URLSearchParams();
  const q = document.getElementById('aSearch').value.trim();
  const cat = document.getElementById('aCatFilter').value;
  if (q) qs.set('search', q);
  if (cat && cat !== 'All') qs.set('category', cat);
  if (activeAdminTab === 'pending') qs.set('status_filter', 'Pending');
  else if (activeAdminTab === 'progress') qs.set('status_filter', 'In Progress');
  else if (activeAdminTab === 'resolved') qs.set('status_filter', 'Resolved');

  try {
    adminComplaints = await apiFetch(`/api/admin/complaints?${qs.toString()}`);
    const tbody = document.getElementById('adminTableBody');
    if (!adminComplaints.length) {
      tbody.innerHTML = '<tr><td colspan="9" style="text-align:center; padding:26px; color:var(--text-muted);">No complaints found.</td></tr>';
      return;
    }
    tbody.innerHTML = adminComplaints.map((c) => `
      <tr>
        <td><strong style="color:var(--teal);">${esc(c.complaint_code)}</strong></td>
        <td>
          <div style="font-weight:600;">${esc(c.citizen_name)}</div>
          <div style="font-size:12px; color:var(--text-muted);">${esc(c.citizen_mobile)} &middot; ${esc(c.citizen_email)}</div>
        </td>
        <td>
          <div style="font-weight:600;">${esc(c.category)}</div>
          <div style="font-size:12px; color:var(--text-muted); max-width:210px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(c.title)}</div>
        </td>
        <td>${esc(c.location)}, ${esc(c.area)}</td>
        <td>${esc(c.assigned_department)}</td>
        <td>${new Date(c.created_at).toLocaleDateString()}</td>
        <td>${priorityBadge(c.priority)}</td>
        <td>${statusBadge(c.status)}</td>
        <td>
          <div style="display:flex; gap:6px;">
            <button type="button" class="btn btn-navy btn-sm btn-rect" onclick="openAdminDetail('${esc(c.complaint_code)}')">View Details</button>
            <button type="button" class="btn btn-danger btn-sm btn-rect" onclick="deleteAdminComplaint('${esc(c.complaint_code)}')">Delete</button>
          </div>
        </td>
      </tr>`).join('');
  } catch (err) {
    showToast(err.message);
  }
}

function drawBarChart(canvasId, labels, values, barColor) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const parentWidth = canvas.parentElement ? canvas.parentElement.clientWidth - 40 : 480;
  canvas.width = Math.max(260, parentWidth);
  const ctx = canvas.getContext('2d');
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  if (!labels.length) return;

  const maxVal = Math.max(1, ...values);
  const padL = 26, padB = 34, padT = 18, padR = 14;
  const chartW = w - padL - padR;
  const chartH = h - padT - padB;
  const step = chartW / labels.length;
  const barW = Math.min(44, Math.max(14, step * 0.56));

  ctx.font = '11px Inter, sans-serif';
  ctx.textAlign = 'center';

  labels.forEach((lbl, i) => {
    const val = values[i];
    const barH = (val / maxVal) * chartH;
    const x = padL + i * step + (step - barW) / 2;
    const y = padT + chartH - barH;
    ctx.fillStyle = barColor;
    ctx.fillRect(x, y, barW, barH);
    ctx.fillStyle = '#475569';
    ctx.fillText(String(val), x + barW / 2, y - 5);
    const shortLbl = lbl.length > 9 ? lbl.slice(0, 8) + '…' : lbl;
    ctx.fillText(shortLbl, x + barW / 2, h - 10);
  });
}

async function loadAdminAnalyticsAndDepts() {
  try {
    const data = await apiFetch('/api/admin/analytics');
    adminAnalyticsData = data;
    document.getElementById('akTotal').textContent = data.summary.total;
    document.getElementById('akPending').textContent = data.summary.pending;
    document.getElementById('akProgress').textContent = data.summary.in_progress;
    document.getElementById('akResolved').textContent = data.summary.resolved;

    drawBarChart('adminMonthChart', Object.keys(data.by_month), Object.values(data.by_month), '#142B45');
    drawBarChart('adminCatChart', Object.keys(data.by_category), Object.values(data.by_category), '#138A82');

    document.getElementById('adminDeptsGrid').innerHTML = data.departments.map((d) => `
      <div class="card card-padded">
        <h3 style="margin-bottom:6px;">${esc(d.name)}</h3>
        <p style="font-size:13px; color:var(--text-muted); margin-bottom:8px;">${esc(d.description)}</p>
        <div style="font-size:13px;">SLA Target: <strong>${d.sla_hours}h</strong> &middot; Assigned: <strong>${data.by_department[d.name] || 0}</strong></div>
      </div>`).join('');

    const total = Math.max(1, data.summary.total);
    document.getElementById('adminReportBreakdown').innerHTML = Object.entries(data.by_category).map(([cat, count]) => {
      const pct = Math.round((count / total) * 100);
      return `
        <div style="margin-bottom:14px;">
          <div style="display:flex; justify-content:space-between; font-size:13.5px; font-weight:600; margin-bottom:5px;">
            <span>${esc(cat)}</span><span>${count} (${pct}%)</span>
          </div>
          <div style="height:8px; background:var(--bg-light); border-radius:99px; overflow:hidden;">
            <div style="height:100%; width:${pct}%; background:var(--teal);"></div>
          </div>
        </div>`;
    }).join('');
  } catch (err) {
    showToast(err.message);
  }
}

function openAdminDetail(code) {
  const c = adminComplaints.find((x) => x.complaint_code === code);
  if (!c) return;
  editingAdminCode = code;
  document.getElementById('adId').textContent = c.complaint_code;
  document.getElementById('adTitle').textContent = c.title;
  document.getElementById('adPhoto').src = resolveImg(c.image_url);
  document.getElementById('adCitizen').textContent = c.citizen_name;
  document.getElementById('adEmail').textContent = c.citizen_email;
  document.getElementById('adMobile').textContent = c.citizen_mobile;
  document.getElementById('adDate').textContent = new Date(c.created_at).toLocaleString();
  document.getElementById('adCat').textContent = c.category;
  document.getElementById('adPriority').textContent = c.priority;
  document.getElementById('adLoc').textContent = `${c.location}, ${c.area}, ${c.city}`;
  document.getElementById('adCoords').textContent = c.latitude && c.longitude ? `${c.latitude}, ${c.longitude}` : 'Not provided';
  document.getElementById('adDesc').textContent = `${c.description}${c.ai_summary ? '\n\n' + c.ai_summary : ''}`;
  document.getElementById('adAssignDept').value = c.assigned_department;
  document.getElementById('adStatus').value = c.status;
  document.getElementById('adRemarks').value = c.admin_remarks || '';
  document.getElementById('adminDetailModal').classList.add('is-open');
}

function closeAdminDetailModal() {
  document.getElementById('adminDetailModal').classList.remove('is-open');
  editingAdminCode = null;
}

async function deleteAdminComplaint(code) {
  if (!confirm(`Delete complaint ${code}?`)) return;
  try {
    await apiFetch(`/api/admin/complaints/${encodeURIComponent(code)}`, { method: 'DELETE' });
    loadAdminComplaints();
    loadAdminAnalyticsAndDepts();
    loadPublicStats();
    showToast(`Deleted ${code}`);
  } catch (err) {
    showToast(err.message);
  }
}

async function loadAdminUsers() {
  const users = await apiFetch('/api/admin/users');
  document.getElementById('adminUsersBody').innerHTML = users.map((u) => `
    <tr>
      <td>#${u.id}</td>
      <td><strong>${esc(u.full_name)}</strong></td>
      <td>${esc(u.email)}</td>
      <td>${esc(u.mobile)}</td>
      <td><span class="badge ${u.role === 'admin' ? 'badge-assigned' : 'badge-submitted'}">${esc(u.role)}</span></td>
      <td>${new Date(u.created_at).toLocaleDateString()}</td>
    </tr>`).join('');
}

async function loadSiteVersions() {
  const versions = await apiFetch('/api/admin/site-versions');
  document.getElementById('adminVersionsBody').innerHTML = versions.map((v) => `
    <tr>
      <td><strong>v${v.version_number}</strong></td>
      <td>${esc(v.change_summary)}</td>
      <td>${esc(v.changed_by)}</td>
      <td>${new Date(v.created_at).toLocaleString()}</td>
      <td><button type="button" class="btn btn-outline-navy btn-sm btn-rect" onclick="rollbackVersion(${v.version_number})">Restore</button></td>
    </tr>`).join('');
}

async function rollbackVersion(verNum) {
  try {
    const res = await apiFetch(`/api/admin/site-versions/${verNum}/rollback`, { method: 'POST' });
    applySiteConfig(res.site_config);
    loadSiteVersions();
    showToast(res.message);
  } catch (err) {
    showToast(err.message);
  }
}

async function loadAuditLogs() {
  const logs = await apiFetch('/api/admin/audit-logs');
  document.getElementById('adminAuditBody').innerHTML = logs.map((l) => `
    <tr>
      <td>${new Date(l.created_at).toLocaleString()}</td>
      <td>${esc(l.actor_email)}</td>
      <td><strong>${esc(l.action)}</strong></td>
      <td>${esc(l.target)}</td>
      <td>${esc(l.details)}</td>
      <td>${esc(l.ip_address)}</td>
    </tr>`).join('');
}

function exportCsv() {
  const header = ['ID', 'Citizen', 'Category', 'Area', 'City', 'Date', 'Priority', 'Status', 'Department'];
  const rows = adminComplaints.map((c) => [c.complaint_code, c.citizen_name, c.category, c.area, c.city, c.created_at, c.priority, c.status, c.assigned_department]);
  const csv = [header, ...rows].map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'civicconnect_complaints_report.csv';
  a.click();
  URL.revokeObjectURL(url);
  showToast('Exported CSV report');
}

function initAdminListeners() {
  document.getElementById('aSearch').addEventListener('input', loadAdminComplaints);
  document.getElementById('aCatFilter').addEventListener('change', loadAdminComplaints);

  document.getElementById('adminUpdateForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!editingAdminCode) return;
    try {
      await apiFetch(`/api/admin/complaints/${encodeURIComponent(editingAdminCode)}`, {
        method: 'PATCH',
        body: JSON.stringify({
          assigned_department: document.getElementById('adAssignDept').value,
          status: document.getElementById('adStatus').value,
          admin_remarks: document.getElementById('adRemarks').value.trim()
        })
      });
      closeAdminDetailModal();
      loadAdminComplaints();
      loadAdminAnalyticsAndDepts();
      loadPublicStats();
      showToast(`Complaint ${editingAdminCode} updated.`);
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById('changePwdForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const errEl = document.getElementById('cpError');
    errEl.textContent = '';
    const cur = document.getElementById('cpCurrent').value;
    const nw = document.getElementById('cpNew').value;
    const cnf = document.getElementById('cpConfirm').value;
    if (nw !== cnf) { errEl.textContent = 'Passwords do not match.'; return; }
    try {
      const res = await apiFetch('/api/auth/change-password', {
        method: 'POST',
        body: JSON.stringify({ current_password: cur, new_password: nw })
      });
      e.target.reset();
      showToast(res.message);
    } catch (err) {
      errEl.textContent = err.message;
    }
  });

  window.addEventListener('resize', () => {
    if (adminAnalyticsData && !document.getElementById('adminShell').classList.contains('hidden')) {
      drawBarChart('adminMonthChart', Object.keys(adminAnalyticsData.by_month), Object.values(adminAnalyticsData.by_month), '#142B45');
      drawBarChart('adminCatChart', Object.keys(adminAnalyticsData.by_category), Object.values(adminAnalyticsData.by_category), '#138A82');
    }
  });
}
