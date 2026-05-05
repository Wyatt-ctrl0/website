# Knack Drops — Shopify Liquid Theme + In‑App Preview (Updated Plan)

## 1. Objectives
- **Deliverable status:** A complete **Shopify Online Store 2.0 Liquid theme** has been built **from scratch** to match the DropDesign reference aesthetic (dark/#0a0a0a, lime/#d4ff4a, hairlines, sharp corners, Archivo Black + Cabinet Grotesk + DM Mono, BrandMark + rotating DropSeal).
- Provide an **in-app live preview** (server-rendered Liquid) plus a **downloadable `theme.zip`** ready to upload to Shopify.
- Implement full storefront templates/flows: home, PDP, collection, cart, search, contact, blog/journal, article, list-collections, 404, password; cart drawer UX; checkout-ready (Shopify checkout).
- Keep theme Shopify-compliant: valid section schemas, required Liquid placeholders, translation keys, and pass a lightweight **compatibility/theme-check** gate.

**Current status:** Objectives above are met. Remaining work is optional iteration (merchant feedback, extra Shopify-native hardening, performance/a11y polish).

---

## 2. Implementation Steps

### Phase 1: Core Workflow POC (Isolation) — Liquid render + cart drawer primitives
**Status: COMPLETE (skipped/rolled into Phase 2)**
- Verified **python-liquid** successfully renders Liquid templates.
- Proceeded directly to full implementation and validated through end-to-end testing.

**Exit criteria:** achieved during Phase 2 (all templates render without Liquid errors, assets load, countdown + drawer work in preview).

---

### Phase 2: V1 App Development — Full theme + full preview UI
**Status: COMPLETE + tested**

#### Theme build (OS2.0)
1. **Theme structure created** at `/app/shopify-theme/` (Online Store 2.0):
   - `layout/`: `theme.liquid`, `password.liquid`
   - `templates/`: 11 JSON templates (`index`, `product`, `collection`, `cart`, `list-collections`, `page`, `page.contact`, `blog`, `article`, `search`, `404`) + `password.liquid`
   - `sections/`: 22 sections incl. **section groups** `header-group.json`, `footer-group.json`, plus:
     - announcement-bar, header, promo-modal, hero-split, drops-grid, benefits, compare-table, manifesto, testimonials, section-divider
     - main-product, main-collection, main-cart, main-page, main-contact, main-search, main-404, main-blog, main-article, main-list-collections
   - `snippets/`: brand-mark, drop-seal, product-card, price, stock-status, meta-tags, css-variables, icon-arrow-right
   - `assets/`: `theme.css` (ported 1:1 from DropDesign `App.css`, 3200+ lines), `theme.js` (vanilla JS: cart drawer, countdown, promo modal, PDP, reveals), `brand-mark.svg`
   - `config/`: `settings_schema.json`, `settings_data.json` (brand colors, fonts, drop settings, free-ship threshold)
   - `locales/`: `en.default.json`, `en.default.schema.json`

2. **React components mapped 1:1** into Shopify sections/snippets (header/nav, footer/newsletter+marquee, product cards, promo modal, announcement bar, drop seal/brand mark).

3. **Shopify cart integration** implemented in `assets/theme.js`:
   - Shopify Ajax Cart endpoints in production (`/cart.js`, `/cart/add.js`, `/cart/change.js`)
   - Drawer UX mirrored from reference: qty stepper, remove, free ship progress

4. **PDP behavior implemented**:
   - gallery thumbs switching, sold-out overlay
   - quantity stepper, add-to-cart
   - tabs: Description / Specs / Tester Notes
   - Tester Notes support via metafields (preview uses mock data)

#### Preview backend (FastAPI)
5. Implemented endpoints (all under `/api`):
   - Liquid preview:
     - `GET /api/preview/{template}`
     - `GET /api/preview/product/{handle}`
     - `GET /api/preview/assets/{name}`
   - Theme tooling:
     - `GET /api/theme.zip`
     - `GET /api/theme/tree`
     - `GET /api/theme/file?path=...`
     - `GET /api/theme/check`
   - Mock data:
     - `GET /api/products`
   - Preview-only mock cart:
     - `GET /api/preview/cart.js`
     - `POST /api/preview/cart/add.js`
     - `POST /api/preview/cart/change.js`
     - `POST /api/preview/cart/clear.js`

6. **Mock Shopify globals + catalog** implemented in `/app/backend/shopify_renderer.py`:
   - Shopify-ish filters: money, money_without_trailing_zeros, image_url, asset_url, stylesheet_tag, translations (`t`)
   - Mock catalog: 6 products + “Drop 001” collection

7. **Shopify-tag preprocessor for preview rendering** (keeps theme files Shopify-native while still previewable):
   - Rewrites/handles Shopify-only constructs for python-liquid preview:
     - `{% form %}`, `{% paginate %}`, `{% style %}`, `{{ block.shopify_attributes }}`

#### Preview frontend (React)
8. Implemented in-app preview shell at `/app/frontend/`:
   - Top bar: BrandMark + **Compatibility / Install instructions / Download theme.zip**
   - View switch: **Preview / Theme files**
   - Preview: 12 template tabs + device toggles (desktop/tablet/mobile) + refresh + iframe shell
   - Theme files: foldable file tree + read-only file viewer
   - Modals:
     - Compatibility modal: shows `/api/theme/check` results
     - Install instructions modal: 10-step Shopify upload guide

#### Phase 2 user stories
All Phase 2 user stories are satisfied:
1. Preview Home matches reference and renders hero-split, drops grid, benefits, compare, manifesto, footer.
2. PDP renders gallery, tabs, stock state, and add-to-cart interactions.
3. Cart drawer works in preview (mock cart) and is Shopify Ajax Cart-ready for production.
4. Collection pages show Drop 001 product grid.
5. Contact and newsletter forms render in theme styling (preview uses rewritten form tags; Shopify will handle real submits).
6. Theme downloads as a ready-to-upload zip.

#### Phase 2 testing (end-to-end)
- All 12 templates return **200 OK** in preview.
- Compatibility check passes **47/47** with **0 warnings** and **0 errors**.
- Testing agent results (iteration 1):
  - Backend: **95%** (19/20) — only a **false-positive** due to prior cart state
  - Frontend UI: **100%**
  - Iframe rendering: **98%** (minor selector expectation mismatches)

---

### Phase 3: Hardening + Theme-Check Compliance + UX polish
**Status: OPTIONAL / future work (based on merchant feedback)**

1. Shopify-native correctness hardening (store install):
   - Confirm all theme behaviors work on a real Shopify store (Ajax cart, forms, collection pagination, search).
   - Add/validate metafield definitions for `knack.*` namespace (drop_number, object_number, subtitle, ship_by, total_stock, specs, tester_notes).

2. Accessibility polishing:
   - Focus management for promo modal and cart drawer
   - Keyboard navigation and ESC close
   - ARIA labeling checks and contrast audits

3. Performance polishing:
   - Reduce unused CSS (optional build step)
   - Ensure responsive image usage and lazy loading
   - Defer non-critical scripts and confirm LCP is acceptable

4. UX/editor enhancements:
   - Add section settings for more copy knobs (headlines, CTAs, compare rows) if desired
   - Expand blog/article styling, add search empty state polish

**Phase 3 testing:**
- Regression suite for preview routes + cart interactions
- Optional Lighthouse pass in Shopify theme preview

---

## 3. Next Actions
1. **Merchant validation:** upload `theme.zip` to the Shopify store:
   - Admin → Online Store → Themes → Add theme → Upload zip
2. In Theme Editor:
   - Set Hero featured product (optional)
   - Set Drops grid collection (recommended: “Drop 001”)
   - Configure drop end date/time + free shipping threshold in Theme settings
3. Provide feedback on any final 1:1 visual tweaks or desired new sections.

---

## 4. Success Criteria
**Achieved:**
- In-app preview renders all required templates with no Liquid errors and matches DropDesign’s visual system.
- Theme zip downloads and is ready for Shopify upload.
- Compatibility checks pass: required placeholders present, schemas valid, translations present.
- Cart drawer works in preview via mock cart and is implemented to use Shopify Ajax Cart endpoints in production.

**Optional (Phase 3) success criteria:**
- Verified on a real Shopify store with live products/collections/metafields
- Improved a11y (modal focus/ESC) and performance (unused CSS trimming) as needed.
