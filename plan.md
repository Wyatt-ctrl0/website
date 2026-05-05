# Knack Drops — Shopify Liquid Theme + In‑App Preview (Plan)

## 1. Objectives
- Rebuild **DropDesign** as a **Shopify Online Store 2.0 Liquid theme** (from scratch) matching the reference aesthetic (dark/#0a0a0a, lime/#d4ff4a, hairlines, sharp corners, fonts, BrandMark + DropSeal).
- Provide an **in-app live preview** (rendered Liquid) + **downloadable theme zip** ready to upload to Shopify.
- Implement full storefront templates/flows: home, PDP, collection, cart, search, contact, blog/journal, article, 404, password; cart drawer UX; checkout-ready (Shopify checkout).
- Keep theme Shopify-compliant (valid schemas, required Liquid placeholders, translation keys) and pass a lightweight **theme-check** gate.

## 2. Implementation Steps

### Phase 1: Core Workflow POC (Isolation) — Liquid render + cart drawer primitives
**Core risk:** reliably rendering Shopify-like Liquid + OS2.0 JSON templates in this app for preview.

**Web research (best practices):** confirm python-liquid Shopify compatibility + required globals/filters and OS2.0 JSON template rendering approach.

**POC build (minimal):**
1. Create `/app/shopify-theme/` skeleton with:
   - `layout/theme.liquid` (includes `{{ content_for_header }}`, `{{ content_for_layout }}`)
   - `templates/index.json` (single section)
   - `sections/hero-split.liquid` (hardcoded mock settings + minimal schema)
   - `assets/theme.css` (tokens from App.css)
   - `assets/theme.js` (countdown timer + promo modal visibility + cart drawer open/close only)
2. Backend POC endpoint: `GET /api/preview/index` renders `layout/theme.liquid` + JSON template + section Liquid using **python-liquid** and mocked Shopify globals (`shop`, `routes`, `settings`, `request`, `localization`).
3. POC data: in-memory mock product + settings (no Mongo dependency).
4. Smoke tests (script or pytest):
   - render returns 200 + contains expected hero HTML classes (`hero-split`, `hero-big-title`)
   - `content_for_header` and `content_for_layout` present
   - JS/CSS assets served and referenced correctly

**Exit criteria (must pass before Phase 2):** preview renders index without Liquid errors; assets load; countdown updates in browser.

### Phase 2: V1 App Development — Full theme + full preview UI

**Theme build (OS2.0):**
1. Create full theme structure:
   - `layout/theme.liquid`, `layout/password.liquid`
   - `templates/*.json`: index, product, collection, cart, list-collections, page, page.contact, blog, article, search, 404
   - `sections/`: announcement-bar, header, promo-modal, hero-split, drops-grid, benefits, compare-table, manifesto, testimonials, section-divider, footer (newsletter + marquee), main-product, main-collection, main-cart, main-page, main-contact, main-blog, main-article, main-search, main-404
   - `snippets/`: brand-mark, drop-seal, product-card, price, stock-status, meta-tags, css-variables
   - `assets/`: `theme.css` (converted from App.css), `theme.js` (drawer, promo modal, countdown, tabs, gallery thumbs)
   - `config/settings_schema.json` (+ basic `settings_data.json`), `locales/en.default.json`
2. Map React components → Shopify sections/snippets 1:1 (Nav/Header, Footer, CartDrawer, ProductCard, PromoModal, AnnouncementBar, DropSeal/BrandMark).
3. Implement Shopify cart integration:
   - use Shopify Ajax Cart endpoints (`/cart/add.js`, `/cart/change.js`, `/cart.js`) in `theme.js`
   - cart drawer mirrors reference UX (qty stepper, remove, free ship progress).
4. Implement PDP behavior:
   - gallery thumbs switching, sold-out overlay, quantity stepper, tabs (Description/Specs/Tester Notes)
   - “Tester Notes” sourced from metafields or as a fallback static block (preview uses mock data).

**Preview backend (real):**
5. Add endpoints:
   - `GET /api/preview/{template}` (index/product/collection/cart/contact/search/blog/article/404/password)
   - `GET /api/theme.zip` (zip theme)
   - `GET /api/theme/tree` (list files)
   - `GET /api/theme/file?path=` (raw content)
6. Mock Shopify objects for preview:
   - seed 6 products + “Drop 001” collection (matching backend seed data in DropDesign)
   - minimal cart object + routes + settings + localization

**Preview frontend (React shell):**
7. Build preview UI:
   - iframe renderer with route tabs (Home/Product/Collection/Cart/Contact/Search/404)
   - responsive toggles (1440/820/375)
   - download zip button + install instructions modal
   - file tree + file viewer
   - compatibility panel (required files + placeholders present)

**Phase 2 user stories:**
1. As a merchant, I can preview **Home** with hero-split, drops grid, benefits, compare, manifesto, footer matching the reference.
2. As a merchant, I can preview a **PDP** with gallery, tabs, stock state, and add-to-cart interactions.
3. As a merchant, I can open the **cart drawer**, update qty/remove items, and see free-shipping progress.
4. As a merchant, I can preview **Collection** pages that show the Drop 001 grid with sort/filter scaffolding.
5. As a merchant, I can preview **Contact** and submit the form (preview shows success state; theme uses Shopify contact form).
6. As a merchant, I can download a **ready-to-upload theme.zip**.

**Phase 2 testing (end-to-end):**
- Render checks for every template route + no Liquid exceptions.
- Browser-based smoke: open modal, close modal, open cart drawer, add to cart, change qty.

### Phase 3: Hardening + Theme-Check Compliance + UX polish
1. Run theme-check style validation (or equivalent ruleset) and fix:
   - missing schemas, invalid settings, translation key usage, required placeholders
   - accessibility basics (alt text, button labels, focus traps for modal/drawer)
2. Performance pass:
   - reduce unused CSS, ensure critical CSS loads, defer non-critical JS
   - image responsive tags in snippets
3. Shopify-native correctness:
   - ensure forms use Shopify helpers (`form 'product'`, `form 'contact'`)
   - ensure cart works without preview mocks when uploaded to Shopify.

**Phase 3 user stories:**
1. As a merchant, I can run the compatibility panel and see a clear pass/fail with actionable messages.
2. As a shopper, I can navigate without layout shift and with consistent hairline borders across templates.
3. As a shopper, promo modal and cart drawer are keyboard accessible and don’t trap scrolling incorrectly.
4. As a merchant, I can customize key sections via Theme Editor settings (headlines, drop end date, featured collection).
5. As a merchant, all templates have sane empty states (no products, sold out, no search results).

**Phase 3 testing:**
- Regression suite for preview routes + cart interactions + settings changes.

## 3. Next Actions
1. Implement Phase 1 POC: minimal theme skeleton + `/api/preview/index` Liquid rendering with mocked globals.
2. Add Phase 1 smoke tests and fix Liquid/globals/filters until stable.
3. Once POC passes, generate full `/app/shopify-theme/` structure and start Phase 2 theme build (CSS + layout + sections/snippets).

## 4. Success Criteria
- In-app preview renders all required templates with no Liquid errors and matches DropDesign visual system (tokens/fonts/borders/components).
- Cart drawer works via Shopify Ajax Cart in real Shopify; preview simulates it sufficiently.
- Theme zip uploads to Shopify and loads without missing templates/sections.
- Compatibility checks pass: required placeholders present, schemas valid, translations used, and basic a11y/performance hygiene met.
