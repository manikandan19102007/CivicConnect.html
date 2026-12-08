/* ==========================================================================
   COMPLAINTS: SUBMISSION, AI ASSIST, TRACKING & PUBLIC EXPLORER
   ========================================================================== */
let publicComplaints = [];
let reportCoords = null;
let lastSubmittedCode = null;

const TRACK_STAGES = [
  { key: 'Submitted', icon: 'file-plus' },
  { key: 'Under Review', icon: 'eye' },
  { key: 'Assigned', icon: 'user-check' },
  { key: 'In Progress', icon: 'wrench' },
  { key: 'Resolved', icon: 'check-circle-2' }
];

async function loadPublicStats() {
  try {
    const stats = await apiFetch('/api/complaints/stats/public');
    document.getElementById('statTotal').textContent = Number(stats.total_complaints).toLocaleString();
    document.getElementById('statResolved').textContent = Number(stats.resolved_complaints).toLocaleString();
    document.getElementById('statActive').textContent = Number(stats.active_complaints).toLocaleString();
    document.getElementById('statCitizens').textContent = Number(stats.registered_citizens).toLocaleString();
  } catch (e) {}
}

async function trackById(code) {
  navigateTo('track');
  document.getElementById('trackIdInput').value = code;
  const resCard = document.getElementById('trackResultCard');
  const notFound = document.getElementById('trackNotFound');

  try {
    const item = await apiFetch(`/api/complaints/${encodeURIComponent(code.trim())}`);
    notFound.classList.add('hidden');
    resCard.classList.remove('hidden');

    document.getElementById('tId').textContent = item.complaint_code;
    document.getElementById('tStatusBadge').outerHTML = `<span id="tStatusBadge">${statusBadge(item.status)}</span>`;
    document.getElementById('tPriorityBadge').outerHTML = `<span id="tPriorityBadge">${priorityBadge(item.priority)}</span>`;
    document.getElementById('tTitle').textContent = item.title;
    document.getElementById('tDate').textContent = new Date(item.created_at).toLocaleDateString();
    document.getElementById('tDept').textContent = item.assigned_department;
    document.getElementById('tCat').textContent = item.category;
    document.getElementById('tLoc').textContent = `${item.location}, ${item.area}, ${item.city}`;
    document.getElementById('tDesc').textContent = item.description;
    document.getElementById('tRemarks').textContent = item.admin_remarks || 'No remarks yet.';
    document.getElementById('tPhoto').src = resolveImg(item.image_url);

    if (item.status === 'Rejected') {
      document.getElementById('tTimeline').innerHTML = `
        <div class="stage-node" style="grid-column:1 / -1; border-color:var(--red); background:var(--red-soft); color:var(--red);">
          <div class="stage-node__label">Rejected: ${esc(item.admin_remarks)}</div>
        </div>`;
    } else {
      const idx = TRACK_STAGES.findIndex((s) => s.key === item.status);
      document.getElementById('tTimeline').innerHTML = TRACK_STAGES.map((st, i) => {
        const cls = i < idx ? 'is-done' : i === idx ? 'is-current' : '';
        return `
          <div class="stage-node ${cls}">
            <div class="stage-node__icon"><i data-lucide="${st.icon}" width="17" height="17"></i></div>
            <div class="stage-node__label">${st.key}</div>
          </div>`;
      }).join('');
    }
    if (window.lucide) lucide.createIcons();
  } catch (err) {
    resCard.classList.add('hidden');
    notFound.classList.remove('hidden');
  }
}

async function loadPublicComplaints() {
  const search = document.getElementById('eSearch').value.trim();
  const category = document.getElementById('eCatFilter').value;
  const statusF = document.getElementById('eStatusFilter').value;
  const locationF = document.getElementById('eLocationFilter').value;

  const qs = new URLSearchParams();
  if (search) qs.set('search', search);
  if (category && category !== 'All') qs.set('category', category);
  if (statusF && statusF !== 'All') qs.set('status_filter', statusF);
  if (locationF && locationF !== 'All') qs.set('location', locationF);

  try {
    publicComplaints = await apiFetch(`/api/complaints?${qs.toString()}`);
    const sel = document.getElementById('eLocationFilter');
    if (sel.options.length <= 1) {
      const areas = Array.from(new Set(publicComplaints.map((c) => c.area))).sort();
      sel.innerHTML = '<option value="All">All Locations</option>' + areas.map((a) => `<option value="${esc(a)}">${esc(a)}</option>`).join('');
    }
    const grid = document.getElementById('exploreGrid');
    if (!publicComplaints.length) {
      grid.innerHTML = '<div class="card card-padded" style="grid-column:1 / -1; text-align:center; color:var(--text-muted);">No matching public complaints found.</div>';
      return;
    }
    grid.innerHTML = publicComplaints.map((c) => `
      <article class="complaint-card">
        <img class="complaint-card__img" src="${esc(resolveImg(c.image_url))}" alt="${esc(c.category)} photo" loading="lazy" />
        <div class="complaint-card__body">
          <div class="complaint-card__top">
            <strong style="font-size:12.5px; color:var(--teal);">${esc(c.complaint_code)}</strong>
            ${statusBadge(c.status)}
          </div>
          <h3 style="font-size:16px;">${esc(c.title)}</h3>
          <div style="font-size:13px; color:var(--text-muted);"><strong>${esc(c.category)}</strong> &middot; ${esc(c.area)}, ${esc(c.city)}</div>
          <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
            ${priorityBadge(c.priority)}
            <span style="font-size:12px; color:var(--text-muted);">${new Date(c.created_at).toLocaleDateString()}</span>
          </div>
          <div class="complaint-card__footer">
            <span>${esc(c.assigned_department)}</span>
            <button type="button" class="btn btn-outline-navy btn-sm" onclick="trackById('${esc(c.complaint_code)}')">Track &rarr;</button>
          </div>
        </div>
      </article>`).join('');
  } catch (err) {
    document.getElementById('exploreGrid').innerHTML = `<div class="card card-padded" style="grid-column:1/-1; text-align:center; color:var(--red);">${esc(err.message)}</div>`;
  }
}

function initComplaintListeners() {
  document.getElementById('gpsBtn').addEventListener('click', () => {
    const statusEl = document.getElementById('gpsStatus');
    if (!navigator.geolocation) {
      statusEl.textContent = 'Geolocation not supported. Enter address manually.';
      return;
    }
    statusEl.textContent = 'Requesting GPS coordinates...';
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lat = Number(pos.coords.latitude.toFixed(5));
        const lng = Number(pos.coords.longitude.toFixed(5));
        reportCoords = { lat, lng };
        document.getElementById('rLocation').value = `GPS Pin (${lat}, ${lng})`;
        statusEl.textContent = `GPS captured: ${lat}, ${lng}`;
        showToast('GPS location captured!');
      },
      () => {
        statusEl.textContent = 'GPS permission denied. Please type your street or landmark manually.';
      }
    );
  });

  document.getElementById('rPhoto').addEventListener('change', (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
      document.getElementById('rPhotoPreviewImg').src = ev.target.result;
      document.getElementById('rPhotoName').textContent = file.name;
      document.getElementById('rPhotoPreviewWrap').classList.add('is-visible');
    };
    reader.readAsDataURL(file);
  });

  document.getElementById('rPhotoRemoveBtn').addEventListener('click', () => {
    document.getElementById('rPhoto').value = '';
    document.getElementById('rPhotoPreviewWrap').classList.remove('is-visible');
  });

  document.getElementById('aiAssistBtn').addEventListener('click', async () => {
    const desc = document.getElementById('rDesc').value.trim();
    const title = document.getElementById('rTitle').value.trim();
    if (desc.length < 5) {
      showToast('Write a brief description first so AI Assist can analyze it.');
      return;
    }
    try {
      const res = await apiFetch('/api/complaints/ai-assist', {
        method: 'POST',
        body: JSON.stringify({
          title,
          description: desc,
          area: document.getElementById('rArea').value.trim(),
          city: document.getElementById('rCity').value.trim()
        })
      });
      const box = document.getElementById('aiAssistResult');
      const dupsHtml = res.potential_duplicates.length
        ? `<div style="margin-top:6px; color:var(--orange);"><strong>Potential Duplicates Detected:</strong> ${res.potential_duplicates.map((d) => `${esc(d.complaint_code)} (${esc(d.title)}, ${d.similarity_percent}% match)`).join('; ')}</div>`
        : '';
      box.innerHTML = `
        <div><strong>${esc(res.ai_disclaimer)}</strong></div>
        <div style="margin-top:4px;">Suggested Category: <strong>${esc(res.suggested_category)}</strong> &middot; Priority: <strong>${esc(res.suggested_priority)}</strong> &middot; Dept: <strong>${esc(res.suggested_department)}</strong></div>
        <div style="margin-top:4px;">Polished Description: <em>${esc(res.improved_description)}</em></div>
        ${dupsHtml}
        <div style="margin-top:8px;"><button type="button" class="btn btn-teal btn-sm" id="applyAiBtn">Apply Suggestions</button></div>
      `;
      box.classList.remove('hidden');
      document.getElementById('applyAiBtn').onclick = () => {
        const catEl = document.getElementById('rCategory');
        if ([...catEl.options].some((o) => o.value === res.suggested_category)) catEl.value = res.suggested_category;
        document.getElementById('rPriority').value = res.suggested_priority;
        document.getElementById('rDesc').value = res.improved_description;
        showToast('AI suggestions applied!');
      };
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById('reportForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    ['rName', 'rEmail', 'rMobile', 'rCategory', 'rTitle', 'rDesc', 'rCity', 'rArea', 'rLocation'].forEach((f) => {
      const el = document.getElementById(`err-${f}`);
      if (el) el.textContent = '';
    });

    const name = document.getElementById('rName').value.trim();
    const email = document.getElementById('rEmail').value.trim();
    const mobile = document.getElementById('rMobile').value.trim();
    const category = document.getElementById('rCategory').value;
    const priority = document.getElementById('rPriority').value;
    const title = document.getElementById('rTitle').value.trim();
    const desc = document.getElementById('rDesc').value.trim();
    const city = document.getElementById('rCity').value.trim();
    const area = document.getElementById('rArea').value.trim();
    const location = document.getElementById('rLocation').value.trim();

    let valid = true;
    if (!name) { document.getElementById('err-rName').textContent = 'Name is required.'; valid = false; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { document.getElementById('err-rEmail').textContent = 'Valid email required.'; valid = false; }
    if (mobile.replace(/\D/g, '').length < 10) { document.getElementById('err-rMobile').textContent = '10-digit mobile required.'; valid = false; }
    if (!category) { document.getElementById('err-rCategory').textContent = 'Select a category.'; valid = false; }
    if (title.length < 4) { document.getElementById('err-rTitle').textContent = 'Enter a descriptive title.'; valid = false; }
    if (desc.length < 8) { document.getElementById('err-rDesc').textContent = 'Description must be at least 8 characters.'; valid = false; }
    if (!city) { document.getElementById('err-rCity').textContent = 'City required.'; valid = false; }
    if (!area) { document.getElementById('err-rArea').textContent = 'Area required.'; valid = false; }
    if (!location) { document.getElementById('err-rLocation').textContent = 'Location required.'; valid = false; }
    if (!valid) { showToast('Please fix highlighted fields.'); return; }

    const fd = new FormData();
    fd.append('citizen_name', name);
    fd.append('citizen_email', email);
    fd.append('citizen_mobile', mobile);
    fd.append('category', category);
    fd.append('priority', priority);
    fd.append('title', title);
    fd.append('description', desc);
    fd.append('city', city);
    fd.append('area', area);
    fd.append('location', location);
    if (reportCoords) {
      fd.append('latitude', String(reportCoords.lat));
      fd.append('longitude', String(reportCoords.lng));
    }
    const photoFile = document.getElementById('rPhoto').files[0];
    if (photoFile) fd.append('photo', photoFile);

    try {
      const created = await apiFetch('/api/complaints', { method: 'POST', body: fd });
      lastSubmittedCode = created.complaint_code;
      document.getElementById('submittedComplaintId').textContent = created.complaint_code;
      document.getElementById('submittedComplaintNote').textContent = `"${created.title}" assigned to ${created.assigned_department}.`;
      document.getElementById('reportSuccessBox').classList.remove('hidden');
      document.getElementById('aiAssistResult').classList.add('hidden');
      e.target.reset();
      document.getElementById('rCity').value = 'Metro City';
      document.getElementById('rPhotoPreviewWrap').classList.remove('is-visible');
      reportCoords = null;
      loadPublicStats();
      refreshNotificationBadge();
      showToast(`Complaint ${created.complaint_code} saved to database!`);
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById('goTrackSubmittedBtn').addEventListener('click', () => {
    if (lastSubmittedCode) trackById(lastSubmittedCode);
  });

  document.getElementById('trackSearchForm').addEventListener('submit', (e) => {
    e.preventDefault();
    const val = document.getElementById('trackIdInput').value.trim();
    if (!val) { showToast('Enter a Complaint ID.'); return; }
    trackById(val);
  });

  ['eSearch', 'eCatFilter', 'eStatusFilter', 'eLocationFilter'].forEach((id) => {
    document.getElementById(id).addEventListener('input', loadPublicComplaints);
    document.getElementById(id).addEventListener('change', loadPublicComplaints);
  });
}
