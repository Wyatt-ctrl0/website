/* ─────────────────────────────────────────────────────────────────────────────
   Knack Drops · Storefront theme.js (vanilla, no deps)
   • Theme toggle (light/dark, persisted)
   • Cart drawer (Shopify Ajax in prod, /api/preview/cart/* in preview)
   • Newsletter modal (first visit, category picker, email submit)
   • Countdown ticker
   • PDP gallery + thumbs + lightbox + qty + add-to-cart
   • Product card hover Add button (delegated)
   • Collection filters (chips, search, sort)
   • Scroll reveals — DEFAULT VISIBLE; observer fades in if JS is alive
   ───────────────────────────────────────────────────────────────────────────── */
(function () {
  'use strict';
  var KNACK = window.KNACK || {}; var S = KNACK.settings || {};
  var PREVIEW = !!window.KNACK_PREVIEW;
  var BASE = PREVIEW ? (window.KNACK_PREVIEW_API || '') : '';

  var $  = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  function on(el, ev, fn, opts) { if (el) el.addEventListener(ev, fn, opts); }
  function pad2(n) { n = n|0; return n < 10 ? '0'+n : ''+n; }
  function money(n) { var v = Number(n) || 0; return '$' + v.toFixed(2); }

  /* 1. Theme toggle */
  function initTheme() {
    var stored = localStorage.getItem('kd_theme');
    var system = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    var theme = stored || (system ? 'dark' : 'light');
    setTheme(theme);
    $$('[data-theme-toggle]').forEach(function (btn) { on(btn, 'click', function () { setTheme(document.documentElement.classList.contains('dark') ? 'light' : 'dark'); }); });
  }
  function setTheme(t) { document.documentElement.classList.toggle('dark', t === 'dark'); localStorage.setItem('kd_theme', t); }

  /* 2. Reveals */
  function initReveals() {
    var els = $$('[data-reveal]'); if (!els.length) return;
    document.documentElement.classList.add('js-reveal-ready');
    if (!('IntersectionObserver' in window)) { els.forEach(function (el) { el.classList.add('is-visible'); }); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('is-visible'); io.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });
    els.forEach(function (el) {
      var rect = el.getBoundingClientRect();
      if (rect.top < (window.innerHeight || 9999)) el.classList.add('is-visible');
      io.observe(el);
    });
    // Failsafe: after 1.2s, force visibility on anything still hidden
    setTimeout(function () { $$('[data-reveal]:not(.is-visible)').forEach(function (el) { el.classList.add('is-visible'); }); }, 1200);
  }

  /* 3. Countdown */
  function initCountdown() {
    var nodes = $$('[data-countdown]'); if (!nodes.length) return;
    var endIso = (nodes[0].getAttribute('data-end') || S.dropEndISO || '');
    var end = new Date(endIso).getTime();
    function tick() {
      var diff = Math.max(0, end - Date.now());
      var d = Math.floor(diff / 86400000); diff -= d * 86400000;
      var h = Math.floor(diff / 3600000); diff -= h * 3600000;
      var m = Math.floor(diff / 60000); diff -= m * 60000;
      var s = Math.floor(diff / 1000);
      $$('[data-cd-d]').forEach(function (n) { n.textContent = pad2(d); });
      $$('[data-cd-h]').forEach(function (n) { n.textContent = pad2(h); });
      $$('[data-cd-m]').forEach(function (n) { n.textContent = pad2(m); });
      $$('[data-cd-s]').forEach(function (n) { n.textContent = pad2(s); });
    }
    tick(); setInterval(tick, 1000);
  }

  /* 4. Cart drawer */
  function cartGetUrl() { return PREVIEW ? BASE + '/cart.js' : '/cart.js'; }
  function cartAddUrl() { return PREVIEW ? BASE + '/cart/add.js' : '/cart/add.js'; }
  function cartChangeUrl() { return PREVIEW ? BASE + '/cart/change.js' : '/cart/change.js'; }
  function cartFetch(url, opts) {
    return fetch(url, Object.assign({ headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' } }, opts || {})).then(function (r) {
      if (!r.ok) throw new Error('cart_error'); return r.json();
    });
  }

  function initCart() {
    $$('[data-open-cart]').forEach(function (b) { on(b, 'click', function (e) { e.preventDefault(); openCartSheet(); }); });
    $$('[data-close-cart]').forEach(function (b) { on(b, 'click', closeCartSheet); });
    var overlay = $('#kd-cart-overlay'); on(overlay, 'click', closeCartSheet);
    refreshCart().catch(function () {});
  }
  function openCartSheet() {
    var sheet = $('#kd-cart-sheet'), overlay = $('#kd-cart-overlay');
    if (!sheet) return;
    overlay && overlay.classList.add('is-open');
    sheet.classList.add('is-open');
    document.body.classList.add('is-locked');
    refreshCart();
  }
  function closeCartSheet() {
    var sheet = $('#kd-cart-sheet'), overlay = $('#kd-cart-overlay');
    overlay && overlay.classList.remove('is-open');
    sheet && sheet.classList.remove('is-open');
    document.body.classList.remove('is-locked');
  }
  function renderCart(cart) {
    var items = cart.items || [];
    var body = $('#kd-cart-body'), foot = $('#kd-cart-foot');
    var count = (cart.item_count != null) ? cart.item_count : items.reduce(function (a, i) { return a + i.quantity; }, 0);
    $$('[data-cart-count]').forEach(function (n) { n.textContent = count; });
    if (!body || !foot) return;
    if (items.length === 0) {
      body.innerHTML = '<div class="kd-sheet-empty"><div class="kd-sheet-empty-h">Empty shelf.</div><div class="kd-sheet-empty-p">Nothing’s here yet.</div><a href="/collections/all" class="kd-btn kd-btn-primary kd-btn-mono" style="margin-top:24px">Go to shop</a></div>';
      foot.innerHTML = '';
      return;
    }
    var sub = items.reduce(function (a, i) { return a + (PREVIEW ? i.line_price : i.line_price / 100); }, 0);
    var threshold = Number(S.freeShipThreshold || 75);
    var ship = sub >= threshold ? 0 : 6;
    var total = sub + ship;
    body.innerHTML = items.map(function (i) {
      var p = PREVIEW ? i.price : (i.price / 100);
      var lp = PREVIEW ? i.line_price : (i.line_price / 100);
      var img = i.image || (i.featured_image && i.featured_image.url) || '';
      return '<div class="kd-cart-line" data-key="' + (i.key || i.id) + '">' +
        '<a class="kd-cart-thumb" href="' + (i.url || '#') + '"><img src="' + img + '" alt=""></a>' +
        '<div class="kd-cart-line-body">' +
          '<div class="kd-cart-line-row">' +
            '<a class="kd-cart-line-name" href="' + (i.url || '#') + '">' + (i.product_title || i.title || '') + '</a>' +
            '<span class="kd-cart-line-price">' + money(lp) + '</span>' +
          '</div>' +
          '<div style="display:flex;gap:12px;align-items:center;margin-top:10px">' +
            '<div class="kd-qty"><button data-line-dec aria-label="Decrease">−</button><span class="kd-qty-val">' + i.quantity + '</span><button data-line-inc aria-label="Increase">+</button></div>' +
            '<button class="kd-cart-remove" data-line-rm>Remove</button>' +
          '</div>' +
        '</div>' +
      '</div>';
    }).join('');
    var rem = Math.max(0, threshold - sub);
    foot.innerHTML =
      '<div class="kd-sheet-row"><span class="lbl">Subtotal</span><span class="val kd-mono">' + money(sub) + '</span></div>' +
      '<div class="kd-sheet-row"><span class="lbl">Shipping</span><span class="val kd-mono">' + (ship === 0 ? 'Free' : money(ship)) + '</span></div>' +
      (rem > 0 ? '<div class="kd-mono" style="font-size:10.5px;color:var(--fg-muted);text-align:right;margin-top:-2px">' + money(rem) + ' to free shipping</div>' : '') +
      '<div class="kd-sheet-row is-total"><span class="lbl">Total</span><span class="val">' + money(total) + '</span></div>' +
      '<div class="kd-mono" style="font-size:10.5px;color:var(--fg-muted);margin-top:6px">Tax calculated at checkout</div>' +
      '<div class="kd-sheet-actions"><a class="kd-btn kd-btn-outline kd-btn-mono" href="/cart">View cart</a><a class="kd-btn kd-btn-primary kd-btn-mono" href="/checkout">Checkout</a></div>';
    $$('[data-line-dec]', body).forEach(function (b) { on(b, 'click', function (e) { lineQty(e, -1); }); });
    $$('[data-line-inc]', body).forEach(function (b) { on(b, 'click', function (e) { lineQty(e, +1); }); });
    $$('[data-line-rm]', body).forEach(function (b) { on(b, 'click', function (e) { lineQty(e, 0, true); }); });
  }
  function lineQty(ev, delta, remove) {
    var row = ev.target.closest('[data-key]'); if (!row) return;
    var key = row.getAttribute('data-key');
    var current = parseInt(row.querySelector('.kd-qty-val').textContent, 10) || 1;
    var next = remove ? 0 : Math.max(0, current + delta);
    cartFetch(cartChangeUrl(), { method: 'POST', body: JSON.stringify({ id: key, quantity: next }) }).then(renderCart).catch(function () {});
  }
  function refreshCart() { return cartFetch(cartGetUrl()).then(renderCart); }
  window.KNACK = window.KNACK || {}; window.KNACK.refreshCart = refreshCart;

  /* 5. Quick add (product cards) */
  function initQuickAdd() {
    document.addEventListener('click', function (e) {
      var btn = e.target.closest('[data-quick-add]'); if (!btn) return;
      e.preventDefault(); e.stopPropagation();
      var id = btn.getAttribute('data-quick-add');
      btn.disabled = true;
      cartFetch(cartAddUrl(), { method: 'POST', body: JSON.stringify({ id: id, quantity: 1 }) }).then(function (cart) {
        renderCart(cart); openCartSheet();
      }).catch(function () {}).then(function () { btn.disabled = false; });
    });
  }

  /* 6. Newsletter modal — first homepage visit */
  function initNewsletter() {
    var modal = $('#kd-newsletter-modal'); if (!modal) return;
    var isHome = (location.pathname === '/' || /\/(api\/preview\/index)(\?|$)/.test(location.pathname + location.search));
    var seen = localStorage.getItem('kd_newsletter_seen');
    if (isHome && !seen) setTimeout(function () { modal.classList.add('is-open'); }, 1500);
    function dismiss() { localStorage.setItem('kd_newsletter_seen', '1'); modal.classList.remove('is-open'); }
    $$('[data-nm-close], [data-nm-skip]', modal).forEach(function (b) { on(b, 'click', dismiss); });
    on(modal, 'click', function (e) { if (e.target === modal) dismiss(); });
    var picked = '';
    $$('[data-nm-cat]', modal).forEach(function (btn) {
      on(btn, 'click', function () {
        $$('[data-nm-cat]', modal).forEach(function (b) { b.classList.remove('is-active'); });
        btn.classList.add('is-active');
        picked = btn.getAttribute('data-nm-cat');
        var step1 = $('[data-nm-step="1"]', modal);
        var step2 = $('[data-nm-step="2"]', modal);
        if (step1) step1.style.display = 'none';
        if (step2) { step2.style.display = ''; var tag = $('[data-nm-picked]', step2); if (tag) tag.textContent = picked; }
      });
    });
    var form = $('[data-nm-form]', modal);
    on(form, 'submit', function (e) {
      e.preventDefault();
      var input = form.querySelector('input[type=email]'); if (!input.value) return;
      var step2 = $('[data-nm-step="2"]', modal);
      var step3 = $('[data-nm-step="3"]', modal);
      if (step2) step2.style.display = 'none';
      if (step3) step3.style.display = '';
      localStorage.setItem('kd_newsletter_seen', '1');
      setTimeout(dismiss, 1400);
    });
  }

  /* 7. PDP */
  function initPDP() {
    var form = $('[data-product-form]'); if (!form) return;
    var main = $('[data-pdp-main]');
    var counter = $('[data-pdp-counter]');
    var thumbs = $$('[data-pdp-thumb]');
    var images = thumbs.map(function (t) { return t.getAttribute('data-img'); });
    if (images.length === 0 && main) images = [main.getAttribute('src')];
    var idx = 0;
    function setImg(i) {
      if (!images.length) return;
      idx = ((i % images.length) + images.length) % images.length;
      if (main) main.src = images[idx];
      thumbs.forEach(function (t, j) { t.classList.toggle('is-active', j === idx); });
      if (counter) counter.textContent = (idx + 1) + ' / ' + images.length;
    }
    thumbs.forEach(function (t, i) { on(t, 'click', function (e) { e.preventDefault(); setImg(i); }); });
    on($('[data-pdp-prev]'), 'click', function (e) { e.preventDefault(); setImg(idx - 1); });
    on($('[data-pdp-next]'), 'click', function (e) { e.preventDefault(); setImg(idx + 1); });

    var qInput = $('[data-qty-input]', form);
    var qVal = $('[data-qty-val]', form);
    function setQty(n) { var v = Math.max(1, Math.min(99, n|0)); if (qInput) qInput.value = v; if (qVal) qVal.textContent = v; updatePriceLabel(v); }
    on($('[data-qty-dec]', form), 'click', function (e) { e.preventDefault(); setQty((parseInt(qInput && qInput.value || '1', 10)) - 1); });
    on($('[data-qty-inc]', form), 'click', function (e) { e.preventDefault(); setQty((parseInt(qInput && qInput.value || '1', 10)) + 1); });
    var unit = parseFloat(form.getAttribute('data-unit-price') || '0');
    function updatePriceLabel(q) { var btn = form.querySelector('[data-add-to-cart]'); if (!btn) return; var label = btn.getAttribute('data-label-base') || 'Add to cart'; btn.textContent = label + ' — ' + money(unit * q); }
    updatePriceLabel(parseInt(qInput && qInput.value || '1', 10));

    on(form, 'submit', function (e) {
      e.preventDefault();
      var id = form.querySelector('[name=id]').value;
      var qty = parseInt(qInput && qInput.value || '1', 10);
      var btn = form.querySelector('[data-add-to-cart]'); btn.disabled = true;
      cartFetch(cartAddUrl(), { method: 'POST', body: JSON.stringify({ id: id, quantity: qty }) }).then(function (cart) {
        renderCart(cart); openCartSheet();
      }).catch(function () {}).then(function () { btn.disabled = false; });
    });
  }

  /* 8. Collection filters (chips already navigate via links, but search/sort are JS-enhanced) */
  function initCollection() {
    var search = $('[data-coll-search]');
    var sort = $('[data-coll-sort]');
    var grid = $('[data-coll-grid]');
    if (!grid) return;
    var cards = $$('[data-card]', grid).map(function (el) { return { el: el, name: el.getAttribute('data-name').toLowerCase(), price: parseFloat(el.getAttribute('data-price') || '0'), date: parseInt(el.getAttribute('data-date') || '0', 10) }; });
    function apply() {
      var q = (search && search.value || '').toLowerCase().trim();
      var s = (sort && sort.value) || 'newest';
      cards.forEach(function (c) { c.el.style.display = (q && c.name.indexOf(q) === -1) ? 'none' : ''; });
      var visible = cards.filter(function (c) { return c.el.style.display !== 'none'; });
      visible.sort(function (a, b) {
        if (s === 'price_asc') return a.price - b.price;
        if (s === 'price_desc') return b.price - a.price;
        if (s === 'name_asc') return a.name.localeCompare(b.name);
        return b.date - a.date;
      });
      visible.forEach(function (c) { grid.appendChild(c.el); });
      var count = $('[data-coll-count]'); if (count) count.textContent = visible.length;
      var empty = $('[data-coll-empty]'); if (empty) empty.style.display = visible.length === 0 ? '' : 'none';
    }
    on(search, 'input', apply);
    on(sort, 'change', apply);
    apply();
  }

  /* Boot */
  function boot() { initTheme(); initReveals(); initCountdown(); initCart(); initQuickAdd(); initNewsletter(); initPDP(); initCollection(); }
  if (document.readyState !== 'loading') boot(); else document.addEventListener('DOMContentLoaded', boot);
})();
