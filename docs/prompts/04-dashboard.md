# 04 - Dashboard y visualización

Objetivo
- Plantillas y prompts para generar el HTML/JS del dashboard embebido en FastAPI.

Prompt plantilla
"""
Actúa como front-end ligero. Genera un template HTML minimalista usando Bootstrap 5 y Chart.js que:
- Muestre una cabecera con hora última actualización y estado (ABIERTO/CERRADO).
- Consuma `/api/ultima-captura`, `/api/oportunidades` y `/api/estadisticas` mediante `fetch`.
- Pinte una tabla con colores según `z_score` y un gráfico de barras con las TNA.
Provee solo el HTML/JS/CSS; evita frameworks adicionales.
"""

Snippets útiles
```
fetch('/api/ultima-captura').then(r=>r.json()).then(data=>{/* render */})
```
