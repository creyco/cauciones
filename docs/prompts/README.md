# Prompts para el proyecto Cauciones

Propósito
- Reunir prompts reutilizables y categorizados para tareas comunes del proyecto: scraping, base de datos, API, dashboard y despliegue.

Convenciones
- Archivos nombrados con prefijo numérico para orden: `01-`, `02-`, etc.
- Cada prompt incluye: contexto breve, instrucciones deseadas, restricciones y formato de salida esperado.
- Reemplaza valores entre `{{doble_llave}}` por parámetros concretos (p. ej. `{{moneda}}`).

Cómo usar
- Copia el prompt y pégalo en tu asistente LLM preferido.
- Añade datos concretos: rutas, ejemplos de filas, límites.
- Usa la sección "Ejemplo de respuesta" para validar el formato retornado.

Estructura de la carpeta
- `01-scraper.md` — Prompts para scraping y parsing (Selenium / requests / BeautifulSoup)
- `02-db.md` — Prompts para diseño de SQLite, consultas y migraciones
- `03-api.md` — Prompts para diseñar y probar la API FastAPI
- `04-dashboard.md` — Prompts para el dashboard (HTML, JS, Chart.js)
- `05-deploy.md` — Prompts para Docker, systemd y cron

Buenas prácticas
- Sé explícito con la versión de Python y dependencias.
- Pide ejemplos concretos de entrada/salida cuando solicites código.
- Para cambios en production, pide un plan de despliegue y rollback.

---
Fecha: 2026-01-29
