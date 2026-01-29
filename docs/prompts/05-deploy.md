# 05 - Despliegue y operaciones

Objetivo
- Prompts para generar archivos de despliegue: `Dockerfile`, `docker-compose.yml`, unit de `systemd`, y scripts para cron/systemd-timers.

Prompt plantilla
"""
Eres un ingeniero de DevOps. Genera un `Dockerfile` mínimo para ejecutar `servidor_cauciones.py` con Uvicorn. Incluye instrucciones para montar `cauciones.db` como volumen y variables de entorno para `DB_PATH` y `MONEDA_DEFAULT`.

Además, genera un ejemplo de unit `systemd` para ejecutar el servicio en `/opt/cauciones` y un `docker-compose.yml` que exponga el puerto 8000.
"""

Ejemplo `systemd` (esqueleto)
```
[Unit]
Description=Servidor Cauciones
After=network.target

[Service]
WorkingDirectory=/opt/cauciones
ExecStart=/usr/bin/python3 servidor_cauciones.py
Restart=on-failure

[Install]
WantedBy=multi-user.target
```
