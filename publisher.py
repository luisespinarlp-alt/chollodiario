"""
Publicador automático de chollos en Telegram.
"""

import json
import logging
import ssl
import time
import urllib.request

import config
import database

log = logging.getLogger(__name__)

SOURCE_EMOJI = {
    "amazon":        "🛒",
    "booking":       "✈️",
    "pccomponentes": "💻",
}

CATEGORY_EMOJI = {
    "tecnologia": "💻",
    "viajes":     "✈️",
    "moda":       "👗",
    "hogar":      "🏠",
    "gaming":     "🎮",
    "general":    "🛍️",
}


def _format_message(deal: dict) -> str:
    src_emoji  = SOURCE_EMOJI.get(deal["source"], "🛍️")
    cat_emoji  = CATEGORY_EMOJI.get(deal["category"], "🛍️")
    discount   = deal.get("discount_pct", 0)
    orig       = deal.get("original_price")
    sale       = deal["sale_price"]
    rating     = deal.get("rating", 0)
    reviews    = deal.get("reviews_count", 0)
    url        = deal["affiliate_url"]
    web_url    = f"{config.BASE_URL}/deal/{deal.get('id', '')}"

    stars = ""
    if rating >= 4.5:
        stars = f"⭐ {rating}/5"
        if reviews:
            stars += f" ({reviews:,} reseñas)"

    price_line = f"🏷️ Ahora: *€{sale:.2f}*"
    if orig and orig > sale:
        saving = orig - sale
        price_line = (
            f"💰 Antes: ~~€{orig:.2f}~~\n"
            f"🏷️ Ahora: *€{sale:.2f}* (-{discount}%)\n"
            f"💸 Ahorras: *€{saving:.2f}*"
        )

    lines = [
        f"{src_emoji} *CHOLLO {cat_emoji}*",
        "",
        f"*{deal['title']}*",
    ]
    if stars:
        lines.append(stars)
    lines += [
        "",
        price_line,
        "",
        f"👉 [Ver oferta]({url})",
        f"🌐 [Más chollos]({web_url})",
        "",
        f"📢 @chollodiario",
    ]
    return "\n".join(lines)


def _send_telegram(text: str, image_url: str = "") -> bool:
    if not config.TELEGRAM_BOT_TOKEN:
        log.info(f"[TELEGRAM DEMO]\n{text}")
        return True

    token      = config.TELEGRAM_BOT_TOKEN
    channel    = config.TELEGRAM_CHANNEL_ID
    ctx        = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode    = ssl.CERT_NONE

    try:
        if image_url:
            payload = json.dumps({
                "chat_id":    channel,
                "photo":      image_url,
                "caption":    text,
                "parse_mode": "Markdown",
            }).encode()
            endpoint = f"https://api.telegram.org/bot{token}/sendPhoto"
        else:
            payload = json.dumps({
                "chat_id":              channel,
                "text":                 text,
                "parse_mode":           "Markdown",
                "disable_web_page_preview": False,
            }).encode()
            endpoint = f"https://api.telegram.org/bot{token}/sendMessage"

        req = urllib.request.Request(
            endpoint, data=payload,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=10, context=ctx) as r:
            result = json.loads(r.read())
            return result.get("ok", False)
    except Exception as e:
        log.warning(f"Telegram send error: {e}")
        return False


def publish_pending(max_per_run: int = 3) -> int:
    """Publica hasta max_per_run deals pendientes en Telegram."""
    pending = database.get_unpublished_deals()
    if not pending:
        log.info("Telegram: no hay deals pendientes de publicar")
        return 0

    published = 0
    for deal in pending[:max_per_run]:
        msg     = _format_message(deal)
        success = _send_telegram(msg, deal.get("image_url", ""))
        if success:
            database.mark_published_telegram(deal["id"])
            published += 1
            log.info(f"✅ Publicado en Telegram: {deal['title'][:50]}...")
            time.sleep(3)
        else:
            log.warning(f"❌ Error publicando: {deal['title'][:50]}")

    return published


def publish_deal(deal: dict) -> bool:
    """Publica un deal concreto inmediatamente."""
    msg = _format_message(deal)
    return _send_telegram(msg, deal.get("image_url", ""))
