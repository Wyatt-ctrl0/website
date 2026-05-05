# NoShopify → **KnackDrops** — Shopify Liquid Theme + In‑App Preview (Updated Plan)

## 1. Objectives
- **Deliverable:** A complete **Shopify Online Store 2.0 (OS2.0) Liquid theme** implementing the **NoShopify** design language:
  - **Editorial / earthy palette**, high-contrast UI
  - **Light mode DEFAULT** with **dark mode toggle** (persisted)
  - Bold type system + minimal UI chrome
  - Home page “drop” vibe + category discovery + featured/latest products
- Provide an **in-app live preview** (server-rendered Liquid via FastAPI + python-liquid) and a **downloadable `theme.zip`** ready for Shopify upload.
- **Strict Shopify compliance:** valid section schemas, required theme placeholders, translations, and compatibility checks.
- **Animation safety requirement (critical):** homepage products must be **visible on first paint**; animations must be progressive enhancement only (no JS-gated visibility).

**Current status (pivot acknowledged):**
- Previous “DropDesign/Knack Drops” plan is **obsolete**. Theme files were wiped and replaced with a **new foundation** aligned to **NoShopify**.
- Foundation theme build is **partially complete**; remaining templates/sections + backend mock catalog updates + testing are still required.

---

## 2. Implementation Steps

### Phase 1: Core Workflow POC (Isolation) — Liquid render compatibility for NoShopify constructs
**Status: COMPLETE (carried over / already available)**
- FastAPI preview server + python-liquid render pipeline exists.
- Shopify-tag preprocessor exists (historically handled `{% form %}`, `{% paginate %}`, `{% style %}`, `{{ block.shopify_attributes }}`) and must be re-validated against new customer templates.

**Exit criteria:**
- NoShopify theme templates can render in preview without 500s due to unsupported Shopify tags.

---

### Phase 2: V1 Theme Development — NoShopify storefront build (OS2.0)
**Status: IN PROGRESS**

#### Theme build (OS2.0)
**Already completed in `/app/shopify-theme/`:**
1. **Foundation structure + core assets**
   - `assets/`: `theme.css`, `theme.js`, `brand-mark.svg`
   - `layout/`: `theme.liquid`, `password.liquid`
   - `config/`: `settings_schema.json`, `settings_data.json`
   - `locales/`: `en.default.json`, `en.default.schema.json`
2. **Sections (already created; current count: 19)**
   - `header.liquid`, `footer.liquid`, `hero-aurora.liquid`, `categories-grid.liquid`, `featured-products.liquid`, `latest-products.liquid`, `pull-quote.liquid`, `newsletter-modal.liquid`
   - Main sections: `main-product.liquid`, `main-collection.liquid`, `main-cart.liquid`, `main-search.liquid`, `main-page.liquid`, `main-contact.liquid`, `main-list-collections.liquid`, `main-login.liquid`, `main-404.liquid`
   - Section groups present: `header-group.json`, `footer-group.json` (already exist in `sections/`)
3. **Snippets (already created; current count: 10)**
   - `product-card.liquid`, `category-tile.liquid`, `css-variables.liquid`, `section-label.liquid`
   - Icons: `icon-arrow-right`, `icon-cart`, `icon-search`, `icon-user`, `icon-sun`, `icon-moon`
4. **Theme toggle wiring (partial verification):**
   - JS supports persisted theme toggle (`kd_theme`) and adds/removes `html.dark`
   - **Needs change:** ensure **light is default** (do not default to system-dark).

**Remaining work to complete the NoShopify theme build:**
5. **Templates (JSON) — generate all required `templates/*.json`**
   - `index.json`, `product.json`, `collection.json`, `cart.json`, `search.json`, `page.json`, `page.contact.json`, `list-collections.json`, `404.json`
   - Add any needed alternates based on preview tabs and expected routes.
6. **Customer templates (Liquid) — generate `templates/customers/*.liquid`**
   - In scope per user: `login`, `register`, `account`, `order`, `addresses`, `reset_password`
   - Ensure these use Shopify-native `{% form %}` tags (Shopify-compliant) while preview preprocessor rewrites them safely.
7. **Missing main sections (create as needed)**
   - Add sections that correspond to customer templates (e.g., `main-register`, `main-account`, `main-order`, `main-addresses`, `main-reset-password`) if not already present.
   - If blog/article are required for completeness, add `main-blog` and `main-article` + templates.
8. **Animation safety hardening (P0):**
   - Confirm product grids/cards are **visible by default** in CSS.
   - JS may add reveal classes/IntersectionObserver enhancements, but must never set `opacity:0`/`visibility:hidden` baseline that could block rendering.
9. **Light mode default (P0):**
   - Update `layout/theme.liquid` inline bootstrap script and/or `theme.js` logic to default to **light** when no stored preference exists.

**Exit criteria:**
- Theme directory is Shopify-valid OS2.0 and complete enough to render all primary storefront + customer flows.

---

### Phase 3: Preview Backend + Mock Store State — match NoShopify catalog + drop data
**Status: NOT STARTED (blocked by Phase 2 template completeness)**

1. **Update `/app/backend/shopify_renderer.py` mock state** to mirror NoShopify’s backend `seed_data.py`:
   - Categories (confirmed from seed): **Home Goods, Small Objects, Tech, Outdoor**
   - Products: **~28** products with slugs, names, prices, tags, stock, featured flags, and **Unsplash image URLs**
   - Drop metadata: include `DEFAULT_DROP` (DROP 001 title, hero image, caption, etc.)
2. **Shopify-tag preprocessor expansion (P0):**
   - Ensure preview rendering does not crash on Shopify-only tags used in customer pages:
     - `{% form 'customer_login' %}`, `{% form 'create_customer' %}`, `{% form 'recover_customer_password' %}`
     - address forms and account/order views
   - Ensure `{% paginate %}` is handled anywhere it appears (collections/search/account orders).

**Exit criteria:**
- Preview server can render all templates with realistic catalog/category data and no Liquid parsing/runtime errors.

---

### Phase 4: Testing + QA + Packaging
**Status: UPCOMING**

1. **Smoke test (backend) — curl all preview endpoints**
   - Verify all templates return **HTTP 200** and contain expected placeholders/content.
   - Specifically verify customer pages do not 500 due to `{% form %}`.
2. **End-to-end + visual fidelity testing — `testing_agent_v3`**
   - Validate navigation, collection filtering, PDP add-to-cart flows (mock cart), cart drawer/sheet behavior
   - Confirm theme toggle (light default; dark toggle works)
   - Confirm **animations do not prevent products from displaying initially**
3. **Theme tooling**
   - Confirm `/api/theme/download` (or `/api/theme.zip`) returns valid zip
   - Confirm theme tree viewer endpoints (`/api/theme/tree`, `/api/theme/file`) reflect new theme structure

**Exit criteria:**
- All preview tabs/pages render correctly, no regressions, and zip is upload-ready.

---

## 3. Next Actions
**Immediate (P0):**
1. Generate missing `templates/*.json` and `templates/customers/*.liquid`.
2. Add missing `main-*` sections for customer flows (register/account/order/addresses/reset_password).
3. Force **light mode default** (no system-dark fallback when unset).
4. Update `shopify_renderer.py` with NoShopify catalog and drop metadata (mirror `seed_data.py`).
5. Smoke test all routes with curl (200 OK, no Liquid errors).
6. Run `testing_agent_v3` and fix any fidelity/UX issues found.

---

## 4. Success Criteria
**Achieved (so far):**
- New NoShopify-aligned theme foundation exists: assets, layout, locales/config, core snippets, and major storefront sections.

**Required for completion:**
- All required OS2.0 templates exist and render.
- Customer flows implemented: **login/register/account/order/addresses/reset_password**.
- Mock preview store mirrors **NoShopify** catalog (4 categories, ~28 products) + `DEFAULT_DROP`.
- **Light mode default** with functional persistent dark toggle.
- **Animation safety:** products visible on initial paint; reveals are optional enhancement.
- All preview endpoints return **200 OK**; no python-liquid crashes on Shopify tags.
- Downloadable theme zip uploads to Shopify and preserves visual fidelity to NoShopify.
