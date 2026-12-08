/* ==========================================================================
   MAIN APPLICATION BOOTSTRAP, SITE CONFIG & NAVIGATION
   ========================================================================== */
const I18N = {
  en: {
    tagline: 'Better Cities. Faster Solutions.',
    navHome: 'Home',
    navReport: 'Report an Issue',
    navTrack: 'Track Complaint',
    navExplore: 'Explore Issues',
    navAbout: 'About Us',
    btnSignIn: 'Sign In',
    btnCreateAcc: 'Register',
    statTotal: 'Total Complaints',
    statResolved: 'Resolved Complaints',
    statActive: 'Active Complaints',
    statCitizens: 'Registered Citizens',
    howTitle: 'How It Works'
  },
  ta: {
    tagline: 'சிறந்த நகரங்கள். விரைவான தீர்வுகள்.',
    navHome: 'முகப்பு',
    navReport: 'புகார் பதிவு',
    navTrack: 'புகார் நிலை',
    navExplore: 'பொதுப் புகார்கள்',
    navAbout: 'எங்களைப் பற்றி',
    btnSignIn: 'உள்நுழை',
    btnCreateAcc: 'பதிவு செய்',
    statTotal: 'மொத்த புகார்கள்',
    statResolved: 'தீர்க்கப்பட்டவை',
    statActive: 'செயலில் உள்ளவை',
    statCitizens: 'பதிவு செய்த குடிமக்கள்',
    howTitle: 'செயல்படும் விதம்'
  },
  hi: {
    tagline: 'बेहतर शहर। तेज़ समाधान।',
    navHome: 'होम',
    navReport: 'शिकायत दर्ज करें',
    navTrack: 'स्थिति जांचें',
    navExplore: 'सार्वजनिक समस्याएं',
    navAbout: 'हमारे बारे में',
    btnSignIn: 'लॉगिन',
    btnCreateAcc: 'पंजीकरण',
    statTotal: 'कुल शिकायतें',
    statResolved: 'हल की गई शिकायतें',
    statActive: 'सक्रिय शिकायतें',
    statCitizens: 'पंजीकृत नागरिक',
    howTitle: 'यह कैसे काम करता है'
  }
};

function applySiteConfig(cfg) {
  if (!cfg) return;
  siteConfig = cfg;

  document.body.classList.toggle('dark-mode', cfg.theme === 'dark');

  const heroEl = document.getElementById('heroBannerEl');
  if (heroEl && cfg.hero_image) {
    const bgUrl = resolveImg(cfg.hero_image);
    heroEl.style.background = `linear-gradient(90deg, rgba(16, 36, 59, 0.92) 0%, rgba(18, 41, 66, 0.78) 46%, rgba(18, 41, 66, 0.28) 100%), url('${bgUrl}') center/cover no-repeat`;
  }

  const hEl = document.getElementById('heroHeadingEl');
  if (hEl && cfg.hero_heading) {
    const safeHeading = esc(cfg.hero_heading);
    const hl = cfg.hero_highlight ? esc(cfg.hero_highlight) : '';
    if (hl && safeHeading.includes(hl)) {
      hEl.innerHTML = safeHeading.replace(hl, `<span class="teal-word">${hl}</span>`);
    } else {
      hEl.innerHTML = safeHeading;
    }
  }

  const dEl = document.getElementById('heroDescEl');
  if (dEl && cfg.hero_description) dEl.textContent = cfg.hero_description;

  const btnsEl = document.getElementById('heroButtonsEl');
  if (btnsEl && Array.isArray(cfg.hero_buttons)) {
    btnsEl.innerHTML = cfg.hero_buttons.map((b) => {
      const cls = b.style === 'outline' ? 'btn btn-outline-white' : 'btn btn-teal';
      const act = ['report', 'track', 'explore', 'about'].includes(b.action) ? b.action : 'report';
      return `<button type="button" class="${cls}" onclick="navigateTo('${act}')">${esc(b.label)}</button>`;
    }).join('');
  }

  const extraWrap = document.getElementById('extraSectionsContainer');
  if (extraWrap) {
    const secs = Array.isArray(cfg.extra_sections) ? cfg.extra_sections : [];
    extraWrap.innerHTML = secs.map((s) => `
      <div class="card card-padded" style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:16px;">
        <div style="max-width:720px;">
          <div class="section-title-bar" style="margin-bottom:8px;"><h2>${esc(s.title)}</h2></div>
          <p style="font-size:14px; color:var(--text-muted);">${esc(s.description)}</p>
        </div>
        <button type="button" class="btn btn-teal btn-sm" onclick="navigateTo('${esc(s.cta_target || 'report')}')">${esc(s.cta_label || 'Explore')} &rarr;</button>
      </div>
    `).join('');
  }

  const cats = Array.isArray(cfg.complaint_categories) ? cfg.complaint_categories : [];
  const rCat = document.getElementById('rCategory');
  const eCat = document.getElementById('eCatFilter');
  const aCat = document.getElementById('aCatFilter');
  if (rCat) {
    const cur = rCat.value;
    rCat.innerHTML = '<option value="">-- Select Category --</option>' + cats.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join('');
    if (cats.includes(cur)) rCat.value = cur;
  }
  if (eCat) {
    const cur = eCat.value;
    eCat.innerHTML = '<option value="All">All Categories</option>' + cats.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join('');
    if (cats.includes(cur)) eCat.value = cur;
  }
  if (aCat) {
    const cur = aCat.value;
    aCat.innerHTML = '<option value="All">All Categories</option>' + cats.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join('');
    if (cats.includes(cur)) aCat.value = cur;
  }

  if (cfg.footer_text) document.getElementById('footerTextEl').textContent = cfg.footer_text;
  if (cfg.footer_copyright) document.getElementById('footerCopyrightEl').textContent = cfg.footer_copyright;
}

async function loadSiteConfig() {
  try {
    const cfg = await apiFetch('/api/site-config');
    applySiteConfig(cfg);
  } catch (e) {
    applySiteConfig(siteConfig);
  }
}

function navigateTo(viewName) {
  ['home', 'report', 'track', 'explore', 'about'].forEach((v) => {
    document.getElementById(`view-${v}`).classList.toggle('hidden', v !== viewName);
  });
  document.querySelectorAll('[data-nav]').forEach((btn) => {
    btn.classList.toggle('is-active', btn.dataset.nav === viewName);
  });
  window.scrollTo({ top: 0, behavior: 'smooth' });

  if (viewName === 'home') {
    loadPublicStats();
  } else if (viewName === 'explore') {
    loadPublicComplaints();
  } else if (viewName === 'track') {
    const cur = document.getElementById('trackIdInput').value.trim();
    if (!cur) trackById('CC-2026-1001');
  } else if (viewName === 'report' && currentUser) {
    if (!document.getElementById('rName').value) document.getElementById('rName').value = currentUser.full_name;
    if (!document.getElementById('rEmail').value) document.getElementById('rEmail').value = currentUser.email;
    if (!document.getElementById('rMobile').value) document.getElementById('rMobile').value = currentUser.mobile;
  }
}

function toggleMobileMenu(forceState) {
  const drawer = document.getElementById('mobileDrawer');
  drawer.classList.toggle('is-open', typeof forceState === 'boolean' ? forceState : undefined);
}

function jumpToDepartment(categoryName) {
  navigateTo('explore');
  const sel = document.getElementById('eCatFilter');
  if (sel) sel.value = categoryName;
  loadPublicComplaints();
}

window.addEventListener('DOMContentLoaded', async () => {
  if (window.lucide) lucide.createIcons();

  document.getElementById('mobileMenuBtn').addEventListener('click', () => toggleMobileMenu());
  document.getElementById('langSelector').addEventListener('change', (e) => {
    const dict = I18N[e.target.value] || I18N.en;
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.dataset.i18n;
      if (dict[key]) el.innerHTML = dict[key];
    });
    showToast(`Language switched to ${e.target.options[e.target.selectedIndex].text}`);
  });

  document.getElementById('authModal').addEventListener('click', (e) => { if (e.target.id === 'authModal') closeAuthModal(); });
  document.getElementById('profileModal').addEventListener('click', (e) => { if (e.target.id === 'profileModal') closeProfileModal(); });
  document.getElementById('adminDetailModal').addEventListener('click', (e) => { if (e.target.id === 'adminDetailModal') closeAdminDetailModal(); });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      closeAuthModal();
      closeProfileModal();
      closeAdminDetailModal();
      toggleAdminSidebar(false);
    }
  });

  initAuthListeners();
  initComplaintListeners();
  initAdminListeners();
  initJarvisListeners();

  updateAuthUI();
  await loadSiteConfig();
  await loadPublicStats();
});
