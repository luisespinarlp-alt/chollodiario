"""
Bot orquestador de ChollosDiario.
Busca ofertas cada hora, las guarda en la BD y publica en Telegram.
"""

import logging
import time
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler
import os

import config
import database
import publisher
from scrapers import amazon, booking, pccomponentes, chollometro

# ── Logging ────────────────────────────────────────────────────
_log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot.log")
_handler  = TimedRotatingFileHandler(_log_path, when="W0", backupCount=4, encoding="utf-8")
_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
logging.basicConfig(level=logging.INFO, handlers=[_handler])
log = logging.getLogger(__name__)


def fetch_and_store() -> int:
    """Busca ofertas en todas las fuentes y las almacena en la BD."""
    new_deals = 0

    sources = [
        ("Chollometro",    chollometro.fetch_deals,     config.MIN_DISCOUNT_PCT, config.MAX_DEALS_PER_RUN),
        ("Amazon",         amazon.fetch_deals,          config.MIN_DISCOUNT_PCT, config.MAX_DEALS_PER_RUN),
        ("Booking",        booking.fetch_deals,         20,                      5),
        ("PcComponentes",  pccomponentes.fetch_deals,   config.MIN_DISCOUNT_PCT, config.MAX_DEALS_PER_RUN),
    ]

    for name, fetcher, min_disc, max_res in sources:
        try:
            deals = fetcher(min_discount=min_disc, max_results=max_res)
            for deal in deals:
                if database.deal_exists(deal["affiliate_url"]):
                    continue
                if deal.get("rating", 5) < config.MIN_RATING and deal.get("reviews_count", 0) > 10:
                    continue
                database.add_deal(deal)
                new_deals += 1
            log.info(f"{name}: {len(deals)} deals encontrados, {new_deals} nuevos total")
        except Exception as e:
            log.error(f"{name} scraper error: {e}")

    return new_deals


def run_once():
    """Un ciclo completo: buscar + guardar + publicar."""
    log.info("─" * 50)
    log.info(f"Ciclo iniciado — {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    # Desactivar deals caducados
    database.deactivate_old_deals(config.DEAL_EXPIRY_HOURS)

    # Buscar y guardar nuevas ofertas
    new = fetch_and_store()
    log.info(f"Deals nuevos guardados: {new}")

    # Publicar en Telegram los pendientes
    published = publisher.publish_pending(max_per_run=3)
    log.info(f"Publicados en Telegram: {published}")

    stats = database.get_stats()
    log.info(f"BD: {stats['total']} deals activos ({stats['today']} hoy)")


def run():
    """Bucle continuo — ejecuta run_once cada BOT_INTERVAL_SEC."""
    log.info("🚀 ChollosDiario Bot arrancado")
    database.init_db()

    while True:
        try:
            run_once()
        except Exception as e:
            log.error(f"Error inesperado en run_once: {e}")
        log.info(f"Próxima búsqueda en {config.BOT_INTERVAL_SEC // 60} min")
        time.sleep(config.BOT_INTERVAL_SEC)


if __name__ == "__main__":
    run()
