# Cauciones — Monitor de cauciones bursátiles (Argentina)

Proyecto para capturar, almacenar y analizar cauciones del mercado argentino.

Contenido principal
- `captura_cauciones.py` — script de scraping (Selenium).
- `servidor_cauciones.py` — FastAPI + scheduler + DB + dashboard.
- `analiza_cauciones.py` — script local de análisis y scoring.
- `docs/` — documentación y prompts.

Quickstart
1. Crear entorno virtual e instalar dependencias:
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
2. Ejecutar el servidor (asegúrate de tener Chrome/Chromium instalado):
```bash
python servidor_cauciones.py
# or with uvicorn
uvicorn servidor_cauciones:app --host 0.0.0.0 --port 8000
```

Cómo publicar en GitHub (resumen)
```bash
git init
git add .
git commit -m "Initial import"
# Opcional: crear repo remoto con GitHub CLI
gh repo create <owner>/<repo> --public --source=. --remote=origin
git push -u origin main
```

Notas
- Asegura que `Chrome` o `chromium` esté instalado para Selenium.
- Si prefieres Docker, pide que genere `Dockerfile` y `docker-compose.yml`.
