"""
Shopify-compatible Liquid renderer for in-app theme preview.

Provides:
  - ShopifyRenderer: wraps python-liquid with a mock filesystem-backed loader
    and Shopify-specific filters/globals so we can render the Knack Drops theme
    server-side for the preview UI.
  - render_template(template_name) -> HTML string

The renderer mocks Shopify's data model just enough for the theme to render
correctly: shop, settings, request, routes, cart, product, collection, page,
blog, article, search, paginate, etc.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from liquid import Environment, FileSystemLoader, Mode, Undefined
from liquid.exceptions import LiquidError
from liquid.filter import string_filter, with_environment


# ─── Theme location ─────────────────────────────────────────────────────────────
THEME_DIR = Path(os.environ.get("THEME_DIR", "/app/shopify-theme"))


# ─── Shopify-specific Liquid filters ────────────────────────────────────────────
def f_money(amount: Any, fmt: str = "${{ amount }}") -> str:
    try:
        v = float(amount)
    except Exception:
        return str(amount)
    # Shopify product prices in JSON are floats already in this preview; in real
    # Shopify they're cents. Either way we render as "$XX.XX".
    return f"${v:.2f}"


def f_money_without_currency(amount: Any) -> str:
    try:
        return f"{float(amount):.2f}"
    except Exception:
        return str(amount)


def f_money_without_trailing_zeros(amount: Any) -> str:
    try:
        v = float(amount)
    except Exception:
        return str(amount)
    if v == int(v):
        return f"${int(v)}"
    return f"${v:.2f}".rstrip("0").rstrip(".")


def f_money_with_currency(amount: Any) -> str:
    return f"{f_money(amount)} USD"


@string_filter
def f_handle(s: str) -> str:
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def f_handleize(s: Any) -> str:
    return f_handle(str(s or ""))


def f_asset_url(name: Any) -> str:
    return f"/api/preview/assets/{name}"


def f_global_asset_url(name: Any) -> str:
    return f"/api/preview/assets/{name}"


def f_image_url(image: Any, *args, **kwargs) -> str:
    width = kwargs.get("width") or (args[0] if args else None)
    if isinstance(image, dict):
        url = image.get("src") or image.get("url") or ""
    elif isinstance(image, str):
        url = image
    else:
        url = str(image or "")
    if width and url and "unsplash.com" in url:
        # rewrite query
        url = re.sub(r"w=\d+", f"w={width}", url) if "w=" in url else (url + (("&" if "?" in url else "?") + f"w={width}"))
    return url


def f_img_url(image: Any, size: str = "master") -> str:
    return f_image_url(image)


def f_image_tag(image: Any, *args, **kwargs) -> str:
    src = f_image_url(image, **kwargs)
    alt = kwargs.get("alt", "")
    return f'<img src="{src}" alt="{alt}" loading="lazy">'


def f_stylesheet_tag(url: Any) -> str:
    return f'<link rel="stylesheet" href="{url}">'


def f_script_tag(url: Any) -> str:
    return f'<script src="{url}"></script>'


def f_javascript_tag(url: Any) -> str:
    return f'<script src="{url}"></script>'


def f_link_to(label: Any, url: Any, attributes: Any = None) -> str:
    attrs = ""
    if attributes:
        attrs = " " + str(attributes)
    return f'<a href="{url}"{attrs}>{label}</a>'


def f_url_for_type(typ: Any) -> str:
    return f"/collections/all"


def f_default_errors(errors: Any) -> str:
    if not errors:
        return ""
    if isinstance(errors, list):
        return "<ul class='errors'>" + "".join(f"<li>{e}</li>" for e in errors) + "</ul>"
    return f"<p>{errors}</p>"


def f_within(url: Any, collection: Any) -> str:
    return str(url or "")


def f_translate(key: Any, **kwargs) -> str:
    """Resolve translation key against locales/en.default.json."""
    parts = str(key).split(".")
    cur = LOCALES
    for p in parts:
        if isinstance(cur, dict) and p in cur:
            cur = cur[p]
        else:
            return str(key)
    if isinstance(cur, str):
        # Replace {{ var }} placeholders
        def sub(m):
            name = m.group(1).strip()
            return str(kwargs.get(name, ""))
        return re.sub(r"\{\{\s*(\w+)\s*\}\}", sub, cur)
    return str(cur)


@with_environment
def f_json_filter(left: Any, *, environment) -> str:  # type: ignore
    try:
        return json.dumps(left)
    except Exception:
        return json.dumps(str(left))


# Load locales once at import time
_LOCALES_PATH = THEME_DIR / "locales" / "en.default.json"
LOCALES: Dict[str, Any] = {}
if _LOCALES_PATH.exists():
    LOCALES = json.loads(_LOCALES_PATH.read_text())


# ─── Section / section group rendering helpers ──────────────────────────────────
def _load_section_schema(section_type: str) -> Dict[str, Any]:
    path = THEME_DIR / "sections" / f"{section_type}.liquid"
    if not path.exists():
        return {}
    src = path.read_text()
    m = re.search(r"\{%\s*schema\s*%\}(.*?)\{%\s*endschema\s*%\}", src, re.DOTALL)
    if not m:
        return {}
    try:
        return json.loads(m.group(1))
    except Exception:
        return {}


def _strip_schema(src: str) -> str:
    return re.sub(r"\{%\s*schema\s*%\}.*?\{%\s*endschema\s*%\}", "", src, flags=re.DOTALL)


# ─── Shopify-tag preprocessor ───────────────────────────────────────────────────
# python-liquid doesn't know about Shopify-specific tags like {% form %}, {% paginate %},
# {% sections %}, {% style %}. We rewrite them to plain Liquid/HTML before rendering so
# the same .liquid files work both in our preview AND on real Shopify (which uses
# the actual Shopify Liquid implementation).
_FORM_RE = re.compile(r"\{%\s*form\s+(.*?)\s*%\}", re.DOTALL)
_ENDFORM_RE = re.compile(r"\{%\s*endform\s*%\}")
_PAGINATE_RE = re.compile(r"\{%\s*paginate\s+([^%]+?)\s*%\}", re.DOTALL)
_ENDPAGINATE_RE = re.compile(r"\{%\s*endpaginate\s*%\}")
_STYLE_RE = re.compile(r"\{%\s*style\s*%\}")
_ENDSTYLE_RE = re.compile(r"\{%\s*endstyle\s*%\}")
_SHOPIFY_ATTRS_RE = re.compile(r"\{\{\s*\w+\.shopify_attributes\s*\}\}")


def _form_tag_replace(m: re.Match) -> str:
    """Convert {% form 'product', product, key: value %} to <form action="..." method="post">."""
    args_str = m.group(1)
    # First arg is the form type, rest are positional/kwargs
    form_type = "default"
    extra_attrs: List[str] = []
    parts = [p.strip() for p in re.split(r",", args_str)]
    if parts:
        first = parts[0].strip().strip("'\"")
        form_type = first
    for part in parts[1:]:
        if ":" in part:
            k, v = part.split(":", 1)
            k = k.strip().replace("-", "_")
            v = v.strip().strip("'\"")
            if v in ("true", "True"):
                extra_attrs.append(f'{k.replace("_","-")}')
            else:
                extra_attrs.append(f'{k.replace("_","-")}="{v}"')
    actions = {
        "product": "/cart/add",
        "cart": "/cart",
        "contact": "/contact#contact_form",
        "customer": "/contact#customer_form",
        "newsletter": "/contact",
        "storefront_password": "/password",
        "customer_login": "/account/login",
        "create_customer": "/account",
        "recover_customer_password": "/account/recover",
        "reset_customer_password": "/account/reset",
        "customer_address": "/account/addresses",
        "activate_customer_password": "/account/activate",
        "guest_login": "/account/login",
    }
    action = actions.get(form_type, "#")
    attrs = " ".join(extra_attrs)
    return f'<form action="{action}" method="post" data-form-type="{form_type}" {attrs}>'


def _paginate_tag_replace(m: re.Match) -> str:
    expr = m.group(1).strip()
    # capture the iterable & limit if any
    # `cart.items by 24` -> set paginate.pages=1
    return (
        "{% assign paginate = 0 %}"
        "{% capture _ %}\n"  # discard
    )


def _shopify_preprocess(src: str) -> str:
    src = _FORM_RE.sub(_form_tag_replace, src)
    src = _ENDFORM_RE.sub("</form>", src)
    # Paginate: just emit inner content without pagination wrapper
    src = _PAGINATE_RE.sub("", src)
    src = _ENDPAGINATE_RE.sub("", src)
    # style/endstyle wrappers — emit as plain CSS injection
    src = _STYLE_RE.sub("<style>", src)
    src = _ENDSTYLE_RE.sub("</style>", src)
    # shopify_attributes -> empty
    src = _SHOPIFY_ATTRS_RE.sub("", src)
    return src


def _settings_for_section(section_type: str, instance_settings: Dict[str, Any]) -> Dict[str, Any]:
    """Merge section default settings (from schema) with instance overrides."""
    schema = _load_section_schema(section_type)
    settings: Dict[str, Any] = {}
    for s in schema.get("settings", []):
        if "id" in s and "default" in s:
            settings[s["id"]] = s["default"]
    settings.update(instance_settings or {})
    return settings


def _blocks_for_section(section_type: str, instance: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build list of block dicts (preserving order) using instance overrides or schema presets."""
    schema = _load_section_schema(section_type)
    blocks_schemas = {b["type"]: b for b in schema.get("blocks", [])}
    blocks_instance = instance.get("blocks", {}) or {}
    block_order = instance.get("block_order") or list(blocks_instance.keys())

    # If no instance blocks but section has a preset with blocks, use preset
    if not blocks_instance and schema.get("presets"):
        for preset in schema["presets"]:
            if preset.get("blocks"):
                preset_blocks = preset["blocks"]
                # preset blocks are a list (no ids)
                if isinstance(preset_blocks, list):
                    return [
                        {
                            "type": pb["type"],
                            "settings": _merge_block_defaults(blocks_schemas.get(pb["type"], {}), pb.get("settings", {})),
                            "id": f"preset-{i}",
                            "shopify_attributes": "",
                        }
                        for i, pb in enumerate(preset_blocks)
                    ]
                if isinstance(preset_blocks, dict):
                    return [
                        {
                            "type": pb["type"],
                            "settings": _merge_block_defaults(blocks_schemas.get(pb["type"], {}), pb.get("settings", {})),
                            "id": bid,
                            "shopify_attributes": "",
                        }
                        for bid, pb in preset_blocks.items()
                    ]

    out = []
    for bid in block_order:
        b = blocks_instance.get(bid, {})
        btype = b.get("type")
        if not btype:
            continue
        out.append({
            "type": btype,
            "settings": _merge_block_defaults(blocks_schemas.get(btype, {}), b.get("settings", {})),
            "id": bid,
            "shopify_attributes": "",
        })
    return out


def _merge_block_defaults(block_schema: Dict[str, Any], instance_settings: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for s in block_schema.get("settings", []):
        if "id" in s and "default" in s:
            out[s["id"]] = s["default"]
    out.update(instance_settings or {})
    return out


# ─── Build environment ──────────────────────────────────────────────────────────
def _build_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(
            search_path=[
                str(THEME_DIR / "sections"),
                str(THEME_DIR / "snippets"),
                str(THEME_DIR / "layout"),
                str(THEME_DIR / "templates"),
            ],
            ext=".liquid",
        ),
        tolerance=Mode.LAX,
    )
    # Filters
    env.add_filter("money", f_money)
    env.add_filter("money_without_currency", f_money_without_currency)
    env.add_filter("money_without_trailing_zeros", f_money_without_trailing_zeros)
    env.add_filter("money_with_currency", f_money_with_currency)
    env.add_filter("handle", f_handleize)
    env.add_filter("handleize", f_handleize)
    env.add_filter("asset_url", f_asset_url)
    env.add_filter("global_asset_url", f_global_asset_url)
    env.add_filter("image_url", f_image_url)
    env.add_filter("img_url", f_img_url)
    env.add_filter("image_tag", f_image_tag)
    env.add_filter("stylesheet_tag", f_stylesheet_tag)
    env.add_filter("script_tag", f_script_tag)
    env.add_filter("javascript_tag", f_javascript_tag)
    env.add_filter("link_to", f_link_to)
    env.add_filter("url_for_type", f_url_for_type)
    env.add_filter("default_errors", f_default_errors)
    env.add_filter("within", f_within)
    env.add_filter("t", f_translate)
    return env


_ENV = _build_env()


# ─── Shopify objects (mocked) ───────────────────────────────────────────────────
def _shop_globals(settings_data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "shop": {
            "name": "KnackDrops",
            "email": "hello@knackdrops.com",
            "currency": "USD",
            "money_format": "${{amount}}",
            "url": "/",
            "secure_url": "/",
            "domain": "knackdrops.myshopify.com",
            "locale": "en",
            "permanent_domain": "knackdrops.myshopify.com",
            "enabled_payment_types": ["visa", "master", "american_express"],
        },
        "request": {
            "page_type": "index",
            "host": "knackdrops.myshopify.com",
            "path": "/",
            "locale": {"iso_code": "en"},
            "design_mode": False,
        },
        "routes": {
            "root_url": "/",
            "cart_url": "/cart",
            "cart_add_url": "/cart/add",
            "cart_change_url": "/cart/change",
            "search_url": "/search",
            "account_url": "/account",
            "account_login_url": "/account/login",
            "account_logout_url": "/account/logout",
            "account_register_url": "/account/register",
            "account_recover_url": "/account/recover",
            "account_addresses_url": "/account/addresses",
            "all_products_collection_url": "/collections/all",
            "collections_url": "/collections",
            "product_recommendations_url": "/recommendations/products",
        },
        "settings": settings_data,
        "linklists": _menu_linklists(),
        "customer": None,
        "powered_by_link": "<a href='https://www.shopify.com'>Powered by Shopify</a>",
        "content_for_header": (
            '<meta name="generator" content="Shopify"><script>window.KNACK_PREVIEW=true;'
            'window.KNACK_PREVIEW_API="/api/preview";</script>'
        ),
    }


def _menu_linklists() -> Dict[str, Any]:
    main_menu_links = [
        {"title": "Shop", "url": "/collections/all", "active": True},
        {"title": "Home Goods", "url": "/collections/home-goods", "active": False},
        {"title": "Tech", "url": "/collections/tech", "active": False},
        {"title": "Outdoor", "url": "/collections/outdoor", "active": False},
        {"title": "Journal", "url": "/blogs/journal", "active": False},
        {"title": "About", "url": "/pages/about", "active": False},
    ]
    footer_shop = [
        {"title": "All products", "url": "/collections/all", "active": False},
        {"title": "Home Goods", "url": "/collections/home-goods", "active": False},
        {"title": "Small Objects", "url": "/collections/small-objects", "active": False},
        {"title": "Tech", "url": "/collections/tech", "active": False},
        {"title": "Outdoor", "url": "/collections/outdoor", "active": False},
    ]
    footer_company = [
        {"title": "About", "url": "/pages/about", "active": False},
        {"title": "Contact", "url": "/pages/contact", "active": False},
        {"title": "Journal", "url": "/blogs/journal", "active": False},
        {"title": "Account", "url": "/account", "active": False},
    ]
    return {
        "main-menu": {"links": main_menu_links, "title": "Main menu", "handle": "main-menu"},
        "footer-shop": {"links": footer_shop, "title": "Shop", "handle": "footer-shop"},
        "footer-company": {"links": footer_company, "title": "Company", "handle": "footer-company"},
    }


def _settings() -> Dict[str, Any]:
    path = THEME_DIR / "config" / "settings_data.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    return data.get("current", {})


# ─── Mock catalog (NoShopify / KnackDrops) ─────────────────────────────────────
from knack_catalog import (  # noqa: E402
    PRODUCTS,
    PRODUCTS_BY_HANDLE,
    COLLECTIONS_BY_HANDLE,
    COLLECTIONS_LIST,
    DROP_001,
    ALL_COLLECTION,
    MOCK_CUSTOMER,
    BLOG,
    ARTICLE,
    DEFAULT_DROP,
)


# ─── Section group + JSON template rendering ────────────────────────────────────
def _render_section_liquid(section_id: str, section_type: str, instance: Dict[str, Any], extra_globals: Dict[str, Any]) -> str:
    src_path = THEME_DIR / "sections" / f"{section_type}.liquid"
    if not src_path.exists():
        return f"<!-- Missing section: {section_type} -->"
    src = _strip_schema(src_path.read_text())
    src = _shopify_preprocess(src)
    tpl = _ENV.from_string(src)
    section_obj = {
        "id": section_id,
        "settings": _settings_for_section(section_type, instance.get("settings") or {}),
        "blocks": _blocks_for_section(section_type, instance),
    }
    ctx = {**extra_globals, "section": section_obj}
    return tpl.render(**ctx)


def _render_section_group(group_name: str, extra_globals: Dict[str, Any]) -> str:
    """Render sections/{group_name}.json (Online Store 2.0 section group)."""
    path = THEME_DIR / "sections" / f"{group_name}.json"
    if not path.exists():
        return f"<!-- Missing section group: {group_name} -->"
    data = json.loads(path.read_text())
    out = []
    order = data.get("order") or list(data.get("sections", {}).keys())
    for sid in order:
        sec = data["sections"].get(sid)
        if not sec:
            continue
        out.append(_render_section_liquid(sid, sec["type"], sec, extra_globals))
    return "\n".join(out)


_SECTION_RE = re.compile(r"\{%\s*section\s+'([^']+)'\s*%\}")


def _render_template_json(template_name: str, extra_globals: Dict[str, Any]) -> str:
    """Render templates/<name>.json by rendering each section in order."""
    # Customer templates live at templates/customers/<name>.liquid
    if template_name.startswith("customers/") or template_name.startswith("customers."):
        name = template_name.split("/", 1)[-1].split(".", 1)[-1]
        liq = THEME_DIR / "templates" / "customers" / f"{name}.liquid"
        if liq.exists():
            src = liq.read_text()
            # Resolve {% section 'name' %} -> rendered section HTML
            def _sec_repl(m: re.Match) -> str:
                stype = m.group(1)
                return _render_section_liquid(stype, stype, {}, extra_globals)
            src = _SECTION_RE.sub(_sec_repl, src)
            src = _shopify_preprocess(src)
            tpl = _ENV.from_string(src)
            return tpl.render(**extra_globals)
        return f"<!-- Missing customer template: {name} -->"
    path = THEME_DIR / "templates" / f"{template_name}.json"
    if not path.exists():
        # try <name>.liquid template (e.g., password)
        liq = THEME_DIR / "templates" / f"{template_name}.liquid"
        if liq.exists():
            src = liq.read_text()
            def _sec_repl(m: re.Match) -> str:
                stype = m.group(1)
                return _render_section_liquid(stype, stype, {}, extra_globals)
            src = _SECTION_RE.sub(_sec_repl, src)
            tpl = _ENV.from_string(_shopify_preprocess(src))
            return tpl.render(**extra_globals)
        return f"<!-- Missing template: {template_name} -->"
    data = json.loads(path.read_text())
    out = []
    order = data.get("order") or list(data.get("sections", {}).keys())
    for sid in order:
        sec = data["sections"].get(sid)
        if not sec:
            continue
        out.append(_render_section_liquid(sid, sec["type"], sec, extra_globals))
    return "\n".join(out)


# ─── Layout rendering ────────────────────────────────────────────────────────────
SECTIONS_TAG_RE = re.compile(r"\{%\s*sections\s+'([^']+)'\s*%\}")


def _render_layout(template_name: str, content_for_layout: str, extra_globals: Dict[str, Any]) -> str:
    """Render layout/{theme|password}.liquid, replacing {% sections '…' %} with rendered groups."""
    layout_name = "password" if template_name == "password" else "theme"
    layout_src = (THEME_DIR / "layout" / f"{layout_name}.liquid").read_text()

    # Replace {% sections 'header-group' %} markers with placeholders we then fill
    placeholders: Dict[str, str] = {}
    def _grab(m):
        name = m.group(1)
        key = f"__SECTION_GROUP_{name}__"
        placeholders[key] = name
        return key
    layout_src = SECTIONS_TAG_RE.sub(_grab, layout_src)

    tpl = _ENV.from_string(layout_src)
    rendered = tpl.render(content_for_layout=content_for_layout, **extra_globals)

    for key, name in placeholders.items():
        rendered = rendered.replace(key, _render_section_group(name, extra_globals))
    return rendered


# ─── Public render API ──────────────────────────────────────────────────────────
def render_template(template_name: str, *, page_title: Optional[str] = None,
                    page_description: Optional[str] = None, **overrides: Any) -> str:
    settings_data = _settings()
    g = _shop_globals(settings_data)

    # Default empty cart
    cart = {
        "item_count": 0,
        "total_price": 0,
        "items": [],
        "items_subtotal_price": 0,
        "currency": {"iso_code": "USD"},
        "note": "",
        "checkout_url": "/checkout",
    }

    # Template-specific globals
    if template_name in ("product",):
        product = overrides.get("product") or PRODUCTS[0]
        g["product"] = product
        page_title = page_title or product["title"]
    elif template_name in ("collection",):
        coll = overrides.get("collection") or DROP_001
        g["collection"] = coll
        page_title = page_title or coll["title"]
    elif template_name in ("page",):
        page = overrides.get("page") or {"title": "About", "url": "/pages/about", "content": "<p>About KnackDrops — a small studio that drops 8\u201320 objects every few weeks. No niche. Just things we'd actually keep.</p>"}
        g["page"] = page
        page_title = page_title or page["title"]
    elif template_name in ("page.contact", "contact"):
        page = {"title": "Contact", "url": "/pages/contact", "content": ""}
        g["page"] = page
        page_title = "Contact"
    elif template_name == "search":
        g["search"] = overrides.get("search") or {"performed": False, "terms": "", "results_count": 0, "results": []}
        page_title = "Search"
    elif template_name == "blog":
        g["blog"] = overrides.get("blog") or BLOG
        page_title = (g["blog"].get("title") or "Journal")
    elif template_name == "article":
        g["article"] = overrides.get("article") or ARTICLE
        page_title = g["article"].get("title") or "Article"
    elif template_name == "list-collections":
        g["collections"] = COLLECTIONS_LIST
        page_title = "All Drops"
    elif template_name == "cart":
        g["cart"] = cart
        page_title = "Cart"
    elif template_name == "404":
        page_title = "Page not found"
    elif template_name in ("customers/login", "customers.login"):
        g["customer"] = None
        page_title = "Sign in"
    elif template_name in ("customers/register", "customers.register"):
        g["customer"] = None
        page_title = "Create an account"
    elif template_name in ("customers/account", "customers.account"):
        g["customer"] = MOCK_CUSTOMER
        page_title = "Account"
    elif template_name in ("customers/order", "customers.order"):
        g["customer"] = MOCK_CUSTOMER
        g["order"] = overrides.get("order") or MOCK_CUSTOMER["orders"][0]
        page_title = f"Order #{g['order'].get('name', '')}"
    elif template_name in ("customers/addresses", "customers.addresses"):
        g["customer"] = MOCK_CUSTOMER
        page_title = "Addresses"
    elif template_name in ("customers/reset_password", "customers.reset_password"):
        g["customer"] = None
        page_title = "Reset password"

    g["cart"] = overrides.get("cart") or cart
    # Don't clobber `collections` if a template (e.g., list-collections) has set it to a list.
    if "collections" not in g or template_name != "list-collections":
        g["collections"] = COLLECTIONS_BY_HANDLE  # accessible as collections['drop-001']
    g["all_products"] = {p["handle"]: p for p in PRODUCTS}
    g["current_drop"] = DROP_001  # fallback used by featured-products + latest-products sections
    g["page_title"] = page_title or "KnackDrops"
    g["page_description"] = page_description or "A small studio dropping objects, gadgets and oddities every few weeks."
    g["canonical_url"] = "/" if template_name == "index" else f"/{template_name}"
    g["template"] = {"name": template_name, "directory": "", "suffix": ""}

    body = _render_template_json(template_name, g)
    return _render_layout(template_name, body, g)
