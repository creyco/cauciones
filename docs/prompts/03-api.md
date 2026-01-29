# 03 - API (FastAPI)

Objetivo
- Definir endpoints, formatos y ejemplos de respuesta para la API del servidor de cauciones.

Prompt plantilla
"""
Eres un desarrollador backend. Diseña y presenta código y/o especificaciones OpenAPI para los endpoints:
- `GET /api/ultima-captura` → devuelve metadata + lista de instrumentos.
- `GET /api/oportunidades` → devuelve lista de instrumentos que cumplen `z_score >= {{Z_THRESHOLD}}`.
- `GET /api/historico/{especie}` → devuelve lista de timestamps y TNA en últimas 24h.
- `GET /api/estadisticas` → devuelve mejor_tna, peor_tna, volumen_total, cantidad_especies del día.

Incluye ejemplos de pruebas con `curl` y sugerencias de status codes.
"""

Ejemplo `curl`
```
curl http://localhost:8000/api/ultima-captura
```
