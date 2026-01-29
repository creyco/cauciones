import os
import json
import re
from datetime import datetime
from typing import Optional
import pandas as pd
import numpy as np


# ========= CONFIGURACIÓN =========
DIRECTORIO_BASE = os.path.dirname(os.path.abspath(__file__))
MONEDA_FILTRO = "ARS"  # Puede ser "ARS", "USD", "EXT" o None para todas
MIN_OP = 20
MIN_VOLUME = 1_000_000
Z_THRESHOLD = 1.0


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
    return os.path.join(directorio, archivo_mas_reciente)


def ejecutar_analisis_completo():
    """
    Ejecuta el análisis completo de cauciones:
    1. Busca el último archivo JSON disponible
    2. Carga y procesa los datos
    3. Realiza análisis estadístico
    4. Muestra oportunidades detectadas
    """
    try:
        # ========= BUSCAR ÚLTIMO JSON =========
        print(f"🔍 Buscando último archivo JSON en: {DIRECTORIO_BASE}")
        print(f"   Moneda filtro: {MONEDA_FILTRO}")
        
        json_path = obtener_ultimo_json(DIRECTORIO_BASE, MONEDA_FILTRO)
        print(f"✅ Archivo encontrado: {os.path.basename(json_path)}")
        
        # ========= CARGAR DATOS =========
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        if not data.get("instrumentos"):
            print("❌ El archivo JSON no contiene datos de instrumentos")
            return
        
        df = pd.DataFrame(data["instrumentos"])
        print(f"📊 Datos cargados: {len(df)} registros")
        
        # ========= LIMPIAR DATOS =========
        # Convertir TNA (29350 -> 29.35%)
        df["TNA"] = df["Tasa Promedio"] / 1000
        
        # Limpiar columna Monto (quitar $ y puntos)
        df["Monto"] = (
            df["Mto. Negoc."]
            .str.replace("$", "", regex=False)
            .str.replace(".", "", regex=False)
            .astype(float)
        )
        
        df["OP"] = df["OP"].astype(int)
        
        # Filtrar datos básicos
        df = df[
            (df["TNA"] > 0) &
            (df["OP"] >= MIN_OP) &
            (df["Monto"] >= MIN_VOLUME)
        ].copy()
        
        if df.empty:
            print("❌ No hay datos que cumplan los filtros básicos")
            return
        
        print(f"📈 Datos después de filtros básicos: {len(df)} registros")
        
        # ========= PROCESAR FECHAS =========
        today = datetime.fromisoformat(data["metadata"]["fecha"])
        df["Vencimiento"] = pd.to_datetime(df["Vencimiento"], format="%d/%m/%Y")
        df["dias"] = (df["Vencimiento"] - today).dt.days
        
        # Filtrar vencimientos futuros
        df = df[df["dias"] > 0]
        
        if df.empty:
            print("❌ No hay vencimientos futuros")
            return
        
        # ========= CREAR BUCKETS =========
        def bucket(d):
            if d <= 3:
                return "1-3"
            elif d <= 7:
                return "4-7"
            elif d <= 14:
                return "8-14"
            elif d <= 30:
                return "15-30"
            else:
                return "30+"
        
        df["bucket"] = df["dias"].apply(bucket)
        
        # ========= ESTADÍSTICAS POR BUCKET =========
        stats = (
            df.groupby("bucket")["TNA"]
            .agg(["mean", "std"])
            .reset_index()
        )
        
        df = df.merge(stats, on="bucket", how="left")
        
        # Calcular z-score
        df["z_score"] = (df["TNA"] - df["mean"]) / df["std"]
        
        # ========= CALCULAR SCORE =========
        df["rend_diario"] = df["TNA"] / 365
        df["liquidez_norm"] = df["Monto"] / df["Monto"].max()
        df["score"] = (
            df["rend_diario"]
            * df["liquidez_norm"]
            * (1 / df["dias"])
        )
        
        # ========= IDENTIFICAR OPORTUNIDADES =========
        oportunidades = df[
            (df["z_score"] >= Z_THRESHOLD)
        ].sort_values("score", ascending=False)
        
        # ========= MOSTRAR RESULTADOS =========
        cols = [
            "Vencimiento", "dias", "TNA", "z_score",
            "Monto", "OP", "bucket", "score"
        ]
        
        print("\n" + "="*60)
        print("📌 OPORTUNIDADES DETECTADAS")
        print("="*60)
        
        if oportunidades.empty:
            print("No se encontraron oportunidades que superen el z-score threshold")
        else:
            print(
                oportunidades[cols].to_string(
                    index=False,
                    formatters={
                        "Monto": "{:,.0f}".format,
                        "score": "{:.6f}".format
                    }
                )
            )
        
        print("\n" + "="*60)
        print(f"📊 RESUMEN:")
        print(f"   • Total registros analizados: {len(df)}")
        print(f"   • Oportunidades detectadas: {len(oportunidades)}")
        print(f"   • Umbral z-score: {Z_THRESHOLD}")
        print(f"   • Mínimo operaciones: {MIN_OP}")
        print(f"   • Mínimo volumen: {MIN_VOLUME:,}")
        print(f"   • Archivo analizado: {os.path.basename(json_path)}")
        print("="*60)
        
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        print("   Verifique que existan archivos JSON en el directorio")
    except json.JSONDecodeError:
        print("❌ Error: El archivo JSON está corrupto o tiene formato inválido")
    except KeyError as e:
        print(f"❌ Error: Falta campo requerido en JSON: {e}")
    except Exception as e:
        print(f"❌ Error inesperado: {type(e).__name__}: {e}")


if __name__ == "__main__":
    ejecutar_analisis_completo()
