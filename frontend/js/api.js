/* ==========================================================================
   API CLIENT, SHARED STATE & UI HELPERS
   ========================================================================== */
const API_BASE =
  window.location.protocol === 'file:' || window.location.port === '5500' || window.location.port === '3000'
    ? 'http://127.0.0.1:8000'
    : '';

const TOKEN_KEY = 'civicconnect_jwt_token';
const USER_KEY = 'civicconnect_user_profile';
const JARVIS_SESSION_KEY = 'civicconnect_jarvis_session';

let authToken = localStorage.getItem(TOKEN_KEY) || '';
let currentUser = null;
try {
  currentUser = JSON.parse(localStorage.getItem(USER_KEY) || 'null');
} catch (e) {
  currentUser = null;
}

let jarvisSessionId = localStorage.getItem(JARVIS_SESSION_KEY);
if (!jarvisSessionId) {
  jarvisSessionId = 'sess_' + Math.random().toString(36).slice(2, 10);
  localStorage.setItem(JARVIS_SESSION_KEY, jarvisSessionId);
}

let siteConfig = {
  theme: 'light',
  hero_heading: 'Make Your Neighbourhood Better.',
  hero_highlight: 'Better.',
  hero_description: 'Report civic problems in your community, track their progress, and help build cleaner, safer cities.',
  hero_image: 'https://images.unsplash.com/photo-1783753444828-1b26a45a4169?auto=format&fit=crop&w=1600&q=80',
  hero_buttons: [
    { id: 'btn-report', label: 'Report an Issue', action: 'report', style: 'teal' },
    { id: 'btn-track', label: 'Track Complaint', action: 'track', style: 'outline' }
  ],
  complaint_categories: [
    'Road Damage',
    'Drainage Problems',
    'Garbage Overflow',
    'Streetlight Failure',
    'Water Leakage',
    'Public Infrastructure Damage',
    'Other Civic Issues'
  ],
  extra_sections: [],
  footer_text: 'Better Cities. Faster Solutions. Empowering citizens and municipal authorities to collaborate on cleaner, safer neighbourhoods.',
  footer_copyright: '© 2026 CivicConnect. All Rights Reserved.'
};

async function apiFetch(path, options = {}) {
  const headers = Object.assign({}, options.headers || {});
  if (authToken) headers['Authorization'] = `Bearer ${authToken}`;
  if (!(options.body instanceof FormData) && options.body && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  const res = await fetch(`${API_BASE}${path}`, Object.assign({}, options, { headers }));
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && authToken && typeof clearSession === 'function') {
      clearSession();
    }
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

function showToast(message) {
  const el = document.getElementById('toast');
  if (!el) return;
  el.textContent = message;
  el.classList.add('is-visible');
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => el.classList.remove('is-visible'), 3600);
}

function esc(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function resolveImg(url) {
  if (!url) return 'https://images.unsplash.com/photo-1414694762283-acccc27bca85?auto=format&fit=crop&w=1000&q=80';
  if (url.startsWith('/uploads/') && API_BASE) return `${API_BASE}${url}`;
  return url;
}

function statusBadge(status) {
  const map = {
    'Submitted': 'badge-submitted',
    'Under Review': 'badge-acknowledged',
    'Assigned': 'badge-assigned',
    'In Progress': 'badge-progress',
    'Resolved': 'badge-resolved',
    'Rejected': 'prio-urgent'
  };
  return `<span class="badge ${map[status] || 'badge-submitted'}">${esc(status)}</span>`;
}

function priorityBadge(priority) {
  const map = {
    'Critical': 'prio-urgent',
    'Urgent': 'prio-urgent',
    'High': 'prio-high',
    'Medium': 'prio-medium',
    'Low': 'prio-low'
  };
  return `<span class="badge ${map[priority] || 'prio-medium'}">${esc(priority)}</span>`;
}
