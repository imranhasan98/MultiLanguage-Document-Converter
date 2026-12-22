/**
 * Searchable Language Input Box / Combobox component.
 * Supports English name, native name, aliases, ISO code, and keyboard navigation.
 */
class LanguagePicker {
  constructor(container, options = {}) {
    this.container = container;
    this.includeAuto = Boolean(options.includeAuto);
    this.placeholder = options.placeholder || 'Type any language name or code…';
    this.onChange = typeof options.onChange === 'function' ? options.onChange : () => {};
    this.languages = [];
    this.filtered = [];
    this.selected = this.includeAuto ? { code: 'auto', name: 'Auto-detect', native: 'Automatic detection', aliases: [] } : null;
    this.highlightIdx = -1;
    this.isOpen = false;

    this._renderShell();
    this._bindEvents();
    this._syncInputLabel();
  }

  _renderShell() {
    this.container.innerHTML = `
      <div class="picker-box">
        <span class="picker-search-icon" aria-hidden="true">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
        </span>
        <input type="text" class="picker-input" autocomplete="off" spellcheck="false" placeholder="${this.placeholder}" />
        <span class="picker-code-badge hidden"></span>
        <button type="button" class="picker-clear hidden" aria-label="Clear language" title="Clear">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
            <line x1="18" y1="6" x2="6" y2="18"></line>
            <line x1="6" y1="6" x2="18" y2="18"></line>
          </svg>
        </button>
      </div>
      <div class="picker-dropdown hidden" role="listbox"></div>
    `;

    this.boxEl = this.container.querySelector('.picker-box');
    this.inputEl = this.container.querySelector('.picker-input');
    this.badgeEl = this.container.querySelector('.picker-code-badge');
    this.clearBtn = this.container.querySelector('.picker-clear');
    this.dropdownEl = this.container.querySelector('.picker-dropdown');
  }

  _bindEvents() {
    this.inputEl.addEventListener('focus', () => {
      this.inputEl.select();
      this._filter('');
      this.open();
    });

    this.inputEl.addEventListener('input', () => {
      this._filter(this.inputEl.value);
      this.open();
    });

    this.inputEl.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        if (!this.isOpen) this.open();
        this.highlightIdx = Math.min(this.filtered.length - 1, this.highlightIdx + 1);
        this._renderOptions();
        this._scrollHighlightedIntoView();
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        this.highlightIdx = Math.max(0, this.highlightIdx - 1);
        this._renderOptions();
        this._scrollHighlightedIntoView();
      } else if (e.key === 'Enter') {
        e.preventDefault();
        if (this.isOpen && this.filtered[this.highlightIdx]) {
          this.select(this.filtered[this.highlightIdx]);
        } else if (this.filtered.length === 1) {
          this.select(this.filtered[0]);
        }
      } else if (e.key === 'Escape') {
        this.close();
        this._syncInputLabel();
        this.inputEl.blur();
      }
    });

    this.clearBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      if (this.includeAuto) {
        this.select({ code: 'auto', name: 'Auto-detect', native: 'Automatic detection', aliases: [] });
      } else {
        this.selected = null;
        this._syncInputLabel();
        this.onChange(null);
      }
      this.inputEl.focus();
    });

    document.addEventListener('click', (e) => {
      if (!this.container.contains(e.target)) {
        this.close();
        this._syncInputLabel();
      }
    });
  }

  setLanguages(list) {
    this.languages = Array.isArray(list) ? list : [];
    this._filter('');
    if (this.selected && this.selected.code !== 'auto') {
      const updated = this.languages.find((l) => l.code.toLowerCase() === this.selected.code.toLowerCase());
      if (updated) this.selected = updated;
    }
    this._syncInputLabel();
  }

  setValue(code, silent = false) {
    if (!code || code === 'auto') {
      if (this.includeAuto) {
        this.selected = { code: 'auto', name: 'Auto-detect', native: 'Automatic detection', aliases: [] };
      } else {
        this.selected = null;
      }
    } else {
      const found = this.languages.find((l) => l.code.toLowerCase() === String(code).toLowerCase());
      if (found) {
        this.selected = found;
      }
    }
    this._syncInputLabel();
    if (!silent) this.onChange(this.selected);
  }

  getValue() {
    return this.selected ? this.selected.code : '';
  }

  getSelected() {
    return this.selected;
  }

  select(lang) {
    this.selected = lang;
    this._syncInputLabel();
    this.close();
    this.onChange(lang);
  }

  open() {
    this.isOpen = true;
    this.dropdownEl.classList.remove('hidden');
    this._renderOptions();
  }

  close() {
    this.isOpen = false;
    this.dropdownEl.classList.add('hidden');
    this.highlightIdx = -1;
  }

  _filter(query) {
    const q = (query || '').trim().toLowerCase();
    const base = this.includeAuto
      ? [{ code: 'auto', name: 'Auto-detect', native: 'Automatic detection', aliases: ['auto', 'detect'] }, ...this.languages]
      : this.languages;

    if (!q) {
      this.filtered = base;
    } else {
      const scored = [];
      for (const item of base) {
        const nameL = (item.name || '').toLowerCase();
        const nativeL = (item.native || '').toLowerCase();
        const codeL = (item.code || '').toLowerCase();
        const aliasesL = (item.aliases || []).map((a) => a.toLowerCase());

        let score = 999;
        if (codeL === q) score = 0;
        else if (nameL === q || nativeL === q) score = 1;
        else if (nameL.startsWith(q) || nativeL.startsWith(q) || codeL.startsWith(q)) score = 2;
        else if (aliasesL.some((a) => a === q)) score = 3;
        else if (aliasesL.some((a) => a.startsWith(q))) score = 4;
        else if (nameL.includes(q) || nativeL.includes(q) || codeL.includes(q)) score = 5;
        else if (aliasesL.some((a) => a.includes(q))) score = 6;

        if (score < 999) scored.push({ score, item });
      }
      scored.sort((a, b) => a.score - b.score || a.item.name.localeCompare(b.item.name));
      this.filtered = scored.map((s) => s.item);
    }

    this.highlightIdx = this.filtered.length ? 0 : -1;
    if (this.isOpen) this._renderOptions();
  }

  _renderOptions() {
    if (!this.filtered.length) {
      this.dropdownEl.innerHTML = `<div class="picker-empty">No matching language found</div>`;
      return;
    }

    const selCode = this.selected ? this.selected.code : null;
    this.dropdownEl.innerHTML = this.filtered
      .map((item, idx) => {
        const isSel = selCode === item.code;
        const isHi = idx === this.highlightIdx;
        return `
          <div class="picker-option ${isSel ? 'selected' : ''} ${isHi ? 'highlighted' : ''}" data-idx="${idx}" role="option" aria-selected="${isSel}">
            <div class="picker-opt-names">
              <span class="picker-opt-main">${this._escape(item.name)}</span>
              <span class="picker-opt-native">${this._escape(item.native || '')}</span>
            </div>
            <span class="picker-opt-code">${this._escape(item.code)}</span>
          </div>
        `;
      })
      .join('');

    this.dropdownEl.querySelectorAll('.picker-option').forEach((el) => {
      el.addEventListener('mousedown', (e) => {
        e.preventDefault();
        const idx = Number(el.dataset.idx);
        if (this.filtered[idx]) this.select(this.filtered[idx]);
      });
    });
  }

  _scrollHighlightedIntoView() {
    const el = this.dropdownEl.querySelector('.picker-option.highlighted');
    if (el) el.scrollIntoView({ block: 'nearest' });
  }

  _syncInputLabel() {
    if (this.selected) {
      const nativePart =
        this.selected.native && this.selected.native !== this.selected.name && this.selected.code !== 'auto'
          ? ` — ${this.selected.native}`
          : '';
      this.inputEl.value = `${this.selected.name}${nativePart}`;
      this.badgeEl.textContent = this.selected.code;
      this.badgeEl.classList.remove('hidden');
      this.clearBtn.classList.toggle('hidden', this.includeAuto && this.selected.code === 'auto');
    } else {
      this.inputEl.value = '';
      this.badgeEl.classList.add('hidden');
      this.clearBtn.classList.add('hidden');
    }
  }

  _escape(str) {
    return String(str).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
}

window.LanguagePicker = LanguagePicker;
