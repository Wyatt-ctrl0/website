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
        "contact": "/contact",
        "customer": "/contact",
        "newsletter": "/contact",
        "storefront_password": "/password",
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
            "name": "Knack Drops",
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
        {"title": "Drop 001", "url": "/", "active": True},
        {"title": "Past Drops", "url": "/collections", "active": False},
        {"title": "Journal", "url": "/blogs/journal", "active": False},
        {"title": "About", "url": "/pages/about", "active": False},
        {"title": "Contact", "url": "/pages/contact", "active": False},
    ]
    footer_shop = [
        {"title": "Current Drop", "url": "/", "active": False},
        {"title": "Past Drops", "url": "/collections", "active": False},
        {"title": "Mailing list", "url": "#", "active": False},
    ]
    footer_company = [
        {"title": "About", "url": "/pages/about", "active": False},
        {"title": "Contact", "url": "/pages/contact", "active": False},
        {"title": "Journal", "url": "/blogs/journal", "active": False},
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


# ─── Mock Shopify catalog (matches the original DropDesign) ─────────────────────
PRODUCTS_DATA: List[Dict[str, Any]] = [
    {
        "id": 1001, "title": "Stoneware Mug", "handle": "stoneware-mug-12oz",
        "vendor": "Knack Drops", "type": "Mug",
        "price": 48.0, "compare_at_price": 72.0, "available": True, "inventory_quantity": 42,
        "url": "/products/stoneware-mug-12oz",
        "description": "Fired in a small kiln in eastern Pennsylvania. Heavier than it looks. Sits unevenly on purpose. The kind of object you stop noticing because it's already at the center of every morning.",
        "long_description": "Made by hand in a two-person kiln in eastern PA. Each mug is wheel-thrown, unevenly glazed, and fired twice — variation is the point.",
        "images": [
            {"src": "https://images.unsplash.com/photo-1641978377825-0c57ad0b5c25?w=900&q=85", "alt": "Stoneware mug front"},
            {"src": "https://images.unsplash.com/photo-1641978377056-3f5b2cc523e4?w=900&q=85", "alt": "Stoneware mug side"},
            {"src": "https://images.unsplash.com/photo-1641978377802-1ea405f111e7?w=900&q=85", "alt": "Stoneware mug top"},
        ],
        "metafields": {
            "knack": {
                "drop_number": {"value": "001"},
                "object_number": {"value": "I"},
                "subtitle": {"value": "12oz, wheel-thrown"},
                "ship_by": {"value": "May 14"},
                "total_stock": {"value": 100},
                "specs": {"value": [["Capacity", "12 fl oz"], ["Weight", "14 oz"], ["Material", "Glazed stoneware"], ["Made in", "Lancaster, PA"], ["Care", "Dishwasher-safe"], ["Edition", "100, numbered"]]},
                "tester_notes": {"value": [
                    {"tester": "Tester 1", "role": "Founder", "body": "Tested for one week before approving for the drop. Heavier than expected, which is the point.", "date_tested": "Apr 14, 2026", "drop_tested": "001"},
                    {"tester": "Tester 2", "role": "Operations", "body": "Variation between units is real. If you want machine-uniform, this isn't it.", "date_tested": "Apr 15, 2026", "drop_tested": "001"},
                ]},
            }
        },
    },
    {
        "id": 1002, "title": "Cast Iron Skillet", "handle": "cast-iron-skillet",
        "vendor": "Knack Drops", "type": "Cookware",
        "price": 89.0, "compare_at_price": 120.0, "available": True, "inventory_quantity": 28,
        "url": "/products/cast-iron-skillet",
        "description": "Poured in a foundry that's been at it since 1973. Seasoned with flaxseed before it ships. Heavier than anything else in your kitchen — that's the whole point.",
        "long_description": "Cast iron poured by a family foundry in Pittston, PA.",
        "images": [
            {"src": "https://images.unsplash.com/photo-1643316002370-5fb3afe7591d?w=900&q=85", "alt": "Cast iron"},
            {"src": "https://images.unsplash.com/photo-1559196540-082be0ebed96?w=900&q=85", "alt": "Cast iron pan"},
        ],
        "metafields": {"knack": {"drop_number": {"value": "001"}, "object_number": {"value": "II"}, "subtitle": {"value": "10\", pre-seasoned"}, "ship_by": {"value": "May 14"}, "total_stock": {"value": 75}, "specs": {"value": [["Diameter", "10 inches"], ["Weight", "5.1 lbs"], ["Material", "Cast iron"], ["Made in", "Pittston, PA"]]}, "tester_notes": {"value": []}}},
    },
    {
        "id": 1003, "title": "Brass Desk Lamp", "handle": "brass-desk-lamp",
        "vendor": "Knack Drops", "type": "Lighting",
        "price": 145.0, "compare_at_price": 195.0, "available": True, "inventory_quantity": 18,
        "url": "/products/brass-desk-lamp",
        "description": "Solid brass. Adjustable arm. The kind of lamp that makes everything in your workspace look considered.",
        "long_description": "Made in a small metalworking shop in Bethlehem, PA.",
        "images": [
            {"src": "https://images.unsplash.com/photo-1740204245792-374791da9bf0?w=900&q=85", "alt": "Brass lamp"},
            {"src": "https://images.unsplash.com/photo-1540408478354-3c7393dfbd0d?w=900&q=85", "alt": "Brass lamp side"},
        ],
        "metafields": {"knack": {"drop_number": {"value": "001"}, "object_number": {"value": "III"}, "subtitle": {"value": "Adjustable arm, antique brass"}, "ship_by": {"value": "May 21"}, "total_stock": {"value": 50}, "specs": {"value": [["Material", "Solid brass + cast iron base"], ["Arm reach", "18 inches"], ["Bulb", "E26 (LED included)"]]}, "tester_notes": {"value": []}}},
    },
    {
        "id": 1004, "title": "Walnut Cutting Board", "handle": "walnut-cutting-board",
        "vendor": "Knack Drops", "type": "Kitchen",
        "price": 72.0, "compare_at_price": 98.0, "available": True, "inventory_quantity": 35,
        "url": "/products/walnut-cutting-board",
        "description": "End-grain walnut from a sawmill in Vermont. Oiled with food-grade mineral oil before it ships.",
        "long_description": "Cut from black walnut harvested in Vermont. End-grain construction.",
        "images": [
            {"src": "https://images.unsplash.com/photo-1690983321709-0eccbcb20d00?w=900&q=85", "alt": "Cutting board"},
            {"src": "https://images.unsplash.com/photo-1564540586988-aa4e53c3d799?w=900&q=85", "alt": "Cutting board"},
        ],
        "metafields": {"knack": {"drop_number": {"value": "001"}, "object_number": {"value": "IV"}, "subtitle": {"value": "End-grain, 12\" × 18\""}, "ship_by": {"value": "May 14"}, "total_stock": {"value": 80}, "specs": {"value": [["Dimensions", "12\" × 18\" × 1.5\""], ["Material", "Black walnut"], ["Made in", "Burlington, VT"]]}, "tester_notes": {"value": []}}},
    },
    {
        "id": 1005, "title": "Damascus Chef Knife", "handle": "damascus-chef-knife",
        "vendor": "Knack Drops", "type": "Knife",
        "price": 165.0, "compare_at_price": 240.0, "available": False, "inventory_quantity": 0,
        "url": "/products/damascus-chef-knife",
        "description": "67-layer Damascus steel. Rosewood handle. The last chef's knife you'll need to buy.",
        "long_description": "Forged by a knife maker in Portland, OR.",
        "images": [
            {"src": "https://images.unsplash.com/photo-1690983321709-0eccbcb20d00?w=900&q=85", "alt": "Knife"},
            {"src": "https://images.unsplash.com/photo-1579805625996-db7b60587362?w=900&q=85", "alt": "Knife side"},
        ],
        "metafields": {"knack": {"drop_number": {"value": "001"}, "object_number": {"value": "V"}, "subtitle": {"value": "8\" blade, rosewood handle"}, "ship_by": {"value": "—"}, "total_stock": {"value": 40}, "specs": {"value": [["Blade length", "8 inches"], ["Steel", "67-layer VG-10 Damascus"]]}, "tester_notes": {"value": []}}},
    },
    {
        "id": 1006, "title": "Leather Cover", "handle": "leather-field-notes-cover",
        "vendor": "Knack Drops", "type": "Stationery",
        "price": 38.0, "compare_at_price": 55.0, "available": True, "inventory_quantity": 60,
        "url": "/products/leather-field-notes-cover",
        "description": "Full-grain leather. Made for Field Notes but works with any 3.5\" × 5.5\" notebook.",
        "long_description": "Made from a single piece of full-grain Horween leather.",
        "images": [
            {"src": "https://images.unsplash.com/photo-1615112638325-8f32071a480e?w=900&q=85", "alt": "Leather cover"},
            {"src": "https://images.unsplash.com/photo-1668713239048-0746aac1fec1?w=900&q=85", "alt": "Leather cover"},
        ],
        "metafields": {"knack": {"drop_number": {"value": "001"}, "object_number": {"value": "VI"}, "subtitle": {"value": "Field notes size, full-grain"}, "ship_by": {"value": "May 14"}, "total_stock": {"value": 100}, "specs": {"value": [["Material", "Full-grain Horween leather"], ["Fits", "3.5\" × 5.5\" notebooks"]]}, "tester_notes": {"value": []}}},
    },
]


def _build_product(p: Dict[str, Any]) -> Dict[str, Any]:
    """Add Shopify-shaped helpers to a raw product dict (variants, featured_image, etc.)."""
    images = p.get("images", [])
    featured_image = images[0] if images else None
    variants = [
        {
            "id": p["id"] * 10,
            "title": "Default",
            "price": p["price"],
            "compare_at_price": p.get("compare_at_price"),
            "available": p.get("available", True),
            "sku": f'KD-{p["handle"][:3].upper()}-{p["id"]}',
            "inventory_quantity": p.get("inventory_quantity", 0),
            "barcode": "",
        }
    ]
    return {
        **p,
        "featured_image": featured_image,
        "variants": variants,
        "selected_or_first_available_variant": variants[0],
        "selected_variant": variants[0],
        "first_available_variant": variants[0],
        "options_with_values": [],
        "options": [],
        "tags": ["drop-001", p.get("type", "")],
        "media": images,
        "media_count": len(images),
        "price_min": p["price"],
        "price_max": p["price"],
        "price_varies": False,
        "compare_at_price_max": p.get("compare_at_price"),
        "compare_at_price_min": p.get("compare_at_price"),
        "compare_at_price_varies": False,
        "has_only_default_variant": True,
    }


PRODUCTS = [_build_product(p) for p in PRODUCTS_DATA]
PRODUCTS_BY_HANDLE = {p["handle"]: p for p in PRODUCTS}

DROP_001 = {
    "id": 5001,
    "title": "Drop 001",
    "handle": "drop-001",
    "url": "/collections/drop-001",
    "description": "Six objects to live with. Fired, turned, forged, and cut by people we’ve spoken to. When these are gone, they’re gone.",
    "products": PRODUCTS,
    "products_count": len(PRODUCTS),
    "all_products_count": len(PRODUCTS),
    "image": PRODUCTS[0]["featured_image"],
    "metafields": {"knack": {"eyebrow": {"value": "Current drop"}}},
}
COLLECTIONS_BY_HANDLE = {"drop-001": DROP_001, "all": DROP_001}
COLLECTIONS_LIST = [DROP_001]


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


def _render_template_json(template_name: str, extra_globals: Dict[str, Any]) -> str:
    """Render templates/<name>.json by rendering each section in order."""
    path = THEME_DIR / "templates" / f"{template_name}.json"
    if not path.exists():
        # try <name>.liquid template (e.g., password)
        liq = THEME_DIR / "templates" / f"{template_name}.liquid"
        if liq.exists():
            tpl = _ENV.from_string(_shopify_preprocess(liq.read_text()))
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
    """Render layout/theme.liquid, replacing {% sections '…' %} with rendered groups."""
    layout_src = (THEME_DIR / "layout" / "theme.liquid").read_text()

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
        # paginate is handled inline via {% paginate %} tag — python-liquid supports it via custom?
        # We simulate by ensuring `paginate` object exists with default values.
        page_title = page_title or coll["title"]
    elif template_name in ("page",):
        page = overrides.get("page") or {"title": "About", "url": "/pages/about", "content": "<p>About Knack Drops — coming soon.</p>"}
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
        g["blog"] = overrides.get("blog") or {"title": "Journal", "articles": [
            {"title": "Why Drop 001", "url": "/blogs/journal/why-drop-001", "published_at": "2026-04-21T00:00:00Z", "excerpt_or_content": "Notes from the maker visits — and why we picked these six objects first.", "content": "<p>Long form content here.</p>"},
            {"title": "Buying less, keeping more", "url": "/blogs/journal/keeping-more", "published_at": "2026-04-12T00:00:00Z", "excerpt_or_content": "On the math of fewer, better things.", "content": "<p>Long form content here.</p>"},
        ]}
        page_title = "Journal"
    elif template_name == "article":
        g["article"] = overrides.get("article") or {
            "title": "Why Drop 001",
            "url": "/blogs/journal/why-drop-001",
            "published_at": "2026-04-21T00:00:00Z",
            "content": "<p>The first drop is six objects we visited the makers for. Here are the notes from the visits.</p><p>Made by hand, kept by people who use them.</p>",
        }
        page_title = "Why Drop 001"
    elif template_name == "list-collections":
        g["collections"] = COLLECTIONS_LIST
        page_title = "All Drops"
    elif template_name == "cart":
        g["cart"] = cart
        page_title = "Cart"
    elif template_name == "404":
        page_title = "Page not found"

    g["cart"] = overrides.get("cart") or cart
    g["collections"] = COLLECTIONS_BY_HANDLE  # accessible as collections['drop-001']
    g["all_products"] = {p["handle"]: p for p in PRODUCTS}
    g["current_drop"] = DROP_001  # fallback used by hero-split + drops-grid sections
    g["page_title"] = page_title or "Knack Drops"
    g["page_description"] = page_description or "Curated drops of objects made to last."
    g["canonical_url"] = "/" if template_name == "index" else f"/{template_name}"
    g["template"] = {"name": template_name, "directory": "", "suffix": ""}

    body = _render_template_json(template_name, g)
    if template_name == "password":
        return body  # password page uses its own layout; we render with theme layout still works
    return _render_layout(template_name, body, g)
