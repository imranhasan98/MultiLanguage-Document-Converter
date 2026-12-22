/**
 * LinguaFlow v2 — Main Frontend Application Controller
 */
(() => {
  const api = window.LinguaFlowAPI;

  const I18N = {
    en: {
      history: 'History',
      eyebrow: 'LAYOUT-PRESERVING DOCUMENT TRANSLATION',
      heroTitle: 'Every document.<br /><span>Any language.</span>',
      heroSub: 'Upload PDF, Word, Excel, PowerPoint, or web files. Auto-detect source language, search from 100+ languages, and download in the exact same format.',
      stepUpload: 'Upload File',
      stepLang: 'Select Language',
      stepGen: 'Generate & Download',
      dropTitle: 'Drop your document here',
      dropOr: 'or',
      browse: 'browse from computer',
      inspectingTitle: 'Analyzing document & detecting language…',
      changeFile: 'Change',
      detectedLabel: 'Detected source:',
      useDetected: 'Use detected',
      sourceLabel: 'Source language',
      sourceHint: 'Auto-detected on upload, or search to override.',
      targetLabel: 'Target language',
      sameLangWarn: 'Target language matches the detected source language. Choose a different language if you want to translate the content.',
      optPreserve: 'Preserve original layout, tables & images',
      optPreserveHint: 'Keeps PDF visuals, Word/PPT styles & Excel formulas intact',
      optSheets: 'Translate Excel sheet tab names',
      optSheetsHint: 'Disable if formulas reference sheet names',
      translateBtn: 'Translate & Generate',
      doneTitle: 'Translation ready!',
      downloadBtn: 'Download Translated File',
      anotherBtn: 'Translate Another',
      quickTitle: 'Quick Language Detect & Text Preview',
      quickSub: 'Paste any sentence to test language detection',
      quickDetect: 'Detect Language',
      quickTranslate: 'Translate to Target',
      feat1Title: 'Format & Layout Kept',
      feat1Desc: 'Preserves tables, images, backgrounds, styles, and Excel formulas while downloading in the exact same file extension.',
      feat2Title: 'Smart Language Search',
      feat2Desc: 'Search 100+ languages by English name, native script (বাংলা, العربية, 日本語), or ISO code with instant auto-detection.',
      feat3Title: 'Batched & Cached Engine',
      feat3Desc: 'Deduplicates repeated headers and cells, runs concurrent batches, and tracks live progress on a clean FastAPI backend.',
      historyTitle: 'Recent Translations',
      noHistory: 'No translations yet in this session.',
    },
    bn: {
      history: 'হিস্ট্রি',
      eyebrow: 'ফরম্যাট-সুরক্ষিত ডকুমেন্ট অনুবাদ স্টুডিও',
      heroTitle: 'যেকোনো ডকুমেন্ট।<br /><span>যেকোনো ভাষায়।</span>',
      heroSub: 'PDF, Word, Excel, PowerPoint বা টেক্সট ফাইল আপলোড করুন। ভাষা অটো ডিটেক্ট হবে, ১০০+ ভাষা থেকে সার্চ করুন এবং একই ফরম্যাটে ডাউনলোড করুন।',
      stepUpload: 'ফাইল আপলোড',
      stepLang: 'ভাষা নির্বাচন',
      stepGen: 'অনুবাদ ও ডাউনলোড',
      dropTitle: 'এখানে আপনার ডকুমেন্ট ছেড়ে দিন',
      dropOr: 'অথবা',
      browse: 'কম্পিউটার থেকে ফাইল বেছে নিন',
      inspectingTitle: 'ডকুমেন্ট বিশ্লেষণ ও ভাষা শনাক্ত করা হচ্ছে…',
      changeFile: 'পরিবর্তন',
      detectedLabel: 'শনাক্তকৃত ভাষা:',
      useDetected: 'এটি ব্যবহার করুন',
      sourceLabel: 'মূল ভাষা (Source)',
      sourceHint: 'আপলোড করলেই অটো ডিটেক্ট হবে, চাইলে সার্চ করে পরিবর্তন করুন।',
      targetLabel: 'লক্ষ্য ভাষা (Target)',
      sameLangWarn: 'টার্গেট ভাষা ও শনাক্তকৃত মূল ভাষা একই হয়ে গেছে। অনুবাদের জন্য ভিন্ন ভাষা নির্বাচন করুন।',
      optPreserve: 'মূল লেআউট, টেবিল ও ছবি অক্ষুণ্ণ রাখুন',
      optPreserveHint: 'PDF ডিজাইন, Word/PPT স্টাইল ও Excel ফর্মুলা সুরক্ষিত রাখে',
      optSheets: 'Excel শিট ট্যাবের নামও অনুবাদ করুন',
      optSheetsHint: 'ফর্মুলায় শিটের নাম থাকলে এটি বন্ধ রাখুন',
      translateBtn: 'অনুবাদ ও জেনারেট করুন',
      doneTitle: 'অনুবাদ সম্পন্ন হয়েছে!',
      downloadBtn: 'অনুবাদিত ফাইল ডাউনলোড করুন',
      anotherBtn: 'আরেকটি ফাইল অনুবাদ করুন',
      quickTitle: 'দ্রুত ভাষা শনাক্ত ও টেক্সট প্রিভিউ',
      quickSub: 'যেকোনো বাক্য পেস্ট করে ভাষা ডিটেক্ট টেস্ট করুন',
      quickDetect: 'ভাষা শনাক্ত করুন',
      quickTranslate: 'টার্গেট ভাষায় অনুবাদ',
      feat1Title: 'ফরম্যাট ও লেআউট অক্ষুণ্ণ',
      feat1Desc: 'টেবিল, ছবি, ব্যাকগ্রাউন্ড, স্টাইল এবং Excel ফর্মুলা অক্ষুণ্ণ রেখে একই ফাইল ফরম্যাটে ডাউনলোড।',
      feat2Title: 'স্মার্ট ভাষা সার্চ বক্স',
      feat2Desc: 'ইংরেজি নাম, নিজস্ব ভাষা (বাংলা, العربية, 日本語) বা কোড লিখে ১০০+ ভাষা মুহূর্তেই খুঁজুন।',
      feat3Title: 'দ্রুত ব্যাচ ও ক্যাশ ইঞ্জিন',
      feat3Desc: 'রিপিট হওয়া হেডার/সেল একবারই অনুবাদ করে, মাল্টি-থ্রেড ব্যাচিং ও লাইভ প্রগ্রেস দেখায়।',
      historyTitle: 'সাম্প্রতিক অনুবাদসমূহ',
      noHistory: 'এই সেশনে এখনো কোনো অনুবাদ করা হয়নি।',
    },
  };

  const QUICK_TARGET_CODES = [
    { code: 'bn', label: 'বাংলা' },
    { code: 'en', label: 'English' },
    { code: 'hi', label: 'हिन्दी' },
    { code: 'ar', label: 'العربية' },
    { code: 'es', label: 'Español' },
    { code: 'fr', label: 'Français' },
    { code: 'zh-CN', label: '中文' },
    { code: 'ja', label: '日本語' },
  ];

  // State
  const state = {
    uiLang: localStorage.getItem('lf_ui_lang') || 'en',
    theme: localStorage.getItem('lf_theme') || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'),
    isServerless: false,
    languages: [],
    rawFile: null,
    stagedFile: null, // response from /api/inspect
    detected: null,
    lastBlobUrl: null,
    pollTimer: null,
    elapsedTimer: null,
    jobStartTime: 0,
    isTranslating: false,
  };

  // DOM helpers
  const $ = (id) => document.getElementById(id);

  // Initialize Language Pickers
  const sourcePicker = new window.LanguagePicker($('sourcePicker'), {
    includeAuto: true,
    placeholder: 'Search source language or Auto-detect…',
    onChange: () => {
      checkSameLanguageWarning();
      updateCTAState();
    },
  });

  const targetPicker = new window.LanguagePicker($('targetPicker'), {
    includeAuto: false,
    placeholder: 'Type language name, e.g. Bengali, বাংলা, bn…',
    onChange: (lang) => {
      if (lang) localStorage.setItem('lf_last_target', lang.code);
      syncQuickChips();
      checkSameLanguageWarning();
      updateStepper();
      updateCTAState();
    },
  });

  // Theme
  function applyTheme(theme) {
    state.theme = theme;
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('lf_theme', theme);
    $('themeIconSun').classList.toggle('hidden', theme === 'dark');
    $('themeIconMoon').classList.toggle('hidden', theme !== 'dark');
  }

  // UI Language toggle (EN / বাং)
  function applyUiLang(lang) {
    state.uiLang = lang;
    localStorage.setItem('lf_ui_lang', lang);
    const dict = I18N[lang] || I18N.en;
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.dataset.i18n;
      if (dict[key]) el.textContent = dict[key];
    });
    document.querySelectorAll('[data-i18n-html]').forEach((el) => {
      const key = el.dataset.i18nHtml;
      if (dict[key]) el.innerHTML = dict[key];
    });
    $('uiLangLabel').textContent = lang === 'en' ? 'বাং' : 'EN';
  }

  // Toast helper
  function toast(message, kind = 'info') {
    const el = document.createElement('div');
    el.className = `toast ${kind}`;
    el.textContent = message;
    $('toastStack').appendChild(el);
    setTimeout(() => el.remove(), 4200);
  }

  // Stepper UI
  function updateStepper(completed = false) {
    const hasFile = Boolean(state.stagedFile);
    const hasTarget = Boolean(targetPicker.getValue());

    const s1 = $('step1');
    const s2 = $('step2');
    const s3 = $('step3');
    const l1 = $('line1');
    const l2 = $('line2');

    s1.className = 'step ' + (hasFile ? 'done' : 'active');
    l1.className = 'step-line ' + (hasFile ? 'filled' : '');

    if (completed) {
      s2.className = 'step done';
      l2.className = 'step-line filled';
      s3.className = 'step done';
    } else if (hasFile && hasTarget) {
      s2.className = 'step done';
      l2.className = 'step-line filled';
      s3.className = 'step active';
    } else if (hasFile) {
      s2.className = 'step active';
      l2.className = 'step-line';
      s3.className = 'step';
    } else {
      s2.className = 'step';
      l2.className = 'step-line';
      s3.className = 'step';
    }
  }

  function updateCTAState() {
    const ready = Boolean(state.stagedFile) && Boolean(targetPicker.getValue()) && !state.isTranslating;
    $('translateBtn').disabled = !ready;
  }

  function checkSameLanguageWarning() {
    const target = targetPicker.getValue();
    const src = sourcePicker.getValue();
    const detectedCode = state.detected && state.detected.code !== 'auto' ? state.detected.code : '';
    const effectiveSrc = src && src !== 'auto' ? src : detectedCode;
    const same = Boolean(target && effectiveSrc && target.toLowerCase() === effectiveSrc.toLowerCase());
    $('sameLangAlert').classList.toggle('hidden', !same);
  }

  function renderQuickTargetChips() {
    const box = $('quickTargetChips');
    box.innerHTML = QUICK_TARGET_CODES.map(
      (item) => `<button type="button" class="qchip" data-code="${item.code}">${item.label}</button>`
    ).join('');
    box.querySelectorAll('.qchip').forEach((btn) => {
      btn.addEventListener('click', () => {
        targetPicker.setValue(btn.dataset.code);
      });
    });
    syncQuickChips();
  }

  function syncQuickChips() {
    const cur = (targetPicker.getValue() || '').toLowerCase();
    document.querySelectorAll('#quickTargetChips .qchip').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.code.toLowerCase() === cur);
    });
  }

  // Upload & Inspect
  async function handleFileSelected(file) {
    if (!file) return;
    stopPolling();
    $('resultCard').classList.add('hidden');
    $('progressPanel').classList.add('hidden');
    $('dropzone').classList.add('hidden');
    $('fileCard').classList.add('hidden');
    $('inspectingCard').classList.remove('hidden');
    $('inspectingFilename').textContent = file.name;

    try {
      state.rawFile = file;
      const info = await api.inspectFile(file);
      state.stagedFile = info;
      state.detected = info.detected;
      renderFileCard(info);
      $('inspectingCard').classList.add('hidden');
      $('fileCard').classList.remove('hidden');

      // Show contextual Excel option
      const isExcel = info.ext === '.xlsx' || info.ext === '.xlsm';
      $('sheetNamesOption').classList.toggle('hidden', !isExcel);

      // Update source picker neatly to show detected language
      if (info.detected && info.detected.code && info.detected.code !== 'auto') {
        sourcePicker.setValue(info.detected.code, true);
      } else {
        sourcePicker.setValue('auto', true);
      }

      checkSameLanguageWarning();
      updateStepper();
      updateCTAState();
    } catch (err) {
      $('inspectingCard').classList.add('hidden');
      $('dropzone').classList.remove('hidden');
      state.stagedFile = null;
      state.detected = null;
      toast(err.message || 'Could not inspect this file.', 'error');
      updateStepper();
      updateCTAState();
    }
  }

  function renderFileCard(info) {
    const badge = $('fileBadge');
    const cleanExt = info.ext.replace('.', '');
    badge.textContent = cleanExt.toUpperCase();
    badge.className = `file-badge ${cleanExt}`;

    $('fileName').textContent = info.filename;
    $('fileSize').textContent = info.size_human;

    const m = info.metadata || {};
    const parts = [info.format_label];
    if (m.pages != null) parts.push(`${m.pages} page${m.pages === 1 ? '' : 's'}`);
    if (m.sheets != null) parts.push(`${m.sheets} sheet${m.sheets === 1 ? '' : 's'}`);
    if (m.slides != null) parts.push(`${m.slides} slide${m.slides === 1 ? '' : 's'}`);
    if (m.tables != null && m.tables > 0) parts.push(`${m.tables} table${m.tables === 1 ? '' : 's'}`);
    if (m.images != null && m.images > 0) parts.push(`${m.images} image${m.images === 1 ? '' : 's'}`);
    if (m.formulas_preserved > 0) parts.push(`${m.formulas_preserved} formula${m.formulas_preserved === 1 ? '' : 's'} kept`);
    if (m.rows != null) parts.push(`${m.rows} rows`);
    if (m.words != null) parts.push(`~${m.words.toLocaleString()} words`);
    $('fileMeta').innerHTML = parts.map((p) => `<span>${escapeHtml(p)}</span>`).join(' · ');

    const d = info.detected || {};
    if (d.code && d.code !== 'auto') {
      const native = d.native && d.native !== d.name ? ` (${d.native})` : '';
      $('detectedLangName').textContent = `${d.name}${native}`;
      const confPct = d.confidence ? `${Math.round(d.confidence * 100)}% confident` : '';
      $('detectedConf').textContent = confPct;
      $('detectedConf').classList.toggle('hidden', !confPct);
      $('useDetectedBtn').classList.remove('hidden');
    } else {
      $('detectedLangName').textContent = 'Auto-detect (mixed or short text)';
      $('detectedConf').classList.add('hidden');
      $('useDetectedBtn').classList.add('hidden');
    }

    const previewEl = $('samplePreview');
    if (info.sample && info.sample.trim()) {
      previewEl.textContent = info.sample.trim();
      previewEl.classList.remove('hidden');
    } else {
      previewEl.classList.add('hidden');
    }

    renderWarnings($('inspectWarnings'), info.warnings);
  }

  function renderWarnings(container, warnings) {
    if (!warnings || !warnings.length) {
      container.classList.add('hidden');
      container.innerHTML = '';
      return;
    }
    container.innerHTML = warnings.map((w) => `<div class="warning-item">⚠ ${escapeHtml(w)}</div>`).join('');
    container.classList.remove('hidden');
  }

  function resetToUpload() {
    stopPolling();
    if (state.lastBlobUrl) {
      URL.revokeObjectURL(state.lastBlobUrl);
      state.lastBlobUrl = null;
    }
    state.rawFile = null;
    state.stagedFile = null;
    state.detected = null;
    $('fileInput').value = '';
    $('fileCard').classList.add('hidden');
    $('resultCard').classList.add('hidden');
    $('progressPanel').classList.add('hidden');
    $('sheetNamesOption').classList.add('hidden');
    $('dropzone').classList.remove('hidden');
    sourcePicker.setValue('auto', true);
    checkSameLanguageWarning();
    updateStepper();
    updateCTAState();
  }

  // Translation Job Flow
  async function startTranslation() {
    if (!state.stagedFile || !targetPicker.getValue()) return;
    state.isTranslating = true;
    updateCTAState();
    $('resultCard').classList.add('hidden');
    $('progressPanel').classList.remove('hidden');
    $('progressStage').textContent = 'Uploading & starting job…';
    $('progressPct').textContent = '2%';
    $('progressFill').style.width = '2%';
    $('progressTimer').textContent = '0.0s';

    state.jobStartTime = Date.now();
    state.elapsedTimer = setInterval(() => {
      const s = (Date.now() - state.jobStartTime) / 1000;
      $('progressTimer').textContent = `${s.toFixed(1)}s`;
    }, 200);

    try {
      if (state.isServerless && state.rawFile) {
        $('progressStage').textContent = 'Translating & preserving document layout…';
        $('progressPct').textContent = '…';
        $('progressFill').style.width = '68%';
        $('progressMeta').textContent = `${state.rawFile.name} → ${targetPicker.getSelected()?.name || targetPicker.getValue()}`;
        const res = await api.translateSync({
          file: state.rawFile,
          target: targetPicker.getValue(),
          source: sourcePicker.getValue() || 'auto',
          preserveLayout: $('preserveLayoutToggle').checked,
          translateSheetNames: $('translateSheetNamesToggle').checked,
        });
        stopPolling(true);
        state.isTranslating = false;
        $('progressPanel').classList.add('hidden');
        if (state.lastBlobUrl) URL.revokeObjectURL(state.lastBlobUrl);
        state.lastBlobUrl = URL.createObjectURL(res.blob);
        renderResultCard({
          output_name: res.outputName,
          output_size_human: formatBytesHuman(res.blob.size),
          source_code: sourcePicker.getValue() || 'auto',
          target_code: targetPicker.getValue(),
          target_name: res.targetName,
          ext: state.stagedFile.ext,
          elapsed_ms: res.elapsedMs,
          stats: res.stats,
          warnings: res.stats.warnings || [],
          download_url: state.lastBlobUrl,
        });
        updateStepper(true);
        updateCTAState();
        toast('Translation complete! Ready to download.', 'success');
        return;
      }

      const job = await api.startTranslation({
        fileId: state.stagedFile.file_id,
        target: targetPicker.getValue(),
        source: sourcePicker.getValue() || 'auto',
        preserveLayout: $('preserveLayoutToggle').checked,
        translateSheetNames: $('translateSheetNamesToggle').checked,
      });
      pollJob(job.job_id);
    } catch (err) {
      stopPolling();
      state.isTranslating = false;
      $('progressPanel').classList.add('hidden');
      updateCTAState();
      toast(err.message || 'Could not start translation.', 'error');
    }
  }

  function pollJob(jobId) {
    stopPolling(false);
    const tick = async () => {
      try {
        const job = await api.getJob(jobId);
        $('progressStage').textContent = job.stage || 'Translating…';
        $('progressPct').textContent = `${job.progress || 0}%`;
        $('progressFill').style.width = `${Math.max(3, job.progress || 0)}%`;
        $('progressMeta').textContent = `${job.original_name} → ${job.target_name} (${job.target_code})`;

        if (job.status === 'completed') {
          stopPolling(true);
          state.isTranslating = false;
          $('progressPanel').classList.add('hidden');
          renderResultCard(job);
          updateStepper(true);
          updateCTAState();
          refreshHistory();
          toast('Translation complete! Ready to download.', 'success');
          return;
        }
        if (job.status === 'failed') {
          stopPolling(true);
          state.isTranslating = false;
          $('progressPanel').classList.add('hidden');
          updateCTAState();
          toast(job.error || 'Translation failed.', 'error');
          return;
        }
      } catch (err) {
        stopPolling(true);
        state.isTranslating = false;
        $('progressPanel').classList.add('hidden');
        updateCTAState();
        toast(err.message || 'Lost connection to job status.', 'error');
      }
    };

    tick();
    state.pollTimer = setInterval(tick, 650);
  }

  function stopPolling(clearElapsed = true) {
    if (state.pollTimer) {
      clearInterval(state.pollTimer);
      state.pollTimer = null;
    }
    if (clearElapsed && state.elapsedTimer) {
      clearInterval(state.elapsedTimer);
      state.elapsedTimer = null;
    }
  }

  function renderResultCard(job) {
    $('resultFilename').textContent = `${job.output_name} (${job.output_size_human || ''})`;
    const srcLabel = job.source_code === 'auto' ? 'Auto' : job.source_code.toUpperCase();
    $('resultRoute').textContent = `${srcLabel} → ${job.target_name} (${job.target_code})`;

    const st = job.stats || {};
    const elapsedSec = ((job.elapsed_ms || 0) / 1000).toFixed(1);
    const statItems = [
      { label: 'Format', val: job.ext.replace('.', '').toUpperCase() },
      { label: 'Translated', val: (st.translated_segments ?? 0).toLocaleString() },
      { label: 'Cache hits', val: (st.cached_segments ?? 0).toLocaleString() },
      { label: 'Time', val: `${elapsedSec}s` },
    ];
    $('resultStats').innerHTML = statItems
      .map((item) => `<div class="stat-box"><span>${item.label}</span><strong>${item.val}</strong></div>`)
      .join('');

    renderWarnings($('resultWarnings'), job.warnings);

    const dl = $('downloadLink');
    dl.href = job.download_url;
    dl.setAttribute('download', job.output_name);

    $('resultCard').classList.remove('hidden');
    $('resultCard').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  // History Drawer
  async function refreshHistory() {
    try {
      const data = await api.listJobs();
      const jobs = data.jobs || [];
      const countEl = $('historyCount');
      countEl.textContent = jobs.length;
      countEl.classList.toggle('hidden', jobs.length === 0);

      const listEl = $('historyList');
      if (!jobs.length) {
        const dict = I18N[state.uiLang] || I18N.en;
        listEl.innerHTML = `<p class="empty-history">${dict.noHistory}</p>`;
        return;
      }

      listEl.innerHTML = jobs
        .map((j) => {
          const badgeColor = j.status === 'completed' ? 'color:var(--emerald)' : j.status === 'failed' ? 'color:var(--rose)' : 'color:var(--primary)';
          return `
            <div class="history-item">
              <div class="history-item-top">
                <span class="history-name">${escapeHtml(j.output_name || j.original_name)}</span>
                <span style="font-size:0.72rem;font-weight:700;${badgeColor}">${escapeHtml(j.status)}</span>
              </div>
              <div class="history-meta">
                ${escapeHtml(j.source_code)} → ${escapeHtml(j.target_name)} (${escapeHtml(j.target_code)}) · ${escapeHtml(j.output_size_human || j.input_size_human || '')}
              </div>
              <div class="history-actions">
                ${j.status === 'completed' ? `<a class="mini-btn primary-mini" style="text-decoration:none" href="${j.download_url}" download="${escapeHtml(j.output_name)}">Download</a>` : ''}
                <button type="button" class="mini-btn del-job-btn" data-id="${j.job_id}">Delete</button>
              </div>
            </div>
          `;
        })
        .join('');

      listEl.querySelectorAll('.del-job-btn').forEach((btn) => {
        btn.addEventListener('click', async () => {
          try {
            await api.deleteJob(btn.dataset.id);
            refreshHistory();
          } catch (err) {
            toast(err.message, 'error');
          }
        });
      });
    } catch (_) {
      // ignore background history errors
    }
  }

  function toggleDrawer(open) {
    $('drawerBackdrop').classList.toggle('hidden', !open);
    $('historyDrawer').classList.toggle('hidden', !open);
    if (open) refreshHistory();
  }

  // Health & Languages Bootstrap
  async function init() {
    applyTheme(state.theme);
    applyUiLang(state.uiLang);
    renderQuickTargetChips();

    try {
      const [h, langData] = await Promise.all([api.health(), api.getLanguages()]);
      state.isServerless = Boolean(h.serverless);
      $('healthPill').classList.add('online');
      $('healthText').textContent = state.isServerless ? `Cloud Ready · v${h.version}` : `API Ready · v${h.version}`;
      if (state.isServerless) {
        $('historyBtn').classList.add('hidden');
      }
      state.languages = langData.languages || [];
      sourcePicker.setLanguages(state.languages);
      targetPicker.setLanguages(state.languages);

      const lastTarget = localStorage.getItem('lf_last_target') || 'bn';
      targetPicker.setValue(lastTarget, true);
      syncQuickChips();
      updateCTAState();
    } catch (err) {
      $('healthPill').classList.add('offline');
      $('healthText').textContent = 'API Offline';
      toast('Could not connect to backend API. Ensure run.bat / server is running.', 'error');
    }

    refreshHistory();
  }

  function formatBytesHuman(bytes) {
    if (!bytes) return '0 B';
    const units = ['B', 'KB', 'MB', 'GB'];
    let v = bytes;
    let i = 0;
    while (v >= 1024 && i < units.length - 1) { v /= 1024; i += 1; }
    return i === 0 ? `${v} B` : `${v.toFixed(1)} ${units[i]}`;
  }

  function escapeHtml(str) {
    return String(str || '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  // Event Bindings
  $('themeBtn').addEventListener('click', () => applyTheme(state.theme === 'dark' ? 'light' : 'dark'));
  $('uiLangBtn').addEventListener('click', () => applyUiLang(state.uiLang === 'en' ? 'bn' : 'en'));
  $('historyBtn').addEventListener('click', () => toggleDrawer(true));
  $('closeDrawerBtn').addEventListener('click', () => toggleDrawer(false));
  $('drawerBackdrop').addEventListener('click', () => toggleDrawer(false));

  const dropzone = $('dropzone');
  const fileInput = $('fileInput');

  $('browseBtn').addEventListener('click', (e) => {
    e.stopPropagation();
    fileInput.click();
  });
  dropzone.addEventListener('click', () => fileInput.click());
  dropzone.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      fileInput.click();
    }
  });
  fileInput.addEventListener('change', () => {
    if (fileInput.files && fileInput.files[0]) handleFileSelected(fileInput.files[0]);
  });

  ['dragenter', 'dragover'].forEach((ev) => {
    dropzone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropzone.classList.add('dragover');
    });
  });
  ['dragleave', 'drop'].forEach((ev) => {
    dropzone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
    });
  });
  dropzone.addEventListener('drop', (e) => {
    const f = e.dataTransfer?.files?.[0];
    if (f) handleFileSelected(f);
  });

  $('changeFileBtn').addEventListener('click', resetToUpload);
  $('anotherBtn').addEventListener('click', resetToUpload);
  $('useDetectedBtn').addEventListener('click', () => {
    if (state.detected && state.detected.code && state.detected.code !== 'auto') {
      sourcePicker.setValue(state.detected.code);
      toast(`Source set to ${state.detected.name}`);
    }
  });

  $('swapBtn').addEventListener('click', () => {
    const src = sourcePicker.getValue();
    const tgt = targetPicker.getValue();
    const detectedCode = state.detected && state.detected.code !== 'auto' ? state.detected.code : '';
    const effectiveSrc = src && src !== 'auto' ? src : detectedCode;

    if (tgt) sourcePicker.setValue(tgt, true);
    if (effectiveSrc) targetPicker.setValue(effectiveSrc, true);

    syncQuickChips();
    checkSameLanguageWarning();
    updateStepper();
    updateCTAState();
  });

  $('translateBtn').addEventListener('click', startTranslation);

  // Quick Detect & Preview
  $('quickToggle').addEventListener('click', () => {
    const body = $('quickBody');
    const isHidden = body.classList.toggle('hidden');
    $('quickChevron').classList.toggle('open', !isHidden);
    $('quickToggle').setAttribute('aria-expanded', String(!isHidden));
  });

  $('quickDetectBtn').addEventListener('click', async () => {
    const txt = $('quickInput').value.trim();
    if (!txt) {
      toast('Please enter some text first.', 'error');
      return;
    }
    try {
      const res = await api.detectText(txt);
      const d = res.detected;
      const badge = $('quickDetectedBadge');
      if (d && d.code !== 'auto') {
        const pct = d.confidence ? ` · ${Math.round(d.confidence * 100)}%` : '';
        badge.textContent = `Detected: ${d.name} (${d.code})${pct}`;
        sourcePicker.setValue(d.code);
      } else {
        badge.textContent = 'Could not confidently detect language';
      }
      badge.classList.remove('hidden');
    } catch (err) {
      toast(err.message, 'error');
    }
  });

  $('quickTranslateBtn').addEventListener('click', async () => {
    const txt = $('quickInput').value.trim();
    const tgt = targetPicker.getValue();
    if (!txt) {
      toast('Please enter some text first.', 'error');
      return;
    }
    if (!tgt) {
      toast('Select a target language above first.', 'error');
      return;
    }
    const out = $('quickOutput');
    out.textContent = 'Translating…';
    out.classList.remove('hidden');
    try {
      const res = await api.translateText(txt, tgt, sourcePicker.getValue() || 'auto');
      out.textContent = res.translated;
      if (res.detected && res.detected.code !== 'auto') {
        const badge = $('quickDetectedBadge');
        badge.textContent = `Detected: ${res.detected.name} (${res.detected.code})`;
        badge.classList.remove('hidden');
      }
    } catch (err) {
      out.textContent = `Error: ${err.message}`;
    }
  });

  init();
})();
