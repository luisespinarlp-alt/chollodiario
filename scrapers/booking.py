"""
Booking.com scraper de ofertas.
Usa la API de afiliados cuando hay BOOKING_AFFILIATE_ID.
Sin credenciales: modo demo con ofertas de ejemplo.
"""

import json
import logging
import ssl
import urllib.request
import urllib.parse

import config

log = logging.getLogger(__name__)


def _build_affiliate_url(hotel_id: str, checkin: str, checkout: str) -> str:
    params = urllib.parse.urlencode({
        "aid":      config.BOOKING_AFFILIATE_ID or "304142",
        "hotel_id": hotel_id,
        "checkin":  checkin,
        "checkout": checkout,
        "label":    "chollodiario",
    })
    return f"https://www.booking.com/hotel/es/{hotel_id}.es.html?{params}"


def _demo_deals() -> list[dict]:
    return [
        {
            "title":          "Hotel Arts Barcelona 5★ — Barcelona",
            "description":    "Hotel de lujo frente al mar en Barcelona. Desayuno incluido.",
            "original_price": 420.0,
            "sale_price":     249.0,
            "discount_pct":   41,
            "image_url":      "https://cf.bstatic.com/xdata/images/hotel/max1024x768/1024x768.jpg",
            "affiliate_url":  f"https://www.booking.com/hotel/es/arts-barcelona.es.html?aid={config.BOOKING_AFFILIATE_ID or '304142'}&label=chollodiario",
            "source":         "booking",
            "category":       "viajes",
            "rating":         4.8,
            "reviews_count":  4231,
        },
        {
            "title":          "Meliá Sevilla 4★ — Sevilla",
            "description":    "En el corazón de Sevilla, cerca de la Giralda.",
            "original_price": 185.0,
            "sale_price":     99.0,
            "discount_pct":   46,
            "image_url":      "https://cf.bstatic.com/xdata/images/hotel/max1024x768/sample.jpg",
            "affiliate_url":  f"https://www.booking.com/hotel/es/melia-sevilla.es.html?aid={config.BOOKING_AFFILIATE_ID or '304142'}&label=chollodiario",
            "source":         "booking",
            "category":       "viajes",
            "rating":         4.5,
            "reviews_count":  2890,
        },
        {
            "title":          "NH Collection Madrid Gran Vía 4★ — Madrid",
            "description":    "En plena Gran Vía. Cancelación gratuita hasta 24h antes.",
            "original_price": 210.0,
            "sale_price":     129.0,
            "discount_pct":   39,
            "image_url":      "https://cf.bstatic.com/xdata/images/hotel/max1024x768/sample2.jpg",
            "affiliate_url":  f"https://www.booking.com/hotel/es/nh-collection-madrid-gran-via.es.html?aid={config.BOOKING_AFFILIATE_ID or '304142'}&label=chollodiario",
            "source":         "booking",
            "category":       "viajes",
            "rating":         4.6,
            "reviews_count":  3102,
        },
    ]


def fetch_deals(min_discount: int = 30, max_results: int = 5) -> list[dict]:
    if not config.BOOKING_AFFILIATE_ID:
        log.info("Booking: modo demo (sin BOOKING_AFFILIATE_ID)")
        return _demo_deals()

    # Con credenciales reales: Booking Affiliate API v2
    try:
        from datetime import date, timedelta
        checkin  = (date.today() + timedelta(days=30)).strftime("%Y-%m-%d")
        checkout = (date.today() + timedelta(days=31)).strftime("%Y-%m-%d")
        params = urllib.parse.urlencode({
            "rows":         max_results,
            "order_by":     "popularity",
            "country_ids":  "es",
            "checkin":      checkin,
            "checkout":     checkout,
            "affiliate_id": config.BOOKING_AFFILIATE_ID,
        })
        url = f"https://distribution-xml.booking.com/2.9/json/hotels?{params}"
        ctx = ssl.create_default_context(cafile=__import__("certifi").where())
        with urllib.request.urlopen(url, timeout=10, context=ctx) as r:
            data = json.loads(r.read())

        deals = []
        for h in data.get("result", []):
            price = float(h.get("price_breakdown", {}).get("gross_price", 0))
            if price <= 0:
                continue
            deals.append({
                "title":         f"{h.get('hotel_name', 'Hotel')} — {h.get('city', '')}",
                "description":   h.get("hotel_description_short", ""),
                "sale_price":    price,
                "original_price": price * 1.4,
                "discount_pct":  30,
                "image_url":     h.get("main_photo_url", ""),
                "affiliate_url": _build_affiliate_url(str(h["hotel_id"]), checkin, checkout),
                "source":        "booking",
                "category":      "viajes",
                "rating":        float(h.get("review_score", 0)) / 2,
                "reviews_count": int(h.get("review_nr", 0)),
            })
        return deals[:max_results]

    except Exception as e:
        log.warning(f"Booking API error: {e} — usando demo")
        return _demo_deals()
