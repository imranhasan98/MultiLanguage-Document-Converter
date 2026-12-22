/**
 * LinguaFlow v2 API client
 */
window.LinguaFlowAPI = (() => {
  async function _json(res) {
    let data = {};
    try {
      data = await res.json();
    } catch (_) {
      data = {};
    }
    if (!res.ok) {
      throw new Error(data.detail || data.error || `Request failed (${res.status})`);
    }
    return data;
  }

  return {
    async health() {
      const res = await fetch('/api/health');
      return _json(res);
    },

    async getLanguages(query = '') {
      const url = query ? `/api/languages?q=${encodeURIComponent(query)}` : '/api/languages';
      const res = await fetch(url);
      return _json(res);
    },

    async inspectFile(file) {
      const fd = new FormData();
      fd.append('file', file);
      const res = await fetch('/api/inspect', { method: 'POST', body: fd });
      return _json(res);
    },

    async detectText(text) {
      const res = await fetch('/api/detect-text', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      });
      return _json(res);
    },

    async translateText(text, target, source = 'auto') {
      const res = await fetch('/api/translate-text', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, target, source }),
      });
      return _json(res);
    },

    async startTranslation({ fileId, file, target, source = 'auto', preserveLayout = true, translateSheetNames = false }) {
      const fd = new FormData();
      if (fileId) fd.append('file_id', fileId);
      if (file) fd.append('file', file);
      fd.append('target', target);
      fd.append('source', source || 'auto');
      fd.append('preserve_layout', String(Boolean(preserveLayout)));
      fd.append('translate_sheet_names', String(Boolean(translateSheetNames)));
      const res = await fetch('/api/translate', { method: 'POST', body: fd });
      return _json(res);
    },

    async translateSync({ file, target, source = 'auto', preserveLayout = true, translateSheetNames = false }) {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('target', target);
      fd.append('source', source || 'auto');
      fd.append('preserve_layout', String(Boolean(preserveLayout)));
      fd.append('translate_sheet_names', String(Boolean(translateSheetNames)));
      const res = await fetch('/api/translate-sync', { method: 'POST', body: fd });
      if (!res.ok) {
        let data = {};
        try {
          data = await res.json();
        } catch (_) {
          data = {};
        }
        throw new Error(data.detail || data.error || `Translation failed (${res.status})`);
      }
      const blob = await res.blob();
      const rawName = res.headers.get('X-Output-Name');
      const outputName = rawName ? decodeURIComponent(rawName) : `translated_${target}`;
      const rawTargetName = res.headers.get('X-Target-Name');
      const targetName = rawTargetName ? decodeURIComponent(rawTargetName) : target;
      const elapsedMs = Number(res.headers.get('X-Elapsed-Ms') || '0');
      let stats = {};
      try {
        stats = JSON.parse(res.headers.get('X-Stats-Json') || '{}');
      } catch (_) {
        stats = {};
      }
      return { blob, outputName, targetName, elapsedMs, stats };
    },

    async getJob(jobId) {
      const res = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`);
      return _json(res);
    },

    async listJobs() {
      const res = await fetch('/api/jobs');
      return _json(res);
    },

    async deleteJob(jobId) {
      const res = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`, { method: 'DELETE' });
      return _json(res);
    },
  };
})();
