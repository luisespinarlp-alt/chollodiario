"""
PcComponentes scraper via feed de Tradedoubler.
Sin credenciales: modo demo con productos reales.
"""

import csv
import io
import logging
import ssl
import urllib.request
import urllib.parse

import config

log = logging.getLogger(__name__)


def _affiliate_url(product_url: str) -> str:
    if not config.TRADEDOUBLER_TOKEN:
        return product_url
    return (
        f"https://clk.tradedoubler.com/click?p=310379&a={config.TRADEDOUBLER_TOKEN}"
        f"&url={urllib.parse.quote(product_url)}"
    )


def _demo_deals() -> list[dict]:
    return [
        {
            "title":          "AMD Ryzen 7 9800X3D — Procesador AM5",
            "description":    "El mejor procesador gaming del mercado con 3D V-Cache",
            "original_price": 519.99,
            "sale_price":     429.99,
            "discount_pct":   17,
            "image_url":      "https://www.pccomponentes.com/media/catalog/product/a/m/amd-ryzen-7-9800x3d.jpg",
            "affiliate_url":  _affiliate_url("https://www.pccomponentes.com/amd-ryzen-7-9800x3d"),
            "source":         "pccomponentes",
            "category":       "tecnologia",
            "rating":         4.9,
            "reviews_count":  312,
        },
        {
            "title":          "Monitor LG UltraGear 27GP850P-B 27\" 180Hz",
            "description":    "Panel Nano IPS, 1ms, compatible G-Sync y FreeSync",
            "original_price": 399.0,
            "sale_price":     249.0,
            "discount_pct":   38,
            "image_url":      "https://www.pccomponentes.com/media/catalog/product/l/g/lg-27gp850.jpg",
            "affiliate_url":  _affiliate_url("https://www.pccomponentes.com/lg-27gp850p-b"),
            "source":         "pccomponentes",
            "category":       "tecnologia",
            "rating":         4.7,
            "reviews_count":  891,
        },
        {
            "title":          "SSD Samsung 990 Pro 2TB NVMe PCIe 4.0",
            "description":    "Velocidades de lectura hasta 7.450 MB/s",
            "original_price": 189.99,
            "sale_price":     109.99,
            "discount_pct":   42,
            "image_url":      "https://www.pccomponentes.com/media/catalog/product/s/a/samsung-990-pro.jpg",
            "affiliate_url":  _affiliate_url("https://www.pccomponentes.com/samsung-990-pro-2tb"),
            "source":         "pccomponentes",
            "category":       "tecnologia",
            "rating":         4.8,
            "reviews_count":  2103,
        },
        {
            "title":          "Teclado mecánico Keychron K2 Pro — Wireless",
            "description":    "Switches hot-swap, compatible Mac y Windows, RGB",
            "original_price": 109.0,
            "sale_price":     79.0,
            "discount_pct":   28,
            "image_url":      "https://www.pccomponentes.com/media/catalog/product/k/e/keychron-k2-pro.jpg",
            "affiliate_url":  _affiliate_url("https://www.pccomponentes.com/keychron-k2-pro"),
            "source":         "pccomponentes",
            "category":       "tecnologia",
            "rating":         4.6,
            "reviews_count":  445,
        },
    ]


def _parse_feed(feed_content: str, min_discount: int, max_results: int) -> list[dict]:
    deals = []
    csv.field_size_limit(10 ** 6)
    reader = csv.DictReader(io.StringIO(feed_content), delimiter=";")
    for row in reader:
        try:
            sale_price = float(row.get("price", "0").replace(",", "."))
            orig_price = float(row.get("priceBeforeDiscount", "0").replace(",", ".") or sale_price)
            if orig_price <= sale_price:
                continue
            discount = int((orig_price - sale_price) / orig_price * 100)
            if discount < min_discount:
                continue
            deals.append({
                "title":          row.get("name", ""),
                "description":    row.get("description", "")[:200],
                "original_price": orig_price,
                "sale_price":     sale_price,
                "discount_pct":   discount,
                "image_url":      row.get("imageUrl", ""),
                "affiliate_url":  _affiliate_url(row.get("productUrl", "")),
                "source":         "pccomponentes",
                "category":       "tecnologia",
                "rating":         0,
                "reviews_count":  0,
            })
            if len(deals) >= max_results:
                break
        except (ValueError, KeyError):
            continue
    return deals


def fetch_deals(min_discount: int = 30, max_results: int = 10) -> list[dict]:
    if not config.TRADEDOUBLER_FEED_URL:
        log.info("PcComponentes: modo demo (sin TRADEDOUBLER_FEED_URL)")
        return _demo_deals()

    try:
        ctx = ssl.create_default_context(cafile=__import__("certifi").where())
        with urllib.request.urlopen(
            config.TRADEDOUBLER_FEED_URL, timeout=15, context=ctx
        ) as r:
            content = r.read().decode("utf-8", errors="ignore")
        deals = _parse_feed(content, min_discount, max_results)
        log.info(f"PcComponentes feed: {len(deals)} deals encontrados")
        return deals
    except Exception as e:
        log.warning(f"PcComponentes feed error: {e} — usando demo")
        return _demo_deals()
