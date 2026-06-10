/**
 * Issue Log Workbench — client-side helpers.
 *
 * Provides:
 *  - Markdown preview toggle for detail page fields.
 *  - Sheet selector for the import page.
 *  - Auto-dismiss for flash messages.
 *  - HTMX response-error display.
 */

/* -----------------------------------------------------------------------
   Markdown preview
----------------------------------------------------------------------- */

function renderSimpleMarkdown(md) {
  if (!md) return '<p class="muted"><em>Empty.</em></p>';
  let html = md
    .replace(/```[\w]*\n([\s\S]*?)```/g, (_, code) => `<pre><code>${escapeHtml(code.trim())}</code></pre>`)
    .replace(/^### (.+)$/gm, '<h5>$1</h5>')
    .replace(/^## (.+)$/gm, '<h4>$1</h4>')
    .replace(/^# (.+)$/gm, '<h3>$1</h3>')
    .replace(/\*\*\*(.+?)\*\*\*/g, '<strong><em>$1</em></strong>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\[(.+?)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/(https?:\/\/[^\s<>"']+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>')
    .replace(/^[-*] (.+)$/gm, '<li>$1</li>')
    .replace(/\n{2,}/g, '</p><p>')
    .replace(/\n/g, '<br>');
  return `<p>${html}</p>`;
}

function escapeHtml(str) {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/* -----------------------------------------------------------------------
   Import page — sheet selector
----------------------------------------------------------------------- */

function handleFileChange(input) {
  const file = input.files && input.files[0];
  if (!file) return;

  const name = file.name.toLowerCase();
  _resetSheetSelector();

  if (!name.endsWith('.csv')) {
    const fd = new FormData();
    fd.append('file', file);
    fetch('/api/imports/sheets', { method: 'POST', body: fd })
      .then(function(r) { return r.json(); })
      .then(function(data) { _renderSheetSelector(data.sheets || []); })
      .catch(function() { _resetSheetSelector(); });
  }
}

function _resetSheetSelector() {
  const container = document.getElementById('sheet-selector');
  if (!container) return;
  container.innerHTML =
    '<label>Sheet Name (XLSX only)' +
    '<input type="text" name="sheet_name" id="sheet-name" ' +
    'placeholder="Leave blank for first sheet" /></label>';
}

function _renderSheetSelector(sheets) {
  const container = document.getElementById('sheet-selector');
  if (!container) return;
  if (sheets.length > 1) {
    const opts = sheets
      .map(function(s) { return '<option value="' + escapeHtml(s) + '">' + escapeHtml(s) + '</option>'; })
      .join('');
    container.innerHTML =
      '<label>Sheet <select name="sheet_name" id="sheet-name">' + opts + '</select></label>';
  } else if (sheets.length === 1) {
    _resetSheetSelector();
    const input = document.getElementById('sheet-name');
    if (input) input.value = sheets[0];
  }
}

/* -----------------------------------------------------------------------
   Flash message auto-dismiss
----------------------------------------------------------------------- */

function initFlashMessages() {
  document.querySelectorAll('.flash-message[data-auto-dismiss]').forEach(function(el) {
    const delay = parseInt(el.dataset.autoDismiss, 10) || 4000;
    setTimeout(function() {
      el.style.transition = 'opacity 0.4s';
      el.style.opacity = '0';
      setTimeout(function() { el.remove(); }, 400);
    }, delay);
  });
}

/* -----------------------------------------------------------------------
   Initialisation
----------------------------------------------------------------------- */

document.addEventListener('DOMContentLoaded', function() {
  initFlashMessages();
});

document.addEventListener('htmx:responseError', function(evt) {
  const form = document.getElementById('import-form');
  if (!form || !form.contains(evt.detail.elt)) return;
  const result = document.getElementById('import-result');
  if (!result) return;
  var msg = 'Import failed.';
  try {
    var body = JSON.parse(evt.detail.xhr.responseText);
    if (body.error && body.error.message) msg = body.error.message;
    else if (body.detail) msg = body.detail;
  } catch (_) {}
  result.innerHTML = '<div class="warning-box">' + escapeHtml(msg) + '</div>';
});
