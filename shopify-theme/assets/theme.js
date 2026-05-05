/* ──────────────────────────────────────────────────────────────────────────────
   Knack Drops — Shopify theme JS
   Vanilla, zero-dependency. Works against Shopify's Ajax Cart API in production
   and against /api/preview/cart/* in the in-app preview (same endpoints).
   ─────────────────────────────────────────────────────────────────────────── */
(function () {
  'use strict';

  const KNACK = window.KNACK || {};
  const S = KNACK.settings || {};
  const PREVIEW = !!window.KNACK_PREVIEW;

  /* ──────────────── money formatter ──────────────── */
  function formatMoney(cents) {
    if (cents == null) return '';
    // Shopify uses cents for Ajax API. For preview we pass dollars already as numbers.
    const amount = PREVIEW ? Number(cents) : Number(cents) / 100;
    return '$' + amount.toFixed(2);
  }

  /* ──────────────── DOM helpers ──────────────── */
  const $  = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
  const on = (el, ev, fn, opts) => el && el.addEventListener(ev, fn, opts);

  /* ──────────────── 1. Announcement bar + Hero countdown ──────────────── */
  function pad(n) { return String(n).padStart(2, '0'); }
  function initCountdown() {
    const target = new Date(S.dropEndISO || '2026-05-14T23:59:59Z').getTime();
    const barEl = $('[data-anno-timer]');
    const heroEls = {
      d: $('[data-cd-days]'), h: $('[data-cd-hrs]'),
      m: $('[data-cd-min]'), s: $('[data-cd-sec]')
    };
    if (!barEl && !Object.values(heroEls).some(Boolean)) return;
    function tick() {
      const ms = Math.max(0, target - Date.now());
      const d = Math.floor(ms / 86400000);
      const h = Math.floor((ms % 86400000) / 3600000);
      const m = Math.floor((ms % 3600000) / 60000);
      const s = Math.floor((ms % 60000) / 1000);
      if (barEl) barEl.textContent = pad(d*24 + h) + ':' + pad(m) + ':' + pad(s);
      if (heroEls.d) heroEls.d.textContent = pad(d);
      if (heroEls.h) heroEls.h.textContent = pad(h);
      if (heroEls.m) heroEls.m.textContent = pad(m);
      if (heroEls.s) heroEls.s.textContent = pad(s);
    }
    tick();
    setInterval(tick, 1000);
  }

  /* ──────────────── 2. Promo Modal ──────────────── */
  function initPromoModal() {
    const modal = $('[data-promo-modal]');
    if (!modal) return;
    if (localStorage.getItem('knack_promo_seen')) { modal.remove(); return; }

    setTimeout(() => modal.classList.add('is-visible'), 1200);

    function dismiss() {
      localStorage.setItem('knack_promo_seen', '1');
      modal.classList.remove('is-visible');
      setTimeout(() => modal.remove(), 260);
    }

    $$('[data-promo-close], [data-promo-skip]', modal).forEach(b => on(b, 'click', dismiss));
    on(modal, 'click', (e) => { if (e.target === modal) dismiss(); });

    $$('[data-promo-cat]', modal).forEach(btn => {
      on(btn, 'click', () => {
        $$('[data-promo-cat]', modal).forEach(b => b.classList.remove('selected'));
        btn.classList.add('selected');
      });
    });

    const form = $('[data-promo-form]', modal);
    on(form, 'submit', async (e) => {
      e.preventDefault();
      const emailEl = $('input[type=email]', form);
      if (!emailEl || !emailEl.value) return;
      const success = $('[data-promo-success]', modal);
      const pre = $('[data-promo-pre]', modal);
      if (success && pre) { pre.style.display = 'none'; success.style.display = 'block'; }
      localStorage.setItem('knack_promo_seen', '1');
    });
  }

  /* ──────────────── 3. Cart Drawer ──────────────── */
  async function cartFetch(url, opts) {
    const base = PREVIEW ? (window.KNACK_PREVIEW_API || '') : '';
    const r = await fetch(base + url, Object.assign({ headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' }}, opts));
    if (!r.ok) throw new Error('cart_error');
    return r.json();
  }

  function openCartDrawer() {
    const root = $('#CartDrawerRoot');
    if (!root) return;
    root.setAttribute('aria-hidden', 'false');
    root.classList.add('is-open');
    document.body.classList.add('no-scroll');
    refreshCartDrawer();
  }
  function closeCartDrawer() {
    const root = $('#CartDrawerRoot');
    if (!root) return;
    root.classList.remove('is-open');
    root.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('no-scroll');
  }
  window.KNACK.openCartDrawer = openCartDrawer;
  window.KNACK.closeCartDrawer = closeCartDrawer;

  function renderCartDrawer(cart) {
    const threshold = Number(S.freeShipThreshold || 40);
    const total = PREVIEW ? (cart.total_price || 0) : ((cart.total_price || 0) / 100);
    const remaining = Math.max(0, threshold - total);
    const progress = Math.min(100, (total / threshold) * 100);
    const hasShip = total >= threshold;

    const items = (cart.items || []).map(i => {
      const lineTotal = PREVIEW ? (i.line_price || (i.price * i.quantity)) : (i.line_price / 100);
      const unit = PREVIEW ? i.price : (i.price / 100);
      const img = i.image || (i.featured_image && i.featured_image.url) || '';
      return `
        <div class="cart-item" data-line-key="${i.key || i.product_id}">
          <img src="${img}" alt="${i.title || i.name || ''}" class="cart-item-img" />
          <div>
            <div class="cart-item-name">${i.product_title || i.title || i.name || ''}</div>
            <div class="cart-item-price-sm">$${unit.toFixed(2)}</div>
            <div class="cart-item-qty-row">
              <button class="cart-item-qty-btn" data-qty-dec aria-label="Decrease">−</button>
              <span class="cart-item-qty-val">${i.quantity}</span>
              <button class="cart-item-qty-btn" data-qty-inc aria-label="Increase">+</button>
            </div>
            <button class="cart-item-remove" data-qty-rm>Remove</button>
          </div>
          <div class="cart-item-price">$${lineTotal.toFixed(2)}</div>
        </div>`;
    }).join('');

    const empty = `<div class="cart-empty">Your cart is empty.</div>`;

    const root = $('#CartDrawerRoot');
    root.innerHTML = `
      <div class="cart-overlay" data-cart-close></div>
      <aside class="cart-drawer" role="dialog" aria-label="Cart">
        <div class="cart-header">
          <span class="cart-title">Your Cart</span>
          <button class="cart-close" data-cart-close aria-label="Close cart">&times;</button>
        </div>
        <div class="free-ship-bar${hasShip ? ' done' : ''}">
          <span>${hasShip ? "✓ You've got free shipping" : `$${remaining.toFixed(2)} away from free shipping`}</span>
          <div class="free-ship-track"><div class="free-ship-fill" style="width:${progress}%"></div></div>
        </div>
        <div class="cart-items">${items || empty}</div>
        <div class="cart-footer">
          <div class="cart-total-row"><span>Total</span><span class="cart-total-val">$${total.toFixed(2)}</span></div>
          <a href="/checkout" class="cart-checkout-btn" data-cart-checkout>Checkout →</a>
          <button class="cart-continue-btn" data-cart-close>Continue shopping</button>
        </div>
      </aside>`;

    $$('[data-cart-close]', root).forEach(b => on(b, 'click', closeCartDrawer));
    $$('[data-qty-dec]', root).forEach(b => on(b, 'click', (e) => changeLineQty(e, -1)));
    $$('[data-qty-inc]', root).forEach(b => on(b, 'click', (e) => changeLineQty(e, +1)));
    $$('[data-qty-rm]', root).forEach(b => on(b, 'click', (e) => changeLineQty(e, 0, true)));
  }

  async function changeLineQty(ev, delta, remove) {
    const row = ev.target.closest('[data-line-key]');
    if (!row) return;
    const key = row.getAttribute('data-line-key');
    const qEl = $('.cart-item-qty-val', row);
    const current = parseInt(qEl.textContent, 10) || 1;
    const next = remove ? 0 : Math.max(0, current + delta);
    try {
      const cart = await cartFetch('/cart/change.js', { method: 'POST', body: JSON.stringify({ id: key, quantity: next }) });
      renderCartDrawer(cart);
      updateCartCount(cart);
    } catch { /* noop */ }
  }

  async function refreshCartDrawer() {
    try {
      const cart = await cartFetch('/cart.js', {});
      renderCartDrawer(cart);
      updateCartCount(cart);
    } catch { renderCartDrawer({ items: [], total_price: 0 }); }
  }

  function updateCartCount(cart) {
    const n = (cart.item_count != null) ? cart.item_count : (cart.items || []).reduce((a,i)=>a+i.quantity,0);
    $$('[data-cart-count]').forEach(el => el.textContent = n);
  }

  async function initCart() {
    $$('[data-open-cart]').forEach(b => on(b, 'click', (e) => { e.preventDefault(); openCartDrawer(); }));
    try { const cart = await cartFetch('/cart.js', {}); updateCartCount(cart); } catch {}
  }

  /* ──────────────── 4. PDP: gallery + tabs + qty + add to cart ──────────────── */
  function initProduct() {
    const form = $('[data-product-form]');
    if (!form) return;

    // Gallery thumbs
    const mainImg = $('[data-main-image]');
    $$('[data-gallery-thumb]').forEach(thumb => {
      on(thumb, 'click', () => {
        const src = thumb.getAttribute('data-src');
        if (mainImg && src) mainImg.src = src;
        $$('[data-gallery-thumb]').forEach(t => t.classList.remove('active'));
        thumb.classList.add('active');
      });
    });

    // Tabs
    $$('[data-tab]').forEach(btn => {
      on(btn, 'click', () => {
        const key = btn.getAttribute('data-tab');
        $$('[data-tab]').forEach(b => b.classList.toggle('active', b === btn));
        $$('[data-tab-panel]').forEach(p => p.hidden = p.getAttribute('data-tab-panel') !== key);
      });
    });

    // Qty stepper
    const qtyInput = $('[data-qty-input]', form);
    const qtyVal = $('[data-qty-val]', form);
    function setQty(n) {
      const v = Math.max(1, Math.min(99, n|0));
      if (qtyInput) qtyInput.value = v;
      if (qtyVal) qtyVal.textContent = v;
    }
    on($('[data-qty-dec]', form), 'click', (e) => { e.preventDefault(); setQty((parseInt(qtyInput?.value||'1',10))-1); });
    on($('[data-qty-inc]', form), 'click', (e) => { e.preventDefault(); setQty((parseInt(qtyInput?.value||'1',10))+1); });

    // Add to cart — use Shopify Ajax for real store; preview routes /cart/add.js to mock
    on(form, 'submit', async (e) => {
      e.preventDefault();
      const id = form.querySelector('[name=id]').value;
      const qty = parseInt(qtyInput?.value||'1', 10);
      const btn = form.querySelector('[data-add-to-cart]');
      const label = btn.textContent;
      btn.disabled = true;
      try {
        await cartFetch('/cart/add.js', { method: 'POST', body: JSON.stringify({ id, quantity: qty }) });
        btn.textContent = '✓ Added to cart';
        openCartDrawer();
        setTimeout(() => { btn.textContent = label; btn.disabled = false; }, 2000);
      } catch { btn.textContent = 'Try again'; btn.disabled = false; }
    });
  }

  /* ──────────────── 5. Scroll reveal + observer ──────────────── */
  function initReveals() {
    const els = $$('[data-reveal]');
    document.documentElement.classList.add('js-reveal-ready');
    if (!els.length || !('IntersectionObserver' in window)) {
      els.forEach(el => el.classList.add('is-visible'));
      return;
    }
    const io = new IntersectionObserver((entries) => {
      entries.forEach(en => {
        if (en.isIntersecting) {
          en.target.classList.add('is-visible');
          io.unobserve(en.target);
        }
      });
    }, { rootMargin: '0px 0px -10% 0px', threshold: 0.05 });
    els.forEach(el => io.observe(el));
  }

  /* ──────────────── 6. Drop Seal rotation is pure CSS. Noop. ──────────────── */

  /* ──────────────── 7. Newsletter + Contact inline forms (preview & Shopify) ──────────────── */
  function initForms() {
    $$('[data-newsletter-form]').forEach(form => {
      on(form, 'submit', (e) => {
        if (PREVIEW) {
          e.preventDefault();
          form.querySelector('[data-newsletter-btn]').textContent = 'JOINED';
          form.querySelector('[data-newsletter-input]').value = '';
        }
      });
    });
  }

  /* ──────────────── Boot ──────────────── */
  function boot() {
    initCountdown();
    initPromoModal();
    initCart();
    initProduct();
    initReveals();
    initForms();
  }
  if (document.readyState !== 'loading') boot();
  else document.addEventListener('DOMContentLoaded', boot);
})();
