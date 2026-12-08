/* ==========================================================================
   JARVIS AI ASSISTANT WIDGET (TOOL CALLING + PREVIEW CONFIRMATION)
   ========================================================================== */
function toggleJarvis(open) {
  const panel = document.getElementById('jarvisPanel');
  const willOpen = typeof open === 'boolean' ? open : !panel.classList.contains('is-open');
  panel.classList.toggle('is-open', willOpen);
  if (willOpen) {
    loadJarvisHistory();
    setTimeout(() => document.getElementById('jarvisInput').focus(), 80);
  }
}

function appendJarvisBubble(role, text, timestampStr, previewObj) {
  const container = document.getElementById('jarvisMessages');
  const div = document.createElement('div');
  div.className = `j-msg ${role === 'user' ? 'j-msg--user' : 'j-msg--bot'}`;
  const timeLabel = timestampStr
    ? new Date(timestampStr).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    : new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  div.innerHTML = `${esc(text)}<span class="j-time">${timeLabel}</span>`;
  container.appendChild(div);

  if (previewObj && previewObj.requires_confirmation) {
    const card = document.createElement('div');
    card.className = 'j-preview-card';
    card.innerHTML = `
      <div><strong>Proposed Action:</strong> ${esc(previewObj.preview_summary)}</div>
      <div style="font-size:11.5px; color:var(--text-muted);">${esc(previewObj.backup_note)}</div>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <button type="button" class="btn btn-teal btn-sm btn-rect">Confirm &amp; Apply</button>
        <button type="button" class="btn btn-outline-navy btn-sm btn-rect">Cancel</button>
      </div>`;
    const [confirmBtn, cancelBtn] = card.querySelectorAll('button');
    confirmBtn.onclick = () => confirmJarvisAction(previewObj, true, card);
    cancelBtn.onclick = () => confirmJarvisAction(previewObj, false, card);
    container.appendChild(card);
  }

  container.scrollTop = container.scrollHeight;
}

async function loadJarvisHistory() {
  const container = document.getElementById('jarvisMessages');
  try {
    const rows = await apiFetch(`/api/jarvis/history?session_id=${encodeURIComponent(jarvisSessionId)}`);
    container.innerHTML = '';
    if (!rows.length) {
      appendJarvisBubble(
        'assistant',
        'Hello! I am JARVIS, your CivicConnect AI Assistant. Ask me in English, தமிழ், or हिन्दी to check complaints, view live statistics, or (for Admins) update the website.'
      );
      return;
    }
    rows.forEach((r) => appendJarvisBubble(r.role, r.content, r.created_at));
  } catch (e) {
    if (!container.children.length) {
      appendJarvisBubble(
        'assistant',
        'JARVIS is ready. Start the Python FastAPI backend (uvicorn main:app --reload) to enable live database queries and AI tool-calling.'
      );
    }
  }
}

async function clearJarvisHistory() {
  try {
    await apiFetch(`/api/jarvis/history?session_id=${encodeURIComponent(jarvisSessionId)}`, { method: 'DELETE' });
    document.getElementById('jarvisMessages').innerHTML = '';
    appendJarvisBubble('assistant', 'Conversation history cleared.');
  } catch (err) {
    showToast(err.message);
  }
}

function sendJarvisQuick(text) {
  document.getElementById('jarvisInput').value = text;
  document.getElementById('jarvisForm').dispatchEvent(new Event('submit'));
}

async function confirmJarvisAction(previewObj, approved, cardEl) {
  cardEl.querySelectorAll('button').forEach((b) => { b.disabled = true; });
  try {
    const res = await apiFetch('/api/jarvis/confirm-action', {
      method: 'POST',
      body: JSON.stringify({
        session_id: jarvisSessionId,
        tool_name: previewObj.tool_name,
        arguments: previewObj.arguments,
        approved
      })
    });
    cardEl.remove();
    appendJarvisBubble('assistant', res.message);
    if (res.site_config) applySiteConfig(res.site_config);
    loadPublicStats();
    showToast(res.message);
  } catch (err) {
    appendJarvisBubble('assistant', `Error: ${err.message}`);
  }
}

function initJarvisListeners() {
  document.getElementById('jarvisLauncher').addEventListener('click', () => toggleJarvis());

  document.getElementById('jarvisForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const input = document.getElementById('jarvisInput');
    const msg = input.value.trim();
    if (!msg) return;
    input.value = '';
    appendJarvisBubble('user', msg);
    document.getElementById('jarvisTyping').classList.remove('hidden');

    try {
      const res = await apiFetch('/api/jarvis/chat', {
        method: 'POST',
        body: JSON.stringify({ message: msg, session_id: jarvisSessionId })
      });
      document.getElementById('jarvisTyping').classList.add('hidden');
      appendJarvisBubble('assistant', res.reply, null, res.action_preview);
    } catch (err) {
      document.getElementById('jarvisTyping').classList.add('hidden');
      appendJarvisBubble('assistant', `Unable to reach JARVIS backend: ${err.message}`);
    }
  });
}
