#!/bin/bash

# Configuración
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="$SCRIPT_DIR/cron_log.log"
ERROR_LOG="$SCRIPT_DIR/captura_errors.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

# Log de inicio
echo "=========================================" >> "$LOG_FILE"
echo "Inicio ejecución: $TIMESTAMP" >> "$LOG_FILE"
echo "Directorio: $SCRIPT_DIR" >> "$LOG_FILE"

# Navegar al directorio del script
cd "$SCRIPT_DIR" || {
    echo "ERROR: No se pudo cambiar al directorio $SCRIPT_DIR" >> "$LOG_FILE"
    exit 1
}

# Activar entorno virtual si existe
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    echo "Entorno virtual activado" >> "$LOG_FILE"
else
    echo "WARNING: No se encontró entorno virtual" >> "$LOG_FILE"
fi

# Verificar dependencias
echo "Verificando Python..." >> "$LOG_FILE"
python3 --version >> "$LOG_FILE" 2>&1

# Ejecutar el script Python
echo "Ejecutando captura_cauciones.py..." >> "$LOG_FILE"
python3 captura_cauciones.py >> "$LOG_FILE" 2>&1

# Capturar código de salida
EXIT_CODE=$?
TIMESTAMP_END=$(date '+%Y-%m-%d %H:%M:%S')

# Log de finalización
echo "Fin ejecución: $TIMESTAMP_END - Código: $EXIT_CODE" >> "$LOG_FILE"
echo "=========================================" >> "$LOG_FILE"

exit $EXIT_CODE
python3 captura_cauciones.py >> cron_log.log 2>&1
