import os
from dotenv import load_dotenv

load_dotenv()

# Amazon PA-API
AMAZON_ACCESS_KEY   = os.getenv("AMAZON_ACCESS_KEY", "")
AMAZON_SECRET_KEY   = os.getenv("AMAZON_SECRET_KEY", "")
AMAZON_PARTNER_TAG  = os.getenv("AMAZON_PARTNER_TAG", "chollodiario-21")
AMAZON_REGION       = "eu-west-1"
AMAZON_HOST         = "webservices.amazon.es"

# Booking
BOOKING_AFFILIATE_ID = os.getenv("BOOKING_AFFILIATE_ID", "")

# PcComponentes (Tradedoubler)
TRADEDOUBLER_TOKEN    = os.getenv("TRADEDOUBLER_TOKEN", "")
TRADEDOUBLER_FEED_URL = os.getenv("TRADEDOUBLER_FEED_URL", "")

# Telegram
TELEGRAM_BOT_TOKEN  = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "@chollodiario")

# Web
FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")
_vercel_url = os.getenv("VERCEL_URL", "")
BASE_URL = os.getenv("BASE_URL") or (f"https://{_vercel_url}" if _vercel_url else "http://localhost:5001")
PORT             = int(os.getenv("PORT", 5001))

# Bot settings
MIN_DISCOUNT_PCT   = 30    # Descuento mínimo para publicar
MIN_RATING         = 4.0   # Valoración mínima
MIN_REVIEWS        = 20    # Reseñas mínimas
BOT_INTERVAL_SEC   = 3600  # Buscar ofertas cada hora
DEAL_EXPIRY_HOURS  = 72    # Desactivar deals después de 72h
MAX_DEALS_PER_RUN  = 10    # Máximo deals por búsqueda
PUBLISH_INTERVAL_SEC = 900 # Publicar en Telegram cada 15 min

# Categorías
CATEGORIES = {
    "tecnologia": "Tecnología",
    "viajes":     "Viajes",
    "moda":       "Moda",
    "hogar":      "Hogar",
    "gaming":     "Gaming",
    "general":    "General",
}
