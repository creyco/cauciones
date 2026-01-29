# 01 - Scraper

Contexto
- Página objetivo: `https://www.cohen.com.ar/Bursatil/Cotizacion/Cauciones/`.
- Preferible usar Selenium con `webdriver-manager` en entornos donde el DOM se construye por JS.

Prompt plantilla
"""
Actúa como un ingeniero de scraping. Dado el HTML parcial o la URL `{{url}}`, genera código Python que:
- Use Selenium (o requests+BeautifulSoup si la página es estática).
- Extraiga la tabla de cauciones y normalice columnas: `Especie`, `Vencimiento`, `TNA`, `Monto`, `OP`, `Precio`, `Moneda`.
- Limpie números (remover `$`, `.` y reemplazar `,` por `.`) y convierta a tipos adecuados.
- Devuelva un `dict` con `metadata` (fecha, moneda) e `instrumentos` (lista de dicts).

Restricciones
- No uses credenciales.
- Maneja fallos y timeouts (esperas explícitas hasta 25s).

Ejemplo de salida esperada
```
{
  "metadata": {"fecha": "2026-01-29T12:00:00", "moneda_filtrada": "ARS"},
  "instrumentos": [
    {"Especie": "CAC-123", "Vencimiento": "29/01/2026", "TNA": 29.35, "Monto": 1500000, "OP": 45, "Precio": 99.5, "Moneda": "ARS"}
  ]
}
```
