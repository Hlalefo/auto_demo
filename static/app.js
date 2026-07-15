(function () {
  const dropzone = document.getElementById('dropzone');
  const fileInput = document.getElementById('fileInput');
  const uploadError = document.getElementById('uploadError');
  const previewSection = document.getElementById('previewSection');
  const previewList = document.getElementById('previewList');
  const invoiceCount = document.getElementById('invoiceCount');
  const generateBtn = document.getElementById('generateBtn');
  const panelUpload = document.getElementById('panel-upload');
  const panelResults = document.getElementById('panel-results');
  const resultsList = document.getElementById('resultsList');
  const startOverBtn = document.getElementById('startOverBtn');
  const emailStatusPill = document.getElementById('emailStatusPill');

  let parsedInvoices = [];

  // ---- email config indicator ----
  fetch('/api/config').then(r => r.json()).then(cfg => {
    if (cfg.email_configured) {
      emailStatusPill.textContent = 'Email sending: live';
      emailStatusPill.classList.add('live');
    } else {
      emailStatusPill.textContent = 'Email sending: not configured';
      emailStatusPill.classList.add('warn');
    }
  }).catch(() => {
    emailStatusPill.textContent = 'Backend not reachable';
    emailStatusPill.classList.add('warn');
  });

  // ---- drag & drop ----
  ['dragenter', 'dragover'].forEach(evt =>
    dropzone.addEventListener(evt, e => { e.preventDefault(); dropzone.classList.add('dragover'); })
  );
  ['dragleave', 'drop'].forEach(evt =>
    dropzone.addEventListener(evt, e => { e.preventDefault(); dropzone.classList.remove('dragover'); })
  );
  dropzone.addEventListener('drop', e => {
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  });
  fileInput.addEventListener('change', () => {
    if (fileInput.files[0]) handleFile(fileInput.files[0]);
  });

  function showError(msg) {
    uploadError.textContent = msg;
    uploadError.hidden = false;
  }

  function handleFile(file) {
    uploadError.hidden = true;
    previewSection.hidden = true;

    const formData = new FormData();
    formData.append('file', file);

    fetch('/api/upload', { method: 'POST', body: formData })
      .then(async r => {
        const data = await r.json();
        if (!r.ok) throw new Error(data.error || 'Upload failed.');
        return data;
      })
      .then(data => {
        parsedInvoices = data.invoices;
        renderPreview(parsedInvoices);
      })
      .catch(err => showError(err.message));
  }

  function renderPreview(invoices) {
    invoiceCount.textContent = invoices.length;
    previewList.innerHTML = '';
    invoices.forEach(inv => {
      const row = document.createElement('div');
      row.className = 'preview-row';
      row.innerHTML = `
        <div>
          <div class="who">${escapeHtml(inv.client_name)}</div>
          <div class="email">${escapeHtml(inv.client_email)}</div>
          <div class="items">${inv.line_items.length} line item(s) · due ${inv.due_date}</div>
        </div>
        <div class="total">$${inv.total.toFixed(2)}</div>
      `;
      previewList.appendChild(row);
    });
    previewSection.hidden = false;
  }

  generateBtn.addEventListener('click', () => {
    generateBtn.disabled = true;
    generateBtn.textContent = 'Generating…';

    fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ invoices: parsedInvoices }),
    })
      .then(async r => {
        const data = await r.json();
        if (!r.ok) throw new Error(data.error || 'Generation failed.');
        return data;
      })
      .then(data => {
        panelUpload.hidden = true;
        panelResults.hidden = false;
        renderResults(data.invoices);
      })
      .catch(err => {
        showError(err.message);
        generateBtn.disabled = false;
        generateBtn.textContent = 'Generate invoices →';
      });
  });

  function renderResults(invoices) {
    resultsList.innerHTML = '';
    invoices.forEach(inv => {
      const card = document.createElement('div');
      card.className = 'result-card';
      card.id = `card-${inv.id}`;
      card.innerHTML = `
        <div class="result-left">
          <div class="inv-no">${inv.invoice_number}</div>
          <div class="who">${escapeHtml(inv.client_name)} — ${escapeHtml(inv.client_email)}</div>
          <div class="total">$${inv.total.toFixed(2)}</div>
        </div>
        <div class="result-actions">
          <span class="status-tag generated" id="status-${inv.id}">Generated</span>
          <a class="btn btn-sm btn-download" href="/api/download/${inv.id}">Download PDF</a>
          <button class="btn btn-sm btn-send" id="send-${inv.id}">Email customer</button>
        </div>
      `;
      resultsList.appendChild(card);
      document.getElementById(`send-${inv.id}`).addEventListener('click', () => sendInvoice(inv.id));
    });
  }

  function sendInvoice(id) {
    const btn = document.getElementById(`send-${id}`);
    const status = document.getElementById(`status-${id}`);
    btn.disabled = true;
    btn.textContent = 'Sending…';

    fetch(`/api/send/${id}`, { method: 'POST' })
      .then(async r => {
        const data = await r.json();
        if (!r.ok) throw new Error(data.error || 'Send failed.');
        return data;
      })
      .then(() => {
        status.textContent = 'Sent';
        status.className = 'status-tag sent';
        btn.textContent = 'Sent ✓';
      })
      .catch(err => {
        status.textContent = 'Error';
        status.className = 'status-tag error';
        btn.disabled = false;
        btn.textContent = 'Retry send';
        alert(err.message);
      });
  }

  startOverBtn.addEventListener('click', () => {
    panelResults.hidden = true;
    panelUpload.hidden = false;
    previewSection.hidden = true;
    fileInput.value = '';
    generateBtn.disabled = false;
    generateBtn.textContent = 'Generate invoices →';
  });

  function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  }
})();
