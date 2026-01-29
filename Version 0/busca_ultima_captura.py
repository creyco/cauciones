import os
import re
from datetime import datetime
from typing import Optional

DIRECTORIO_BASE = os.path.dirname(os.path.abspath(__file__))
MONEDA_A_FILTRAR = "ARS"  # "ARS", "USD", "EXT" o None
print(DIRECTORIO_BASE)


def obtener_ultimo_json(
    directorio: str,
    moneda: Optional[str] = None
) -> str:
    """
    Devuelve el path completo del archivo de cauciones más reciente
    según fecha en el nombre.
    """

    patron = re.compile(
        r"cauciones"
        r"(?:_(ARS|USD|EXT))?"
        r"_(\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})"
        r"\.json"
    )

    candidatos = []

    for archivo in os.listdir(directorio):
        match = patron.fullmatch(archivo)
        if not match:
            continue

        moneda_archivo, fecha_str = match.groups()

        # Filtro por moneda si aplica
        if moneda and moneda_archivo != moneda:
            continue

        fecha = datetime.strptime(fecha_str, "%Y-%m-%d_%H-%M-%S")
        candidatos.append((fecha, archivo))

    if not candidatos:
        raise FileNotFoundError(
            f"No se encontraron archivos de cauciones para moneda={moneda}"
        )

    # Elegir el más reciente
    _, archivo_mas_reciente = max(candidatos, key=lambda x: x[0])
    print(archivo_mas_reciente)

    return os.path.join(directorio, archivo_mas_reciente)
