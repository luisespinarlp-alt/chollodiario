"""
Chollometro RSS scraper — filtra ofertas de Amazon y construye
links de afiliado con el tag del partner.
"""

import logging
import re
import ssl
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import certifi

import config

log = logging.getLogger(__name__)

_RSS_URL  = "https://www.chollometro.com/rss"
_UA       = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
_NS       = {
    "media":   "http://search.yahoo.com/mrss/",
    "pepper":  "http://www.pepper.com/rss",
    "content": "http://purl.org/rss/1.0/modules/content/",
}

CATEGORY_MAP = {
    "electrónica":       "tecnologia",
    "electronica":       "tecnologia",
    "informática":       "tecnologia",
    "informatica":       "tecnologia",
    "videojuegos":       "gaming",
    "gaming":            "gaming",
    "hogar":             "hogar",
    "jardín":            "hogar",
    "moda":              "moda",
    "ropa":              "moda",
    "deportes":          "general",
    "viajes":            "viajes",
    "salud":             "general",
    "alimentación":      "general",
    "alimentacion":      "general",
}


def _map_category(raw: str) -> str:
    raw_lower = raw.lower()
    for key, cat in CATEGORY_MAP.items():
        if key in raw_lower:
            return cat
    return "general"


def _parse_price(price_str: str) -> float | None:
    """Convierte '67,99€' → 67.99"""
    try:
        cleaned = re.sub(r"[^\d,\.]", "", price_str).replace(",", ".")
        return round(float(cleaned), 2)
    except (ValueError, AttributeError):
        return None


def _affiliate_url(title: str) -> str:
    query = urllib.parse.quote_plus(title[:100])
    return f"https://www.amazon.es/s?k={query}&tag={config.AMAZON_PARTNER_TAG}"


def fetch_deals(min_discount: int = 20, max_results: int = 10) -> list[dict]:
    ctx = ssl.create_default_context(cafile=certifi.where())
    req = urllib.request.Request(_RSS_URL, headers={"User-Agent": _UA})
    try:
        with urllib.request.urlopen(req, timeout=10, context=ctx) as r:
            content = r.read().decode("utf-8", errors="ignore")
    except Exception as e:
        log.warning(f"Chollometro RSS error: {e}")
        return []

    try:
        root = ET.fromstring(content)
    except ET.ParseError as e:
        log.warning(f"Chollometro RSS parse error: {e}")
        return []

    deals = []
    for item in root.findall(".//item"):
        if len(deals) >= max_results:
            break

        merchant = item.find("pepper:merchant", _NS)
        if merchant is None or merchant.get("name", "").lower() != "amazon":
            continue

        price_str = merchant.get("price", "")
        sale_price = _parse_price(price_str)
        if not sale_price:
            continue

        title = item.findtext("title", "").strip()
        if not title:
            continue

        raw_cat  = item.findtext("category", "general")
        category = _map_category(raw_cat)

        img_el = item.find("media:content", _NS) or item.find("media:thumbnail", _NS)
        image_url = img_el.get("url", "") if img_el is not None else ""

        # Precio original: intentar extraer del description (formato "Antes: X€")
        desc = item.findtext("description", "")
        orig_match = re.search(r"[Aa]ntes[:\s]+([0-9]+[,\.][0-9]+)\s*€", desc)
        original_price = _parse_price(orig_match.group(1)) if orig_match else None

        if original_price and original_price > sale_price:
            discount_pct = int((original_price - sale_price) / original_price * 100)
        else:
            discount_pct = 0

        if discount_pct < min_discount and not original_price:
            discount_pct = 0

        deals.append({
            "title":          title,
            "description":    "",
            "original_price": original_price,
            "sale_price":     sale_price,
            "discount_pct":   discount_pct,
            "image_url":      image_url,
            "affiliate_url":  _affiliate_url(title),
            "source":         "amazon",
            "category":       category,
            "rating":         0.0,
            "reviews_count":  0,
        })

    log.info(f"Chollometro: {len(deals)} deals de Amazon encontrados")
    return deals
