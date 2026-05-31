"""
ChollosDiario — Web Flask
"""

import os
from flask import Flask, render_template, abort, request

import config
import database

app = Flask(__name__)
app.secret_key = config.FLASK_SECRET_KEY

database.init_db()

# En Vercel (serverless) no hay bot corriendo — sembramos deals demo al arrancar
if os.getenv("VERCEL") == "1" and database.get_stats()["total"] == 0:
    from scrapers import amazon, booking, pccomponentes
    for deal in amazon.fetch_deals() + booking.fetch_deals() + pccomponentes.fetch_deals():
        if not database.deal_exists(deal["affiliate_url"]):
            database.add_deal(deal)


def _enrich(deals: list) -> list:
    """Añade campos calculados a cada deal para los templates."""
    for d in deals:
        if d.get("original_price") and d["original_price"] > d["sale_price"]:
            d["saving"] = round(d["original_price"] - d["sale_price"], 2)
        else:
            d["saving"] = 0
        d["stars"] = round(d.get("rating", 0) * 2) / 2  # redondear a 0.5
    return deals


@app.route("/")
def index():
    deals       = _enrich(database.get_deals(limit=60))
    flash_deals = _enrich(database.get_flash_deals(limit=6))
    top_deals   = _enrich(database.get_top_deals(limit=3))
    stats       = database.get_stats()
    return render_template("index.html",
                           deals=deals,
                           flash_deals=flash_deals,
                           top_deals=top_deals,
                           stats=stats,
                           active_cat="todos",
                           categories=config.CATEGORIES)


@app.route("/categoria/<cat>")
def category(cat: str):
    if cat not in config.CATEGORIES:
        abort(404)
    deals = _enrich(database.get_deals(category=cat, limit=60))
    stats = database.get_stats()
    return render_template("index.html",
                           deals=deals,
                           flash_deals=[],
                           top_deals=[],
                           stats=stats,
                           active_cat=cat,
                           categories=config.CATEGORIES,
                           cat_title=config.CATEGORIES[cat])


@app.route("/deal/<int:deal_id>")
def deal_detail(deal_id: int):
    deal = database.get_deal(deal_id)
    if not deal:
        abort(404)
    deal = _enrich([deal])[0]
    related = _enrich(database.get_deals(category=deal["category"], limit=6))
    related = [d for d in related if d["id"] != deal_id][:4]
    return render_template("deal.html",
                           deal=deal,
                           related=related,
                           categories=config.CATEGORIES)


@app.route("/fuente/<src>")
def by_source(src: str):
    valid = {"amazon", "booking", "pccomponentes"}
    if src not in valid:
        abort(404)
    deals = _enrich(database.get_deals(source=src, limit=60))
    stats = database.get_stats()
    names = {"amazon": "Amazon", "booking": "Booking", "pccomponentes": "PcComponentes"}
    return render_template("index.html",
                           deals=deals,
                           flash_deals=[],
                           top_deals=[],
                           stats=stats,
                           active_cat="todos",
                           categories=config.CATEGORIES,
                           cat_title=f"Chollos de {names[src]}")


@app.errorhandler(404)
def not_found(e):
    return render_template("404.html", categories=config.CATEGORIES), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=False)
