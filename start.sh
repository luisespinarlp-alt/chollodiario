#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

# Crear entorno virtual si no existe
if [ ! -d ".venv" ]; then
  echo "Creando entorno virtual..."
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi

# Copiar .env si no existe
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "⚠️  Crea el archivo .env con tus claves antes de arrancar."
  echo "    Edita: $DIR/.env"
fi

source .venv/bin/activate

# Lanzar bot en background
nohup python3 bot.py >> bot.log 2>&1 &
BOT_PID=$!
echo "✅ Bot arrancado (PID $BOT_PID)"

# Lanzar web
echo "🌐 Web en http://localhost:5001"
python3 app.py
