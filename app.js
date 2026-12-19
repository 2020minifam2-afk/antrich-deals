/* ANTRICH 특가 — 데이터 렌더링 스크립트 */
(() => {
  'use strict';

  const state = {
    data: null,
    items: [],
    tab: 'all',
    query: '',
    sort: 'recommended',
  };

  const $ = (sel) => document.querySelector(sel);
  const els = {
    updatedAt: $('#updatedAt'),
    totalCount: $('#totalCount'),
    tabs: $('#categoryTabs'),
    search: $('#searchInput'),
    searchClear: $('#searchClear'),
    sort: $('#sortSelect'),
    grid: $('#dealGrid'),
    resultsCount: $('#resultsCount'),
    empty: $('#emptyState'),
    emptyReset: $('#emptyReset'),
    loadError: $('#loadError'),
    disclaimer: $('#disclaimer'),
    year: $('#year'),
  };

  const HTML_ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  const escapeHtml = (value) => String(value == null ? '' : value).replace(/[&<>"']/g, (ch) => HTML_ESCAPES[ch]);

  const formatWon = (value) => {
    const n = Number(value);
    return Number.isFinite(n) ? Math.round(n).toLocaleString('ko-KR') : '0';
  };

  const safeHttpUrl = (value) => {
    try {
      const u = new URL(String(value), window.location.href);
      return u.protocol === 'https:' || u.protocol === 'http:' ? u.href : '';
    } catch (_) {
      return '';
    }
  };

  function defaultGroups(data) {
    const counts = data.counts || {};
    return [
      { id: 'all', label: '전체', count: counts.total || 0 },
      { id: 'goldbox', label: '골드박스', count: counts.goldbox || 0 },
    ];
  }

  function tabCounts(data) {
    const counts = data.counts || {};
    const byGroup = counts.byGroup || {};
    const map = { all: counts.total || 0, goldbox: counts.goldbox || 0 };
    for (const g of data.groups || []) {
      if (g.id !== 'all' && g.id !== 'goldbox') map[g.id] = byGroup[g.id] || 0;
    }
    return map;
  }

  function renderTabs() {
    const data = state.data;
    const groups = (data.groups && data.groups.length ? data.groups : defaultGroups(data)).filter(
      (g) => g.id === 'all' || g.id === 'goldbox' || (data.counts && data.counts.byGroup && data.counts.byGroup[g.id] > 0)
    );
    const counts = tabCounts(data);

    els.tabs.innerHTML = groups
      .map((g) => {
        const selected = g.id === state.tab;
        return (
          `<button type="button" class="tab" role="tab" data-tab="${escapeHtml(g.id)}"` +
          ` aria-selected="${selected ? 'true' : 'false'}" tabindex="${selected ? '0' : '-1'}">` +
          `${escapeHtml(g.label)}<span class="tab-count">${counts[g.id] || 0}</span></button>`
        );
      })
      .join('');
  }

  function getTokens(query) {
    return String(query || '')
      .toLowerCase()
      .split(/\s+/)
      .map((t) => t.trim())
      .filter(Boolean);
  }

  function filterItems() {
    const { tab, query } = state;
    const tokens = getTokens(query);
    return state.items.filter((item) => {
      if (tab === 'goldbox') {
        if (!item.isGoldbox) return false;
      } else if (tab !== 'all' && item.group !== tab) {
        return false;
      }
      if (!tokens.length) return true;
      const haystack = `${item.name} ${item.category || ''}`.toLowerCase();
      return tokens.every((t) => haystack.includes(t));
    });
  }

  function sortItems(items) {
    const arr = items.slice();
    if (state.sort === 'price-asc') {
      arr.sort((a, b) => a.price - b.price || (a.rank || 0) - (b.rank || 0) || a.name.localeCompare(b.name, 'ko'));
    } else if (state.sort === 'price-desc') {
      arr.sort((a, b) => b.price - a.price || (a.rank || 0) - (b.rank || 0) || a.name.localeCompare(b.name, 'ko'));
    }
    return arr;
  }

  function cardHtml(item, index) {
    const url = safeHttpUrl(item.url);
    if (!url) return '';
    const image = safeHttpUrl(item.image);
    const name = escapeHtml(item.name);
    const category = escapeHtml(item.category || '');
    const badges = [];
    if (item.isGoldbox) badges.push('<span class="badge badge-goldbox">골드박스</span>');
    if (item.isRocket) badges.push('<span class="badge badge-rocket">로켓배송</span>');
    if (item.isFreeShipping) badges.push('<span class="badge badge-free">무료배송</span>');

    const eager = index < 4;
    const imgTag = image
      ? `<img src="${escapeHtml(image)}" alt="${name}" ${eager ? 'loading="eager" fetchpriority="high"' : 'loading="lazy"'} decoding="async" referrerpolicy="no-referrer" onerror="this.style.display='none'">`
      : '';

    return (
      `<article class="card" data-id="${escapeHtml(item.id)}">` +
      `<a class="card-thumb" href="${escapeHtml(url)}" target="_blank" rel="noopener sponsored" aria-label="${name} 쿠팡에서 보기">` +
      imgTag +
      (badges.length ? `<span class="badges">${badges.join('')}</span>` : '') +
      `</a>` +
      `<div class="card-body">` +
      (category ? `<p class="card-cat">${category}</p>` : '') +
      `<h3 class="card-name">${name}</h3>` +
      `<p class="card-price">${formatWon(item.price)}<span class="won">원</span></p>` +
      `<a class="card-cta" href="${escapeHtml(url)}" target="_blank" rel="noopener sponsored">쿠팡에서 보기 <span aria-hidden="true">↗</span></a>` +
      `</div></article>`
    );
  }

  function activeTabLabel() {
    const groups = (state.data && state.data.groups) || [];
    const found = groups.find((g) => g.id === state.tab);
    return found ? found.label : '전체';
  }

  function updateResultsText(count) {
    const q = state.query.trim();
    const label = state.tab === 'all' ? '' : ` · ${activeTabLabel()}`;
    const search = q ? ` · “${q}”` : '';
    els.resultsCount.textContent = `${count}개 상품${label}${search}`;
  }

  function render() {
    if (!state.data) return;
    const filter = filterItems();
    const items = sortItems(filter);
    updateResultsText(items.length);
    els.searchClear.hidden = !state.query;

    if (!items.length) {
      els.grid.innerHTML = '';
      els.grid.hidden = true;
      els.empty.hidden = false;
      return;
    }
    els.empty.hidden = true;
    els.grid.hidden = false;
    els.grid.innerHTML = items.map(cardHtml).join('');
  }

  function setTab(tabId) {
    if (state.tab === tabId) return;
    state.tab = tabId;
    renderTabs();
    const active = els.tabs.querySelector(`[data-tab="${CSS.escape(tabId)}"]`);
    if (active) active.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' });
    render();
  }

  function bindEvents() {
    let timer = null;
    els.search.addEventListener('input', () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        state.query = els.search.value;
        render();
      }, 90);
    });

    els.search.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        clearTimeout(timer);
        state.query = els.search.value;
        render();
        els.search.blur();
      }
    });

    els.searchClear.addEventListener('click', () => {
      els.search.value = '';
      state.query = '';
      render();
      els.search.focus();
    });

    els.sort.addEventListener('change', () => {
      state.sort = els.sort.value;
      render();
    });

    els.tabs.addEventListener('click', (e) => {
      const btn = e.target.closest('.tab');
      if (!btn) return;
      setTab(btn.dataset.tab);
    });

    els.tabs.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      const tabs = Array.from(els.tabs.querySelectorAll('.tab'));
      const idx = tabs.indexOf(document.activeElement);
      if (idx < 0) return;
      e.preventDefault();
      const next = tabs[(idx + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
      next.focus();
      setTab(next.dataset.tab);
    });

    els.emptyReset.addEventListener('click', () => {
      state.tab = 'all';
      state.query = '';
      state.sort = 'recommended';
      els.search.value = '';
      els.sort.value = 'recommended';
      renderTabs();
      render();
    });
  }

  function init(data) {
    state.data = data;
    state.items = Array.isArray(data.items) ? data.items : [];

    const total = (data.counts && data.counts.total) || state.items.length;
    els.updatedAt.textContent = `최종 업데이트 ${data.updatedAtLabel || '-'}`;
    els.totalCount.textContent = `총 ${total.toLocaleString('ko-KR')}개 상품`;
    if (data.disclaimer) els.disclaimer.textContent = data.disclaimer;

    renderTabs();
    render();
  }

  async function load() {
    try {
      const res = await fetch('data/deals.json', { cache: 'no-store' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      init(data);
    } catch (err) {
      console.error('deals load failed', err);
      els.updatedAt.textContent = '최종 업데이트 정보 없음';
      els.totalCount.textContent = '상품 0개';
      els.loadError.hidden = false;
    }
  }

  function updatePlaceholder() {
    const wide = window.matchMedia('(min-width: 640px)').matches;
    els.search.placeholder = wide ? '상품명 검색 (예: 화장지, 무선이어폰)' : '상품명 검색';
  }

  if (els.year) els.year.textContent = String(new Date().getFullYear());
  updatePlaceholder();
  window.addEventListener('resize', updatePlaceholder);
  bindEvents();
  load();
})();
