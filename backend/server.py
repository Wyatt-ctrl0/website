"""
Knack Drops — Shopify theme preview + download backend.

Endpoints (all under /api):
  GET  /api/                         -> health
  GET  /api/preview/{template}       -> rendered HTML for a Shopify template (index, product, collection, cart, page.contact, search, 404, blog, article, list-collections)
  GET  /api/preview/product/{handle} -> rendered PDP HTML for a specific product
  GET  /api/preview/assets/{name}    -> raw file from /app/shopify-theme/assets/
  GET  /api/theme/tree               -> JSON tree of theme files
  GET  /api/theme/file?path=...      -> raw text content of a theme file
  GET  /api/theme.zip                -> the entire theme zipped, ready for Shopify upload
  GET  /api/theme/check              -> Shopify-compatibility lint report (rules, pass/fail, severity)
  GET  /api/products                 -> mock product catalog (for preview UI to list samples)
  POST /api/preview/cart/add.js      -> mock Shopify Ajax cart add
  POST /api/preview/cart/change.js   -> mock cart change
  GET  /api/preview/cart.js          -> mock cart fetch
"""

from __future__ import annotations

import io
import json
import logging
import os
import re
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, APIRouter, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse, StreamingResponse, JSONResponse, PlainTextResponse
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
db_name = os.environ.get("DB_NAME", "knack_shopify")
client = AsyncIOMotorClient(mongo_url)
db = client[db_name]

THEME_DIR = Path(os.environ.get("THEME_DIR", "/app/shopify-theme"))

# Import after env so THEME_DIR is set
from shopify_renderer import render_template, PRODUCTS, PRODUCTS_BY_HANDLE, DROP_001, COLLECTIONS_BY_HANDLE  # noqa: E402

app = FastAPI(title="Knack Drops Shopify Preview")
api = APIRouter(prefix="/api")
log = logging.getLogger("knack")
logging.basicConfig(level=logging.INFO)


# ─── Utility ───────────────────────────────────────────────────────────────────
SAFE_TEMPLATES = {
    "index", "product", "collection", "cart", "page", "page.contact", "search",
    "404", "blog", "article", "list-collections", "password",
    # Customer (account) templates — use dot-aliases in URLs to avoid path conflicts
    "customers.login", "customers.register", "customers.account",
    "customers.order", "customers.addresses", "customers.reset_password",
}


def _safe_theme_path(rel: str) -> Path:
    rel = rel.lstrip("/").replace("..", "")
    p = (THEME_DIR / rel).resolve()
    if not str(p).startswith(str(THEME_DIR.resolve())):
        raise HTTPException(status_code=400, detail="Invalid path")
    return p


# ─── Health ────────────────────────────────────────────────────────────────────
@api.get("/")
async def root():
    return {"app": "Knack Drops Shopify Preview", "ok": True}


@api.get("/preview/cart.js")
async def cart_get(request: Request):
    cart = await _get_cart_doc(_session_key(request))
    return JSONResponse(cart)


# ─── Preview rendering ──────────────────────────────────────────────────────────
@api.get("/preview/{template}")
async def preview(template: str, handle: Optional[str] = None, collection: Optional[str] = None):
    """Render a Shopify template via the in-process Liquid renderer.

    Supports customer/* templates via dot-style aliases (e.g. `customers.login`).
    """
    if template not in SAFE_TEMPLATES:
        raise HTTPException(status_code=404, detail=f"Unknown template '{template}'")
    overrides: Dict[str, Any] = {}
    if template == "product":
        overrides["product"] = PRODUCTS_BY_HANDLE.get(handle) or PRODUCTS[0]
    elif template == "collection":
        overrides["collection"] = COLLECTIONS_BY_HANDLE.get(collection or "drop-001", DROP_001)
    elif template == "search":
        overrides["search"] = {"performed": False, "terms": "", "results_count": 0, "results": []}
    try:
        html = render_template(template, **overrides)
    except Exception as e:
        log.exception("Render failure for %s", template)
        raise HTTPException(status_code=500, detail=f"Liquid render error: {e}")
    return HTMLResponse(content=html)


@api.get("/preview/product/{handle}")
async def preview_product(handle: str):
    if handle not in PRODUCTS_BY_HANDLE:
        raise HTTPException(status_code=404, detail="Unknown product")
    return await preview("product", handle=handle)


# ─── Asset serving (CSS/JS/SVG referenced from rendered pages) ─────────────────
@api.get("/preview/assets/{name:path}")
async def preview_asset(name: str):
    p = _safe_theme_path(f"assets/{name}")
    if not p.exists():
        raise HTTPException(status_code=404, detail="Asset not found")
    media_types = {
        ".css": "text/css", ".js": "application/javascript", ".svg": "image/svg+xml",
        ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".webp": "image/webp", ".woff": "font/woff", ".woff2": "font/woff2",
    }
    return FileResponse(str(p), media_type=media_types.get(p.suffix, "application/octet-stream"))


# ─── Theme file tree ───────────────────────────────────────────────────────────
@api.get("/theme/tree")
async def theme_tree() -> Dict[str, Any]:
    def walk(d: Path) -> Dict[str, Any]:
        node: Dict[str, Any] = {"name": d.name, "type": "dir", "children": []}
        for entry in sorted(d.iterdir(), key=lambda x: (not x.is_dir(), x.name)):
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                node["children"].append(walk(entry))
            else:
                node["children"].append({
                    "name": entry.name,
                    "type": "file",
                    "size": entry.stat().st_size,
                    "path": str(entry.relative_to(THEME_DIR)),
                })
        return node
    return walk(THEME_DIR)


@api.get("/theme/file")
async def theme_file(path: str = Query(...)):
    p = _safe_theme_path(path)
    if not p.exists() or not p.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    text_exts = {".liquid", ".json", ".css", ".js", ".svg", ".md", ".txt", ".html"}
    if p.suffix in text_exts:
        try:
            return PlainTextResponse(p.read_text())
        except UnicodeDecodeError:
            pass
    return FileResponse(str(p))


# ─── Theme zip download ────────────────────────────────────────────────────────
@api.get("/theme.zip")
async def theme_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in THEME_DIR.rglob("*"):
            if p.is_dir() or p.name.startswith("."):
                continue
            arc = p.relative_to(THEME_DIR)
            zf.write(p, str(arc))
    buf.seek(0)
    headers = {"Content-Disposition": 'attachment; filename="knack-drops-theme.zip"'}
    return StreamingResponse(buf, media_type="application/zip", headers=headers)


# ─── Theme compatibility check (lightweight Shopify rules) ─────────────────────
@api.get("/theme/check")
async def theme_check():
    issues: List[Dict[str, Any]] = []
    rules: List[Dict[str, Any]] = []

    def add(rule: str, ok: bool, severity: str, message: str, path: Optional[str] = None):
        rules.append({"rule": rule, "ok": ok, "severity": severity, "message": message, "path": path})

    # Required directories
    for sub in ("layout", "templates", "sections", "snippets", "assets", "config", "locales"):
        p = THEME_DIR / sub
        add(f"dir:{sub}", p.exists(), "error", f"{sub}/ directory must exist", str(p.relative_to(THEME_DIR)))

    # Required files
    required_files = [
        "layout/theme.liquid",
        "config/settings_schema.json",
        "config/settings_data.json",
        "locales/en.default.json",
    ]
    for rf in required_files:
        p = THEME_DIR / rf
        add(f"file:{rf}", p.exists(), "error", f"{rf} must exist", rf)

    # theme.liquid placeholders
    theme_liquid = (THEME_DIR / "layout" / "theme.liquid").read_text()
    add("theme.liquid:content_for_header", "{{ content_for_header }}" in theme_liquid, "error",
        "layout/theme.liquid must include {{ content_for_header }}", "layout/theme.liquid")
    add("theme.liquid:content_for_layout", "{{ content_for_layout }}" in theme_liquid, "error",
        "layout/theme.liquid must include {{ content_for_layout }}", "layout/theme.liquid")
    add("theme.liquid:doctype", "<!doctype html>" in theme_liquid.lower(), "warning",
        "layout/theme.liquid should declare a doctype", "layout/theme.liquid")
    add("theme.liquid:viewport", 'name="viewport"' in theme_liquid, "warning",
        "layout/theme.liquid should include a viewport meta tag", "layout/theme.liquid")

    # Required templates
    required_templates = ["index", "product", "collection", "cart", "page.contact", "search", "404"]
    for t in required_templates:
        json_t = THEME_DIR / "templates" / f"{t}.json"
        liq_t = THEME_DIR / "templates" / f"{t}.liquid"
        add(f"template:{t}", json_t.exists() or liq_t.exists(), "error",
            f"templates/{t}.json or .liquid must exist", f"templates/{t}.json")

    # Section schemas valid JSON
    for sf in (THEME_DIR / "sections").glob("*.liquid"):
        src = sf.read_text()
        m = re.search(r"\{%\s*schema\s*%\}(.*?)\{%\s*endschema\s*%\}", src, re.DOTALL)
        if m:
            try:
                json.loads(m.group(1))
                add(f"schema:{sf.name}", True, "error", "valid section schema", str(sf.relative_to(THEME_DIR)))
            except Exception as e:
                add(f"schema:{sf.name}", False, "error", f"Invalid section schema JSON: {e}", str(sf.relative_to(THEME_DIR)))

    # Settings schema valid JSON
    try:
        json.loads((THEME_DIR / "config" / "settings_schema.json").read_text())
        add("settings:schema_json", True, "error", "settings_schema.json parses", "config/settings_schema.json")
    except Exception as e:
        add("settings:schema_json", False, "error", f"Invalid settings_schema.json: {e}", "config/settings_schema.json")

    # Locales
    try:
        json.loads((THEME_DIR / "locales" / "en.default.json").read_text())
        add("locales:en_default", True, "error", "en.default.json parses", "locales/en.default.json")
    except Exception as e:
        add("locales:en_default", False, "error", f"Invalid en.default.json: {e}", "locales/en.default.json")

    # CSS / JS exist
    add("asset:theme.css", (THEME_DIR / "assets" / "theme.css").exists(), "error", "assets/theme.css must exist", "assets/theme.css")
    add("asset:theme.js", (THEME_DIR / "assets" / "theme.js").exists(), "error", "assets/theme.js must exist", "assets/theme.js")

    # No hardcoded backend URLs in liquid
    for sf in (THEME_DIR).rglob("*.liquid"):
        src = sf.read_text()
        if "REACT_APP_BACKEND_URL" in src or "preview.emergentagent.com" in src:
            add(f"hardcoded:{sf.name}", False, "warning", "Found hardcoded preview URL in liquid", str(sf.relative_to(THEME_DIR)))

    summary = {
        "errors": sum(1 for r in rules if not r["ok"] and r["severity"] == "error"),
        "warnings": sum(1 for r in rules if not r["ok"] and r["severity"] == "warning"),
        "passes": sum(1 for r in rules if r["ok"]),
        "total": len(rules),
    }
    return {"summary": summary, "rules": rules}


# ─── Mock products endpoint (for the preview chrome to list samples) ───────────
@api.get("/products")
async def list_products():
    return [
        {
            "id": p["id"], "title": p["title"], "handle": p["handle"],
            "price": p["price"], "compare_at_price": p.get("compare_at_price"),
            "available": p["available"],
            "image": p["featured_image"]["src"] if p.get("featured_image") else "",
            "subtitle": p["metafields"]["knack"]["subtitle"]["value"],
        }
        for p in PRODUCTS
    ]


# ─── Mock Shopify Ajax Cart endpoints (for theme.js, both in preview & real Shopify) ───
class CartAddRequest(BaseModel):
    id: Any
    quantity: int = 1


class CartChangeRequest(BaseModel):
    id: Any
    quantity: int


def _empty_cart() -> Dict[str, Any]:
    return {
        "token": "preview", "note": "", "attributes": {}, "original_total_price": 0,
        "total_price": 0, "total_discount": 0, "total_weight": 0,
        "item_count": 0, "items": [], "requires_shipping": True,
        "currency": "USD", "items_subtotal_price": 0, "cart_level_discount_applications": [],
        "checkout_url": "/checkout",
    }


def _find_product_by_variant_id(vid: int) -> Optional[Dict[str, Any]]:
    for p in PRODUCTS:
        for v in p["variants"]:
            if int(v["id"]) == int(vid):
                return p
    return None


async def _get_cart_doc(session: str) -> Dict[str, Any]:
    doc = await db.preview_carts.find_one({"_id": session})
    if not doc:
        return _empty_cart()
    doc.pop("_id", None)
    return doc


async def _save_cart_doc(session: str, cart: Dict[str, Any]) -> Dict[str, Any]:
    await db.preview_carts.update_one({"_id": session}, {"$set": {**cart, "_id": session}}, upsert=True)
    return cart


def _recalc(cart: Dict[str, Any]) -> Dict[str, Any]:
    items = cart.get("items", [])
    total = 0.0
    count = 0
    for it in items:
        it["line_price"] = it["price"] * it["quantity"]
        it["original_line_price"] = it["line_price"]
        total += it["line_price"]
        count += it["quantity"]
    cart["total_price"] = round(total, 2)
    cart["items_subtotal_price"] = cart["total_price"]
    cart["original_total_price"] = cart["total_price"]
    cart["item_count"] = count
    return cart


def _session_key(request: Request) -> str:
    sid = request.cookies.get("knack_preview_sid") or request.headers.get("x-session-id")
    if not sid:
        # Fallback to a fixed key for previews without cookies
        sid = "anon"
    return f"preview:{sid}"


@api.get("/preview/cart.js")
async def cart_get_alias(request: Request):
    cart = await _get_cart_doc(_session_key(request))
    return JSONResponse(cart)


@api.post("/preview/cart/add.js")
async def cart_add(req: CartAddRequest, request: Request):
    p = _find_product_by_variant_id(req.id)
    if not p:
        # Sometimes id is a product id; fallback
        for prod in PRODUCTS:
            if int(prod["id"]) == int(req.id):
                p = prod
                break
    if not p:
        raise HTTPException(status_code=404, detail="Variant not found")
    sk = _session_key(request)
    cart = await _get_cart_doc(sk)
    items = cart.get("items", [])
    variant = p["variants"][0]
    existing = next((i for i in items if i["variant_id"] == int(variant["id"])), None)
    if existing:
        existing["quantity"] += int(req.quantity)
    else:
        items.append({
            "id": int(variant["id"]),
            "key": str(variant["id"]),
            "variant_id": int(variant["id"]),
            "product_id": int(p["id"]),
            "product_title": p["title"],
            "title": p["title"],
            "price": float(p["price"]),
            "quantity": int(req.quantity),
            "image": p["featured_image"]["src"],
            "url": p["url"],
            "handle": p["handle"],
            "vendor": p["vendor"],
        })
    cart["items"] = items
    cart = _recalc(cart)
    await _save_cart_doc(sk, cart)
    return JSONResponse(cart)


@api.post("/preview/cart/change.js")
async def cart_change(req: CartChangeRequest, request: Request):
    sk = _session_key(request)
    cart = await _get_cart_doc(sk)
    items = cart.get("items", [])
    target_key = str(req.id)
    new_items = []
    for it in items:
        if str(it.get("key")) == target_key or int(it.get("variant_id", 0)) == int(req.id) if str(req.id).isdigit() else False:
            if int(req.quantity) > 0:
                it["quantity"] = int(req.quantity)
                new_items.append(it)
            # else: drop
        else:
            new_items.append(it)
    cart["items"] = new_items
    cart = _recalc(cart)
    await _save_cart_doc(sk, cart)
    return JSONResponse(cart)


@api.post("/preview/cart/clear.js")
async def cart_clear(request: Request):
    sk = _session_key(request)
    cart = _empty_cart()
    await _save_cart_doc(sk, cart)
    return JSONResponse(cart)


# ─── Wire it up ────────────────────────────────────────────────────────────────
app.include_router(api)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown():
    client.close()
