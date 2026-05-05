"""KnackDrops mock catalog — mirrors NoShopify's seed_data.py.

4 categories: Home Goods, Small Objects, Tech, Outdoor
~28 products with Unsplash imagery, drop metadata.

Re-exports Shopify-shaped PRODUCTS, COLLECTIONS_BY_HANDLE, COLLECTIONS_LIST,
DROP_001 (featured/current drop), and DEFAULT_DROP metadata.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List


def _handleize(s: str) -> str:
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


# ─── Drop metadata ─────────────────────────────────────────────────────────────
DEFAULT_DROP = {
    "code": "DROP 001",
    "title": "OBJECTS FOR MORNINGS",
    "tagline": "A found-object drop. Home, gadgets, and oddities — whatever caught our eye.",
    "status": "live",
    "hero_image": "https://images.unsplash.com/photo-1636714573130-bbb1d4b19cc1?auto=format&fit=crop&w=1800&q=80",
    "caption": "Own fewer things. Own better things.",
}


# ─── Raw seed (mirrors NoShopify seed_data.py) ─────────────────────────────────
SEED_PRODUCTS: List[Dict[str, Any]] = [
    # Home Goods
    {"slug": "stoneware-morning-mug", "name": "Stoneware Morning Mug", "tagline": "Heavy hands, honest clay.", "description": "A hand-thrown stoneware mug with a matte sand glaze. Keeps coffee warm, feels like forever in your hand. Dishwasher-friendly. Every mug is slightly different — that's the point.", "price": 32.0, "compare_at_price": 40.0, "category": "Home Goods", "tags": ["ceramic", "coffee", "kitchen"], "featured": True, "stock": 40, "images": ["https://images.unsplash.com/photo-1514228742587-6b1558fcca3d?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1525480122447-64809d765a86?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "linen-tea-towel-set", "name": "Linen Tea Towel Set", "tagline": "Stonewashed. Slow-dyed.", "description": "Set of two stonewashed linen tea towels in sand and clay. Pre-softened, gets better with every wash. 100% European flax.", "price": 28.0, "category": "Home Goods", "tags": ["linen", "kitchen", "textile"], "featured": False, "stock": 55, "images": ["https://images.unsplash.com/photo-1558618666-fcd25c85cd64?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1556228720-195a672e8a03?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1582735689369-4fe89db7114c?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "brass-desk-lamp", "name": "Folded Brass Desk Lamp", "tagline": "Editorial light for late reading.", "description": "A solid brass desk lamp that pivots where you want it. Warm 2700K bulb included. USB-C power, not a wire tangle.", "price": 189.0, "category": "Home Goods", "tags": ["lighting", "brass", "desk"], "featured": True, "stock": 12, "images": ["https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1513506003901-1e6a229e2d15?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1519710164239-da123dc03ef4?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "cedar-incense-bundle", "name": "Cedar + Smoke Incense", "tagline": "The room gets quieter.", "description": "Hand-rolled Japanese-style incense with cedar, hinoki and a touch of smoke. 40 sticks, ~25 minutes each.", "price": 18.0, "category": "Home Goods", "tags": ["incense", "scent"], "featured": False, "stock": 80, "images": ["https://images.unsplash.com/photo-1602928298849-325cec8771c0?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "hand-blown-vase", "name": "Hand-Blown Glass Vase", "tagline": "An odd shape, on purpose.", "description": "Bubble-glass vase with a slightly off-kilter silhouette. Holds a single stem or a full market bouquet.", "price": 64.0, "category": "Home Goods", "tags": ["glass", "decor"], "featured": False, "stock": 22, "images": ["https://images.unsplash.com/photo-1602928298849-325cec8771c0?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1618220179428-22790b461013?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "olive-wood-board", "name": "Olive Wood Serving Board", "tagline": "Older than your lease.", "description": "Cut from a single piece of olive wood. Every board is a different grain. Food-safe, oil it monthly.", "price": 72.0, "category": "Home Goods", "tags": ["wood", "kitchen"], "featured": False, "stock": 18, "images": ["https://images.unsplash.com/photo-1589985270826-4b7bb135bc9d?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "soy-candle-amber", "name": "Amber Soy Candle", "tagline": "Slow burn. Honest scent.", "description": "Hand-poured soy candle with notes of amber, cedar, and a touch of pepper. Cotton wick, ~50 hour burn. Reusable matte glass jar.", "price": 38.0, "category": "Home Goods", "tags": ["candle", "scent"], "featured": True, "stock": 60, "images": ["https://images.unsplash.com/photo-1602874801007-aa20aae5fd24?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1559181567-c3190ca9959b?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1603006905003-be475563bc59?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "french-press", "name": "Stainless French Press", "tagline": "Mornings, simplified.", "description": "1L double-walled stainless steel French press. Keeps coffee hot for 2 hours. Three-stage filter, no grit.", "price": 84.0, "category": "Home Goods", "tags": ["coffee", "kitchen"], "featured": False, "stock": 32, "images": ["https://images.unsplash.com/photo-1517663154410-bcaa1bb1023c?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "woven-floor-mat", "name": "Hand-Woven Floor Mat", "tagline": "Soft underfoot. Heavy by design.", "description": "Hand-woven jute and cotton runner in warm sand and clay. 60x180cm. Reversible. Vacuum or shake clean.", "price": 128.0, "category": "Home Goods", "tags": ["rug", "textile"], "featured": False, "stock": 14, "images": ["https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "modular-shelf-bracket", "name": "Cast Iron Shelf Brackets (pair)", "tagline": "Honest steel, honest hold.", "description": "Pair of matte black cast iron shelf brackets. Holds up to 35kg per pair. Pre-drilled, screws + wall anchors included.", "price": 48.0, "category": "Home Goods", "tags": ["iron", "shelving", "diy"], "featured": False, "stock": 50, "images": ["https://images.unsplash.com/photo-1503602642458-232111445657?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "linen-throw-pillow", "name": "Stonewashed Linen Pillow", "tagline": "Pre-loved, day one.", "description": "Stonewashed linen throw pillow in clay with a hidden zip. 50x50cm. Insert included. Gets softer with every wash.", "price": 64.0, "category": "Home Goods", "tags": ["linen", "pillow", "textile"], "featured": False, "stock": 26, "images": ["https://images.unsplash.com/photo-1556228720-195a672e8a03?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "knack-tote-everyday", "name": "Everyday Crossbody Tote", "tagline": "Hands free. Head clear.", "description": "Compact waxed canvas crossbody tote with a leather strap and brass hardware. Two interior slip pockets. Holds a paperback, your wallet, and not much else — by design.", "price": 88.0, "compare_at_price": 110.0, "category": "Outdoor", "tags": ["bag", "canvas", "leather"], "featured": True, "stock": 28, "images": ["https://images.unsplash.com/photo-1591561954557-26941169b49e?auto=format&fit=crop&w=1200&q=80"]},

    # Small Objects
    {"slug": "leather-keyring", "name": "Saddle Leather Keyring", "tagline": "Gets nicer the more you use it.", "description": "Vegetable-tanned saddle leather keyring with a solid brass loop. Ages into a warm patina.", "price": 24.0, "category": "Small Objects", "tags": ["leather", "edc"], "featured": False, "stock": 90, "images": ["https://images.unsplash.com/photo-1591561954557-26941169b49e?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "brass-card-holder", "name": "Brass Card Holder", "tagline": "Thin. Heavy. Forever.", "description": "Machined solid brass card holder. Fits 4–8 cards. Develops character the moment it hits your pocket.", "price": 58.0, "category": "Small Objects", "tags": ["brass", "edc", "wallet"], "featured": True, "stock": 36, "images": ["https://images.unsplash.com/photo-1607083206968-13611e3d76db?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "pocket-notebook-3pk", "name": "Pocket Notebook — 3 pack", "tagline": "Dot grid. Warm paper.", "description": "Three pocket notebooks with a warm cream dot-grid paper and a matte clay cover. 64 pages each.", "price": 18.0, "category": "Small Objects", "tags": ["paper", "stationery"], "featured": False, "stock": 110, "images": ["https://images.unsplash.com/photo-1541628263411-bb5d1d0c5cf8?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "ceramic-incense-holder", "name": "Ceramic Incense Holder", "tagline": "A small ritual.", "description": "A tiny sand-glazed ceramic dish with a single pinhole for stick incense. Catches ash, looks good doing it.", "price": 22.0, "category": "Small Objects", "tags": ["ceramic", "incense"], "featured": False, "stock": 70, "images": ["https://images.unsplash.com/photo-1602928298849-325cec8771c0?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "fountain-pen", "name": "Brass Fountain Pen", "tagline": "Writes like it's been waiting for you.", "description": "Solid brass fountain pen with a medium steel nib. Converter + two international cartridges included.", "price": 96.0, "category": "Small Objects", "tags": ["pen", "stationery", "brass"], "featured": False, "stock": 28, "images": ["https://images.unsplash.com/photo-1606767341197-20c6cd1e67de?auto=format&fit=crop&w=1200&q=80"]},

    # Tech
    {"slug": "field-earbuds", "name": "Field Earbuds", "tagline": "ANC that stays out of the way.", "description": "Wireless earbuds with adaptive noise cancelling, 32h total battery, and a USB-C case in matte sand. Built-in transparency mode.", "price": 149.0, "compare_at_price": 179.0, "category": "Tech", "tags": ["audio", "wireless"], "featured": True, "stock": 50, "images": ["https://images.unsplash.com/photo-1606220588913-b3aacb4d2f46?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1572569511254-d8f925fe2cbb?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "mechanical-keypad", "name": "Mechanical Macropad", "tagline": "Six keys. Endless shortcuts.", "description": "6-key low-profile mechanical macropad with hot-swappable switches and a knob. Configurable via web app. USB-C.", "price": 119.0, "category": "Tech", "tags": ["keyboard", "desk"], "featured": False, "stock": 33, "images": ["https://images.unsplash.com/photo-1587829741301-dc798b83add3?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "braided-usbc", "name": "Braided USB-C Cable (2m)", "tagline": "The one you won't replace in 3 months.", "description": "2m braided USB-C to USB-C cable rated for 240W / 40Gbps. Cream-colored weave, machined aluminum ends.", "price": 28.0, "category": "Tech", "tags": ["cable", "desk"], "featured": False, "stock": 200, "images": ["https://images.unsplash.com/photo-1619767886558-efdc259cde1a?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "desk-mat-canvas", "name": "Heavy Canvas Desk Mat", "tagline": "Big. Cushioned. Honest.", "description": "900x400mm heavy canvas desk mat with a soft cork backing. Spill-resistant surface. Ages like good denim.", "price": 48.0, "category": "Tech", "tags": ["desk", "canvas"], "featured": False, "stock": 72, "images": ["https://images.unsplash.com/photo-1593642632823-8f785ba67e45?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "portable-speaker", "name": "Portable Field Speaker", "tagline": "IP67. 18h. Loud enough.", "description": "A dust and water resistant portable speaker with a leather wrist strap and USB-C. Surprisingly loud for its size.", "price": 139.0, "category": "Tech", "tags": ["audio", "outdoor"], "featured": False, "stock": 40, "images": ["https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?auto=format&fit=crop&w=1200&q=80"]},

    # Outdoor
    {"slug": "tote-14oz", "name": "14oz Canvas Tote", "tagline": "The bag that eats other bags.", "description": "Heavy 14oz natural canvas tote with reinforced handles and an inside pocket. Fits a laptop, a loaf of bread, and then some.", "price": 44.0, "category": "Outdoor", "tags": ["tote", "bag", "canvas"], "featured": True, "stock": 85, "images": ["https://images.unsplash.com/photo-1544816155-12df9643f363?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "enamel-mug", "name": "Enamel Camp Mug", "tagline": "Dent it. Love it.", "description": "Speckled enamel camp mug, 12oz. Dishwasher-safe, fire-safe, character-safe.", "price": 16.0, "category": "Outdoor", "tags": ["camp", "mug"], "featured": False, "stock": 130, "images": ["https://images.unsplash.com/photo-1523942839745-7848c839b661?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "wool-blanket-camp", "name": "Heritage Wool Blanket", "tagline": "A weight you'll sleep under.", "description": "Heavy wool blanket with a broken twill weave in ochre + cream. 140x200cm. Wraps a couch or a whole person.", "price": 168.0, "category": "Outdoor", "tags": ["wool", "blanket"], "featured": False, "stock": 20, "images": ["https://images.unsplash.com/photo-1600607687644-c7171b42498f?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "steel-water-bottle", "name": "Insulated Steel Bottle", "tagline": "Cold for 24h. Hot for 12h.", "description": "750ml double-wall stainless steel bottle with a flip-straw lid. Matte clay finish. Leakproof.", "price": 36.0, "category": "Outdoor", "tags": ["bottle", "steel"], "featured": False, "stock": 90, "images": ["https://images.unsplash.com/photo-1602143407151-7111542de6e8?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "folding-field-stool", "name": "Folding Field Stool", "tagline": "Sit anywhere. Pack it flat.", "description": "A compact three-leg folding stool with a waxed canvas seat and solid ash legs. Holds up to 120kg, folds to fit a tote. For long waits, slow dinners, and anywhere there isn't a proper chair.", "price": 68.0, "category": "Outdoor", "tags": ["camp", "seating", "canvas"], "featured": False, "stock": 38, "images": ["https://images.unsplash.com/photo-1504215680853-026ed2a45def?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1506059612708-99d6c258160e?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1551632436-cbf8dd35adfa?auto=format&fit=crop&w=1200&q=80"]},
    {"slug": "pocket-knife", "name": "Every-Carry Pocket Knife", "tagline": "The one you'll actually keep.", "description": "Compact 3-inch drop-point blade with a linen-micarta handle. Liner lock, pocket clip, thumb stud.", "price": 78.0, "category": "Outdoor", "tags": ["edc", "knife"], "featured": False, "stock": 45, "images": ["https://images.unsplash.com/photo-1581093588401-fbb62a02f120?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1562184552-997c461abbe6?auto=format&fit=crop&w=1200&q=80", "https://images.unsplash.com/photo-1519817650390-64a93db51149?auto=format&fit=crop&w=1200&q=80"]},
]


# ─── Shopify-shape adapter ─────────────────────────────────────────────────────
def _build_product(p: Dict[str, Any], idx: int) -> Dict[str, Any]:
    pid = 1000 + idx
    images = [{"src": u, "url": u, "alt": p["name"]} for u in p.get("images", [])]
    featured = images[0] if images else None
    price = float(p["price"])
    cap = p.get("compare_at_price")
    available = bool(p.get("stock", 0) > 0) and p.get("featured", True) is not False
    if p.get("stock", 0) <= 0:
        available = False
    inv = int(p.get("stock", 0))
    handle = p["slug"]
    cat = p["category"]
    variant = {
        "id": pid * 10,
        "title": "Default",
        "price": price,
        "compare_at_price": cap,
        "available": available,
        "sku": f"KD-{handle[:6].upper()}-{pid}",
        "inventory_quantity": inv,
        "barcode": "",
    }
    return {
        "id": pid,
        "title": p["name"],
        "handle": handle,
        "url": f"/products/{handle}",
        "vendor": "KnackDrops",
        "type": cat,
        "category": cat,
        "price": price,
        "compare_at_price": cap,
        "available": available,
        "inventory_quantity": inv,
        "description": p["description"],
        "long_description": p["description"],
        "tagline": p.get("tagline", ""),
        "images": images,
        "featured_image": featured,
        "media": images,
        "media_count": len(images),
        "tags": list(p.get("tags", [])) + (["featured"] if p.get("featured") else []),
        "variants": [variant],
        "selected_or_first_available_variant": variant,
        "selected_variant": variant,
        "first_available_variant": variant,
        "options_with_values": [],
        "options": [],
        "price_min": price,
        "price_max": price,
        "price_varies": False,
        "compare_at_price_min": cap,
        "compare_at_price_max": cap,
        "compare_at_price_varies": False,
        "has_only_default_variant": True,
        "created_at": f"2026-04-{(idx % 28) + 1:02d}T12:00:00Z",
        "published_at": f"2026-04-{(idx % 28) + 1:02d}T12:00:00Z",
        "metafields": {
            "knack": {
                "drop_number": {"value": "001"},
                "tagline": {"value": p.get("tagline", "")},
                "subtitle": {"value": p.get("tagline", "")},
                "ship_by": {"value": "May 21"},
                "total_stock": {"value": inv},
                "specs": {"value": [
                    ["Category", cat],
                    ["Materials", ", ".join(p.get("tags", [])) or "—"],
                    ["Stock", str(inv)],
                ]},
                "tester_notes": {"value": []},
            }
        },
    }


PRODUCTS: List[Dict[str, Any]] = [_build_product(p, i + 1) for i, p in enumerate(SEED_PRODUCTS)]
PRODUCTS_BY_HANDLE: Dict[str, Dict[str, Any]] = {p["handle"]: p for p in PRODUCTS}


# ─── Collections ───────────────────────────────────────────────────────────────
def _build_collection(handle: str, title: str, description: str, products: List[Dict[str, Any]], image: Any = None) -> Dict[str, Any]:
    return {
        "id": 5000 + abs(hash(handle)) % 999,
        "title": title,
        "handle": handle,
        "url": f"/collections/{handle}",
        "description": description,
        "products": products,
        "products_count": len(products),
        "all_products_count": len(products),
        "image": image or (products[0]["featured_image"] if products else None),
        "all_tags": sorted({t for p in products for t in p.get("tags", [])}),
        "metafields": {"knack": {"eyebrow": {"value": "Collection"}}},
    }


CATEGORIES = ["Home Goods", "Small Objects", "Tech", "Outdoor"]
CATEGORY_HANDLES = {c: _handleize(c) for c in CATEGORIES}

CATEGORY_HERO = {
    "Home Goods": "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?auto=format&fit=crop&w=1400&q=80",
    "Small Objects": "https://images.unsplash.com/photo-1607083206968-13611e3d76db?auto=format&fit=crop&w=1400&q=80",
    "Tech": "https://images.unsplash.com/photo-1593642632823-8f785ba67e45?auto=format&fit=crop&w=1400&q=80",
    "Outdoor": "https://images.unsplash.com/photo-1544816155-12df9643f363?auto=format&fit=crop&w=1400&q=80",
}


COLLECTIONS_BY_HANDLE: Dict[str, Dict[str, Any]] = {}
for cat in CATEGORIES:
    handle = CATEGORY_HANDLES[cat]
    coll_products = [p for p in PRODUCTS if p["category"] == cat]
    COLLECTIONS_BY_HANDLE[handle] = _build_collection(
        handle=handle,
        title=cat,
        description=f"Curated {cat.lower()} from this drop. Each piece chosen for how it lives, not how it looks online.",
        products=coll_products,
        image={"src": CATEGORY_HERO[cat], "url": CATEGORY_HERO[cat], "alt": cat},
    )


# Featured drop (DROP_001) — pulls all products that are featured + first 8 to ensure a full grid
FEATURED_PRODUCTS = [p for p in PRODUCTS if "featured" in p["tags"]]
if len(FEATURED_PRODUCTS) < 8:
    FEATURED_PRODUCTS = FEATURED_PRODUCTS + [p for p in PRODUCTS if p not in FEATURED_PRODUCTS][: 8 - len(FEATURED_PRODUCTS)]

DROP_001 = _build_collection(
    handle="drop-001",
    title=DEFAULT_DROP["title"].title(),
    description=DEFAULT_DROP["tagline"],
    products=FEATURED_PRODUCTS,
    image={"src": DEFAULT_DROP["hero_image"], "url": DEFAULT_DROP["hero_image"], "alt": DEFAULT_DROP["title"]},
)
COLLECTIONS_BY_HANDLE["drop-001"] = DROP_001

ALL_COLLECTION = _build_collection(
    handle="all",
    title="Everything, no niche.",
    description="The whole drop. Filter by category, search by name, or just scroll.",
    products=PRODUCTS,
)
COLLECTIONS_BY_HANDLE["all"] = ALL_COLLECTION

COLLECTIONS_LIST: List[Dict[str, Any]] = [DROP_001] + [COLLECTIONS_BY_HANDLE[CATEGORY_HANDLES[c]] for c in CATEGORIES]


# ─── Mock customer (for account/orders/addresses templates) ────────────────────
MOCK_CUSTOMER = {
    "id": 9001,
    "first_name": "Jordan",
    "last_name": "Lane",
    "name": "Jordan Lane",
    "email": "jordan@knackdrops.com",
    "accepts_marketing": True,
    "tax_exempt": False,
    "addresses_count": 1,
    "orders_count": 2,
    "default_address": {
        "first_name": "Jordan",
        "last_name": "Lane",
        "street": "12 Field St",
        "address1": "12 Field St",
        "city": "Brooklyn",
        "province": "NY",
        "zip": "11201",
        "country": "United States",
        "phone": "+1 555 0144",
        "default?": True,
    },
    "addresses": [
        {
            "first_name": "Jordan",
            "last_name": "Lane",
            "street": "12 Field St",
            "address1": "12 Field St",
            "city": "Brooklyn",
            "province": "NY",
            "zip": "11201",
            "country": "United States",
            "phone": "+1 555 0144",
            "default?": True,
        }
    ],
    "new_address": {},
    "orders": [
        {
            "id": 7001,
            "name": "1042",
            "customer_url": "/account/orders/7001",
            "created_at": "2026-04-12T18:30:00Z",
            "financial_status": "paid",
            "fulfillment_status": "fulfilled",
            "subtotal_price": 116.0,
            "shipping_price": 0,
            "total_price": 116.0,
            "line_items": [
                {"title": "Stoneware Morning Mug", "variant_title": "Default", "quantity": 1, "price": 32.0, "line_price": 32.0, "image": "https://images.unsplash.com/photo-1514228742587-6b1558fcca3d?auto=format&fit=crop&w=200&q=80"},
                {"title": "Amber Soy Candle", "variant_title": "Default", "quantity": 2, "price": 38.0, "line_price": 76.0, "image": "https://images.unsplash.com/photo-1602874801007-aa20aae5fd24?auto=format&fit=crop&w=200&q=80"},
            ],
        },
        {
            "id": 7002,
            "name": "1058",
            "customer_url": "/account/orders/7002",
            "created_at": "2026-04-26T11:05:00Z",
            "financial_status": "paid",
            "fulfillment_status": "in_transit",
            "subtotal_price": 149.0,
            "shipping_price": 0,
            "total_price": 149.0,
            "line_items": [
                {"title": "Field Earbuds", "variant_title": "Default", "quantity": 1, "price": 149.0, "line_price": 149.0, "image": "https://images.unsplash.com/photo-1606220588913-b3aacb4d2f46?auto=format&fit=crop&w=200&q=80"},
            ],
        },
    ],
}


# ─── Mock blog/articles ────────────────────────────────────────────────────────
BLOG = {
    "title": "Journal",
    "url": "/blogs/journal",
    "articles": [
        {
            "id": 8001,
            "title": "Why Drop 001",
            "url": "/blogs/journal/why-drop-001",
            "published_at": "2026-04-21T00:00:00Z",
            "author": "KnackDrops Team",
            "excerpt_or_content": "Notes from the maker visits — and why we picked these objects first.",
            "content": "<p>The first drop is a small edit of objects we visited the makers for. Here are the notes from those visits.</p><p>Made by hand, kept by people who use them.</p>",
            "image": {"src": "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?auto=format&fit=crop&w=1400&q=80"},
        },
        {
            "id": 8002,
            "title": "Buying less, keeping more",
            "url": "/blogs/journal/keeping-more",
            "published_at": "2026-04-12T00:00:00Z",
            "author": "KnackDrops Team",
            "excerpt_or_content": "On the math of fewer, better things.",
            "content": "<p>The math is simple — fewer, better things last longer, age better, and cost less over time.</p>",
            "image": {"src": "https://images.unsplash.com/photo-1607083206968-13611e3d76db?auto=format&fit=crop&w=1400&q=80"},
        },
    ],
}
ARTICLE = BLOG["articles"][0]
