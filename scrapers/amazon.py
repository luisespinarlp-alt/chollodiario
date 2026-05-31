"""
Amazon scraper — dos modos:
  1. PA-API 5.0 (oficial) cuando hay credenciales en .env
  2. Demo mode con productos reales hardcodeados para probar sin API
"""

import hmac
import hashlib
import json
import logging
import time
import urllib.request
import ssl
from datetime import datetime, timezone

import config

log = logging.getLogger(__name__)

# Categorías de búsqueda Amazon → categoría interna
SEARCH_MAP = [
    ("Electronics",      "tecnologia"),
    ("Computers",        "tecnologia"),
    ("VideoGames",       "gaming"),
    ("HomeAndKitchen",   "hogar"),
    ("Apparel",          "moda"),
]


def _sign(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _make_signing_key(secret: str, date: str, region: str, service: str) -> bytes:
    k_date    = _sign(("AWS4" + secret).encode("utf-8"), date)
    k_region  = _sign(k_date, region)
    k_service = _sign(k_region, service)
    return _sign(k_service, "aws4_request")


def _pa_api_request(payload: dict) -> dict | None:
    """Llama a la PA-API 5.0 con firma AWS4."""
    if not config.AMAZON_ACCESS_KEY or not config.AMAZON_SECRET_KEY:
        return None

    now        = datetime.now(timezone.utc)
    date_str   = now.strftime("%Y%m%d")
    datetime_str = now.strftime("%Y%m%dT%H%M%SZ")
    host       = config.AMAZON_HOST
    path       = "/paapi5/searchitems"
    region     = config.AMAZON_REGION
    service    = "ProductAdvertisingAPI"

    body       = json.dumps(payload).encode("utf-8")
    body_hash  = hashlib.sha256(body).hexdigest()

    headers_to_sign = f"content-encoding\ncontent-type\nhost\nx-amz-date\nx-amz-target\n"
    signed_headers  = "content-encoding;content-type;host;x-amz-date;x-amz-target"

    canonical = "\n".join([
        "POST", path, "",
        "content-encoding:amz-1.0",
        "content-type:application/json; charset=utf-8",
        f"host:{host}",
        f"x-amz-date:{datetime_str}",
        "x-amz-target:com.amazon.paapi5.v1.ProductAdvertisingAPIv1.SearchItems",
        "", signed_headers, body_hash,
    ])

    scope         = f"{date_str}/{region}/{service}/aws4_request"
    string_to_sign = f"AWS4-HMAC-SHA256\n{datetime_str}\n{scope}\n{hashlib.sha256(canonical.encode()).hexdigest()}"
    signing_key   = _make_signing_key(config.AMAZON_SECRET_KEY, date_str, region, service)
    signature     = hmac.new(signing_key, string_to_sign.encode(), hashlib.sha256).hexdigest()

    auth = (
        f"AWS4-HMAC-SHA256 Credential={config.AMAZON_ACCESS_KEY}/{scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )

    req = urllib.request.Request(
        f"https://{host}{path}",
        data=body,
        headers={
            "content-encoding": "amz-1.0",
            "content-type":     "application/json; charset=utf-8",
            "host":             host,
            "x-amz-date":      datetime_str,
            "x-amz-target":    "com.amazon.paapi5.v1.ProductAdvertisingAPIv1.SearchItems",
            "Authorization":   auth,
        },
        method="POST",
    )
    ctx = ssl.create_default_context(cafile=__import__("certifi").where())
    try:
        with urllib.request.urlopen(req, timeout=10, context=ctx) as r:
            return json.loads(r.read())
    except Exception as e:
        log.warning(f"Amazon PA-API error: {e}")
        return None


def _parse_items(response: dict, category: str, min_discount: int) -> list[dict]:
    deals = []
    items = response.get("SearchResult", {}).get("Items", [])
    for item in items:
        try:
            title = item["ItemInfo"]["Title"]["DisplayValue"]
            offers = item.get("Offers", {}).get("Listings", [])
            if not offers:
                continue
            offer       = offers[0]
            sale_price  = float(offer["Price"]["Amount"])
            orig        = offer.get("SavingBasis", {}).get("Amount")
            orig_price  = float(orig) if orig else None
            if orig_price and orig_price > sale_price:
                discount = int((orig_price - sale_price) / orig_price * 100)
            else:
                discount = 0
            if discount < min_discount:
                continue
            image = (item.get("Images", {})
                        .get("Primary", {})
                        .get("Large", {})
                        .get("URL", ""))
            rating = float(
                item.get("CustomerReviews", {}).get("StarRating", {}).get("Value", 0)
            )
            reviews = int(
                item.get("CustomerReviews", {}).get("Count", 0)
            )
            asin = item["ASIN"]
            url  = (f"https://www.amazon.es/dp/{asin}"
                    f"?tag={config.AMAZON_PARTNER_TAG}")
            deals.append({
                "title":          title,
                "original_price": orig_price,
                "sale_price":     sale_price,
                "discount_pct":   discount,
                "image_url":      image,
                "affiliate_url":  url,
                "source":         "amazon",
                "category":       category,
                "rating":         rating,
                "reviews_count":  reviews,
            })
        except (KeyError, TypeError, ValueError):
            continue
    return deals


def _demo_deals() -> list[dict]:
    """Productos de demo para probar sin claves de API."""
    return [
        {
            "title":          "Auriculares Sony WH-1000XM5 Cancelación de ruido",
            "description":    "Los mejores auriculares con cancelación de ruido del mercado",
            "original_price": 279.0,
            "sale_price":     159.0,
            "discount_pct":   43,
            "image_url":      "https://m.media-amazon.com/images/I/61oqNlEfpIL._AC_SX679_.jpg",
            "affiliate_url":  f"https://www.amazon.es/dp/B09XS7JWHH?tag={config.AMAZON_PARTNER_TAG}",
            "source":         "amazon",
            "category":       "tecnologia",
            "rating":         4.6,
            "reviews_count":  2847,
        },
        {
            "title":          "Kindle Paperwhite 16 GB, luz cálida ajustable",
            "description":    "El Kindle más avanzado, resistente al agua",
            "original_price": 159.99,
            "sale_price":     89.99,
            "discount_pct":   44,
            "image_url":      "https://m.media-amazon.com/images/I/61jFozyWvCL._AC_SX679_.jpg",
            "affiliate_url":  f"https://www.amazon.es/dp/B09TMF6742?tag={config.AMAZON_PARTNER_TAG}",
            "source":         "amazon",
            "category":       "tecnologia",
            "rating":         4.8,
            "reviews_count":  15234,
        },
        {
            "title":          "Robot Aspirador Roomba Combo j5+",
            "description":    "Aspira y friega, vaciado automático incluido",
            "original_price": 799.0,
            "sale_price":     399.0,
            "discount_pct":   50,
            "image_url":      "https://m.media-amazon.com/images/I/71dZBBFfGLL._AC_SX679_.jpg",
            "affiliate_url":  f"https://www.amazon.es/dp/B09X5NKRC5?tag={config.AMAZON_PARTNER_TAG}",
            "source":         "amazon",
            "category":       "hogar",
            "rating":         4.3,
            "reviews_count":  892,
        },
        {
            "title":          "PlayStation 5 Slim Digital Edition",
            "description":    "La consola de nueva generación de Sony",
            "original_price": 449.99,
            "sale_price":     349.99,
            "discount_pct":   22,
            "image_url":      "https://m.media-amazon.com/images/I/51GtDrA0seL._AC_SX679_.jpg",
            "affiliate_url":  f"https://www.amazon.es/dp/B0CL61F39H?tag={config.AMAZON_PARTNER_TAG}",
            "source":         "amazon",
            "category":       "gaming",
            "rating":         4.7,
            "reviews_count":  3421,
        },
        {
            "title":          "Cafetera Nespresso Vertuo Pop",
            "description":    "Cápsulas Vertuo, centrifugación única",
            "original_price": 129.0,
            "sale_price":     59.99,
            "discount_pct":   54,
            "image_url":      "https://m.media-amazon.com/images/I/71QRXJZ-XqL._AC_SX679_.jpg",
            "affiliate_url":  f"https://www.amazon.es/dp/B0BL4VM4DS?tag={config.AMAZON_PARTNER_TAG}",
            "source":         "amazon",
            "category":       "hogar",
            "rating":         4.5,
            "reviews_count":  1203,
        },
    ]


def fetch_deals(min_discount: int = 30, max_results: int = 10) -> list[dict]:
    """Punto de entrada principal. Usa PA-API si hay claves, si no modo demo."""
    if not config.AMAZON_ACCESS_KEY:
        log.info("Amazon: modo demo (sin claves PA-API)")
        return _demo_deals()

    all_deals = []
    for node, category in SEARCH_MAP:
        if len(all_deals) >= max_results:
            break
        payload = {
            "PartnerTag":    config.AMAZON_PARTNER_TAG,
            "PartnerType":   "Associates",
            "Marketplace":   "www.amazon.es",
            "SearchIndex":   node,
            "Keywords":      "oferta",
            "ItemCount":     5,
            "Resources": [
                "ItemInfo.Title",
                "Offers.Listings.Price",
                "Offers.Listings.SavingBasis",
                "Images.Primary.Large",
                "CustomerReviews.Count",
                "CustomerReviews.StarRating",
            ],
        }
        response = _pa_api_request(payload)
        if response:
            deals = _parse_items(response, category, min_discount)
            all_deals.extend(deals)
            log.info(f"Amazon [{node}]: {len(deals)} deals encontrados")
        time.sleep(1)

    return all_deals[:max_results]
