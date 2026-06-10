/**
 * Issue Log Workbench — client-side helpers.
 *
 * Provides:
 *  - Markdown preview toggle for the notes textarea on the detail page.
 *  - Column-mapping UI for the import page.
 *  - Auto-dismiss for flash messages.
 */

/* -----------------------------------------------------------------------
   Markdown preview toggle
----------------------------------------------------------------------- */

/**
 * Toggle between the raw Markdown textarea and a simple rendered preview.
 * Uses a naive renderer that handles the most common Markdown constructs;
 * a full parser is not loaded to keep the bundle minimal.
 */
function togglePreview() {
  const textarea = document.getElementById('markdown-notes');
  const preview = document.getElementById('notes-preview');
  const btn = document.getElementById('preview-toggle');

  if (!textarea || !preview) return;

  if (preview.classList.contains('hidden')) {
    // Show preview
    preview.innerHTML = renderSimpleMarkdown(textarea.value);
    preview.classList.remove('hidden');
    textarea.classList.add('hidden');
    btn.textContent = 'Edit';
  } else {
    // Back to edit mode
    preview.classList.add('hidden');
    textarea.classList.remove('hidden');
    btn.textContent = 'Preview';
  }
}

/**
 * Minimal Markdown → HTML renderer covering headings, bold, italic,
 * inline code, code blocks, links, and unordered lists.
 *
 * @param {string} md - Raw Markdown text.
 * @returns {string} HTML string (not sanitised — trusted local content only).
 */
function renderSimpleMarkdown(md) {
  if (!md) return '<p class="muted"><em>No notes yet.</em></p>';

  let html = md
    // Fenced code blocks
    .replace(/```[\w]*\n([\s\S]*?)```/g, (_, code) =>
      `<pre><code>${escapeHtml(code.trim())}</code></pre>`
    )
    // Headings
    .replace(/^### (.+)$/gm, '<h5>$1</h5>')
    .replace(/^## (.+)$/gm, '<h4>$1</h4>')
    .replace(/^# (.+)$/gm, '<h3>$1</h3>')
    // Bold + italic
    .replace(/\*\*\*(.+?)\*\*\*/g, '<strong><em>$1</em></strong>')
    // Bold
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    // Italic
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    // Inline code
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    // Links
    .replace(/\[(.+?)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    // Bare URLs
    .replace(/(https?:\/\/[^\s<>"']+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>')
    // Unordered list items
    .replace(/^[-*] (.+)$/gm, '<li>$1</li>')
    // Wrap consecutive <li> in <ul>
    .replace(/(<li>[\s\S]*?<\/li>)(\n<li>)/g, '$1$2')
    // Paragraphs: double newlines
    .replace(/\n{2,}/g, '</p><p>')
    // Single newlines
    .replace(/\n/g, '<br>');

  return `<p>${html}</p>`;
}

/**
 * Escape HTML special characters.
 *
 * @param {string} str - Input string.
 * @returns {string} HTML-escaped string.
 */
function escapeHtml(str) {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/* -----------------------------------------------------------------------
   Import page — column mapping UI
----------------------------------------------------------------------- */

/** Canonical field choices shown in the mapping dropdowns. */
const CANONICAL_FIELDS = [
  { value: '', label: '— Skip —' },
  { value: 'title', label: 'title' },
  { value: 'category', label: 'category' },
  { value: 'issue_type', label: 'issue_type' },
  { value: 'status', label: 'status' },
  { value: 'priority', label: 'priority' },
  { value: 'description', label: 'description' },
  { value: 'example', label: 'example' },
  { value: 'comment', label: 'comment' },
  { value: 'markdown_notes', label: 'markdown_notes' },
];

/**
 * Known header aliases that map automatically — mirrors CANONICAL_FIELD_MAP
 * from the Python import_service.
 *
 * @type {Object.<string, string>}
 */
const AUTO_MAP = {
  title: 'title', name: 'title', issue: 'title', subject: 'title',
  category: 'category',
  type: 'issue_type', 'issue type': 'issue_type', issuetype: 'issue_type',
  status: 'status', state: 'status',
  priority: 'priority', severity: 'priority',
  description: 'description', desc: 'description', detail: 'description',
  example: 'example',
  comment: 'comment', comments: 'comment',
  notes: 'markdown_notes', markdown_notes: 'markdown_notes', note: 'markdown_notes',
};

/**
 * Handle file input change on the import page.
 * Reads the first line of CSV files or the first row of XLSX files (via
 * a server-side endpoint if available) and renders mapping dropdowns.
 *
 * For simplicity this implementation reads a CSV file directly in the browser
 * and falls back to a plain text field for XLSX.
 *
 * @param {HTMLInputElement} input - The file input element.
 */
function handleFileChange(input) {
  const file = input.files && input.files[0];
  if (!file) return;

  const section = document.getElementById('column-mapping-section');
  const rowsContainer = document.getElementById('column-map-rows');
  if (!section || !rowsContainer) return;

  const name = file.name.toLowerCase();

  if (name.endsWith('.csv')) {
    // Reset sheet selector to plain text input for CSV
    _resetSheetSelector();
    // Read just the first line
    const reader = new FileReader();
    reader.onload = function (e) {
      const firstLine = e.target.result.split('\n')[0];
      const headers = parseCSVLine(firstLine);
      renderMappingRows(headers, rowsContainer);
      section.classList.remove('hidden');
    };
    reader.readAsText(file.slice(0, 4096));
  } else {
    // For XLSX: upload to /api/imports/sheets to detect worksheets
    const fd = new FormData();
    fd.append('file', file);
    fetch('/api/imports/sheets', { method: 'POST', body: fd })
      .then(function (r) { return r.json(); })
      .then(function (data) {
        const sheets = data.sheets || [];
        _renderSheetSelector(sheets);
      })
      .catch(function () {
        // Ignore errors — fall back to plain text input
        _resetSheetSelector();
      });

    rowsContainer.innerHTML =
      '<p class="muted">Column auto-detection works for CSV only. ' +
      'For XLSX files the server will auto-detect common header names, ' +
      'or you can specify the mapping manually below.</p>' +
      '<textarea id="manual-column-map" rows="4" ' +
      'placeholder=\'{"Source Header": "canonical_field", ...}\'></textarea>';
    section.classList.remove('hidden');
    const ta = document.getElementById('manual-column-map');
    if (ta) {
      ta.addEventListener('input', function () {
        const hidden = document.getElementById('column-map-input');
        if (hidden) hidden.value = ta.value;
      });
    }
  }
}

/**
 * Parse a single CSV line respecting quoted fields.
 *
 * @param {string} line - A raw CSV header line.
 * @returns {string[]} Array of field names.
 */
function parseCSVLine(line) {
  const result = [];
  let current = '';
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      inQuotes = !inQuotes;
    } else if (ch === ',' && !inQuotes) {
      result.push(current.trim());
      current = '';
    } else {
      current += ch;
    }
  }
  if (current) result.push(current.trim());
  return result;
}

/**
 * Render one mapping row per detected header.
 *
 * @param {string[]} headers - Detected header names from the file.
 * @param {HTMLElement} container - Container element for the rows.
 */
function renderMappingRows(headers, container) {
  container.innerHTML = '';
  headers.forEach(function (header) {
    const autoValue = AUTO_MAP[header.toLowerCase()] || '';

    const label = document.createElement('label');
    label.textContent = header;
    label.className = 'column-map-label';

    const select = document.createElement('select');
    select.dataset.header = header;
    select.className = 'column-map-select';

    CANONICAL_FIELDS.forEach(function (field) {
      const opt = document.createElement('option');
      opt.value = field.value;
      opt.textContent = field.label;
      if (field.value === autoValue) opt.selected = true;
      select.appendChild(opt);
    });

    select.addEventListener('change', updateColumnMapInput);

    container.appendChild(label);
    container.appendChild(select);
  });

  updateColumnMapInput();
}

/**
 * Reset the sheet selector back to a plain text input.
 */
function _resetSheetSelector() {
  const container = document.getElementById('sheet-selector');
  if (!container) return;
  container.innerHTML =
    '<label>Sheet Name (XLSX only)' +
    '<input type="text" name="sheet_name" id="sheet-name" ' +
    'placeholder="Leave blank for first sheet" /></label>';
}

/**
 * Render a sheet selector: a <select> if multiple sheets, otherwise plain text.
 *
 * @param {string[]} sheets - Worksheet names from the server.
 */
function _renderSheetSelector(sheets) {
  const container = document.getElementById('sheet-selector');
  if (!container) return;
  if (sheets.length > 1) {
    const opts = sheets
      .map(function (s) {
        return '<option value="' + escapeHtml(s) + '">' + escapeHtml(s) + '</option>';
      })
      .join('');
    container.innerHTML =
      '<label>Sheet <select name="sheet_name" id="sheet-name">' +
      opts +
      '</select></label>';
  } else if (sheets.length === 1) {
    // Single sheet — pre-fill so the server gets it explicitly
    _resetSheetSelector();
    const input = document.getElementById('sheet-name');
    if (input) input.value = sheets[0];
  }
}

/**
 * Collect all select values and update the hidden column_map JSON input.
 */
function updateColumnMapInput() {
  const selects = document.querySelectorAll('.column-map-select');
  const map = {};
  selects.forEach(function (sel) {
    if (sel.value) {
      map[sel.dataset.header] = sel.value;
    }
  });
  const hidden = document.getElementById('column-map-input');
  if (hidden) hidden.value = JSON.stringify(map);
}

/* -----------------------------------------------------------------------
   Flash message auto-dismiss
----------------------------------------------------------------------- */

/**
 * Auto-dismiss flash messages after the delay specified in their
 * data-auto-dismiss attribute.
 */
function initFlashMessages() {
  document.querySelectorAll('.flash-message[data-auto-dismiss]').forEach(function (el) {
    const delay = parseInt(el.dataset.autoDismiss, 10) || 4000;
    setTimeout(function () {
      el.style.transition = 'opacity 0.4s';
      el.style.opacity = '0';
      setTimeout(function () { el.remove(); }, 400);
    }, delay);
  });
}

/* -----------------------------------------------------------------------
   Initialisation
----------------------------------------------------------------------- */

document.addEventListener('DOMContentLoaded', function () {
  initFlashMessages();
});

// Show import errors (e.g. multi-sheet without sheet selected) in the result area.
document.addEventListener('htmx:responseError', function (evt) {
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
