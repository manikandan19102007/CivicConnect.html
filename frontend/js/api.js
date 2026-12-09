/* ==========================================================================
   API CLIENT, SHARED STATE & UI HELPERS
   ========================================================================== */
const PRODUCTION_API_URL = 'https://civicconnect-five-wine.vercel.app';
const _urlParams = new URLSearchParams(window.location.search);
if (_urlParams.get('api')) {
  localStorage.setItem('civicconnect_api_base', _urlParams.get('api').replace(/\/+$/, ''));
}
const _savedApi = localStorage.getItem('civicconnect_api_base') || '';
const IS_STATIC_HOST = false;

const API_BASE = _savedApi
  ? _savedApi
  : (window.location.protocol === 'file:' || window.location.port === '5500' || window.location.port === '3000'
    ? 'http://127.0.0.1:8000'
    : (window.location.hostname.endsWith('github.io') ? PRODUCTION_API_URL : ''));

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
  if (IS_STATIC_HOST) {
    return _staticPagesFallback(path, options);
  }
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

function _getStaticComplaints() {
  const KEY = 'civicconnect_pages_demo_complaints_v1';
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) return JSON.parse(raw);
  } catch (e) {}
  const seed = [
    {
      id: 1, complaint_code: 'CC-2026-1001', category: 'Road Damage',
      title: 'Asphalt surface crater near Central Bus Stand',
      description: 'Deep pothole in the left lane causing traffic congestion and unsafe swerving for two-wheelers.',
      city: 'Metro City', area: 'City Center', location: 'MG Road & Central Bus Junction',
      priority: 'Critical', status: 'In Progress', assigned_department: 'Roads & Infrastructure',
      image_url: 'https://images.unsplash.com/photo-1592494850005-0c7e7e8345a0?auto=format&fit=crop&w=1000&q=80',
      admin_remarks: 'Road milling and asphalt patching unit dispatched for night repair.',
      ai_summary: '', created_at: '2026-12-05T09:00:00Z', updated_at: '2026-12-05T14:00:00Z', history: []
    },
    {
      id: 2, complaint_code: 'CC-2026-1002', category: 'Garbage Overflow',
      title: 'Overflowing community waste bin on Market Street',
      description: 'Public compactor bin has not been cleared since morning and waste is spilling onto the footpath.',
      city: 'Metro City', area: 'East Market', location: 'East Market Main Cross',
      priority: 'Medium', status: 'Assigned', assigned_department: 'Sanitation',
      image_url: 'https://images.unsplash.com/photo-1652894039512-d3ace4a203b0?auto=format&fit=crop&w=1000&q=80',
      admin_remarks: 'Assigned to Zone-2 evening sanitation clearance vehicle.',
      ai_summary: '', created_at: '2026-12-05T11:30:00Z', updated_at: '2026-12-05T15:00:00Z', history: []
    },
    {
      id: 3, complaint_code: 'CC-2026-1003', category: 'Drainage Problems',
      title: 'Stormwater drain cleared after silt buildup',
      description: 'Curb catch basin was blocked with leaves causing rainwater stagnation near pedestrian crosswalk.',
      city: 'Metro City', area: 'Harbor Ward', location: 'Harbor Boulevard Gate 3',
      priority: 'High', status: 'Resolved', assigned_department: 'Drainage',
      image_url: 'https://images.unsplash.com/photo-1745265796934-c34e78554872?auto=format&fit=crop&w=1000&q=80',
      admin_remarks: 'Hydro-jetting team cleared blockage and confirmed smooth water flow.',
      ai_summary: '', created_at: '2026-12-03T08:15:00Z', updated_at: '2026-12-04T16:40:00Z', history: []
    },
    {
      id: 4, complaint_code: 'CC-2026-1004', category: 'Streetlight Failure',
      title: 'Three dark LED streetlights along School Avenue',
      description: 'Streetlights remain off after 6:30 PM along the pedestrian walkway opposite Government High School.',
      city: 'Metro City', area: 'North Park', location: 'School Avenue North Block',
      priority: 'High', status: 'Under Review', assigned_department: 'Electrical Maintenance',
      image_url: 'https://images.unsplash.com/photo-1598181780484-9a58d58496fb?auto=format&fit=crop&w=1000&q=80',
      admin_remarks: 'Electrical inspection supervisor logged relay fault for repair crew.',
      ai_summary: '', created_at: '2026-12-06T07:20:00Z', updated_at: '2026-12-06T09:10:00Z', history: []
    },
    {
      id: 5, complaint_code: 'CC-2026-1005', category: 'Water Leakage',
      title: 'Main water supply valve leak at Junction 4',
      description: 'Steady clean water seepage from underground street valve chamber onto roadway.',
      city: 'Metro City', area: 'Westgate', location: 'Westgate 4th Cross Junction',
      priority: 'High', status: 'Submitted', assigned_department: 'Water Supply',
      image_url: 'https://images.unsplash.com/photo-1745265796934-c34e78554872?auto=format&fit=crop&w=1000&q=80',
      admin_remarks: 'Awaiting Water Supply division acknowledgment.',
      ai_summary: '', created_at: '2026-12-06T10:05:00Z', updated_at: '2026-12-06T10:05:00Z', history: []
    }
  ];
  try { localStorage.setItem(KEY, JSON.stringify(seed)); } catch (e) {}
  return seed;
}

async function _staticPagesFallback(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  const [cleanPath, queryStr] = path.split('?');
  const params = new URLSearchParams(queryStr || '');
  const list = _getStaticComplaints();

  if (cleanPath === '/api/site-config') {
    return siteConfig;
  }
  if (cleanPath === '/api/complaints/stats/public') {
    return {
      total_complaints: list.length,
      resolved_complaints: list.filter((c) => c.status === 'Resolved').length,
      active_complaints: list.filter((c) => !['Resolved', 'Rejected'].includes(c.status)).length,
      registered_citizens: 124
    };
  }
  if (cleanPath === '/api/complaints' && method === 'GET') {
    const s = (params.get('search') || '').toLowerCase();
    const cat = params.get('category') || '';
    const st = params.get('status_filter') || '';
    const loc = params.get('location') || '';
    return list.filter((c) =>
      (!cat || c.category === cat) &&
      (!st || c.status === st) &&
      (!loc || c.area === loc) &&
      (!s || c.complaint_code.toLowerCase().includes(s) || c.title.toLowerCase().includes(s) || c.area.toLowerCase().includes(s))
    );
  }
  if (cleanPath === '/api/complaints' && method === 'POST' && options.body instanceof FormData) {
    const fd = options.body;
    const cat = fd.get('category') || 'Other Civic Issues';
    const newItem = {
      id: list.length + 1,
      complaint_code: `CC-2026-${Math.floor(1006 + Math.random() * 8900)}`,
      category: cat,
      title: fd.get('title') || 'Civic Issue',
      description: fd.get('description') || '',
      city: fd.get('city') || 'Metro City',
      area: fd.get('area') || 'City Center',
      location: fd.get('location') || 'Main Road',
      priority: fd.get('priority') || 'Medium',
      status: 'Submitted',
      assigned_department: 'Public Works',
      image_url: 'https://images.unsplash.com/photo-1592494850005-0c7e7e8345a0?auto=format&fit=crop&w=1000&q=80',
      admin_remarks: 'Logged in GitHub Pages preview mode.',
      ai_summary: '',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      history: []
    };
    list.unshift(newItem);
    try { localStorage.setItem('civicconnect_pages_demo_complaints_v1', JSON.stringify(list)); } catch (e) {}
    return newItem;
  }
  if (cleanPath.startsWith('/api/complaints/') && method === 'GET') {
    const code = decodeURIComponent(cleanPath.replace('/api/complaints/', '')).toUpperCase();
    const item = list.find((c) => c.complaint_code.toUpperCase() === code);
    if (!item) throw new Error('Complaint ID not found.');
    return item;
  }
  if (cleanPath === '/api/complaints/ai-assist' && method === 'POST') {
    const body = JSON.parse(options.body || '{}');
    const txt = `${body.title || ''} ${body.description || ''}`.toLowerCase();
    const cat = txt.includes('pothole') || txt.includes('road') ? 'Road Damage'
      : txt.includes('garbage') || txt.includes('trash') ? 'Garbage Overflow'
      : txt.includes('light') || txt.includes('dark') ? 'Streetlight Failure'
      : txt.includes('drain') ? 'Drainage Problems'
      : txt.includes('water') || txt.includes('leak') ? 'Water Leakage' : 'Other Civic Issues';
    return {
      suggested_category: cat,
      suggested_priority: txt.includes('accident') || txt.includes('flood') ? 'Critical' : 'High',
      suggested_department: 'Municipal Operations',
      improved_description: `${body.area ? 'Reported near ' + body.area + ': ' : ''}${body.description || ''}`,
      potential_duplicates: [],
      ai_disclaimer: 'AI-generated recommendation (GitHub Pages preview mode).'
    };
  }
  if (cleanPath.startsWith('/api/jarvis/history')) {
    return method === 'DELETE' ? { message: 'Conversation cleared.' } : [];
  }
  if (cleanPath === '/api/jarvis/chat' && method === 'POST') {
    const body = JSON.parse(options.body || '{}');
    const msg = (body.message || '').toLowerCase();
    if (msg.includes('pending')) {
      const pend = list.filter((c) => ['Submitted', 'Under Review', 'Assigned'].includes(c.status));
      return { reply: `Found ${pend.length} pending complaints:\n` + pend.map((c) => `- ${c.complaint_code}: ${c.title} (${c.status})`).join('\n'), action_preview: null };
    }
    if (msg.includes('stat') || msg.includes('how many') || msg.includes('resolved')) {
      const resCount = list.filter((c) => c.status === 'Resolved').length;
      return { reply: `Live preview stats: ${list.length} total complaints, ${resCount} resolved.`, action_preview: null };
    }
    return {
      reply: 'Hello! You are viewing CivicConnect on static GitHub Pages. For full FastAPI + PostgreSQL/SQLite persistence, JWT authentication, and Admin JARVIS website control, run the Python backend locally (`uvicorn main:app --reload`) or pass `?api=YOUR_BACKEND_URL`.',
      action_preview: null
    };
  }
  throw new Error('This action requires the Python FastAPI backend server running (see README.md).');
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
