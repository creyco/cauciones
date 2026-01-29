import os
import json
from datetime import datetime
import pandas as pd
import numpy as np



# ========= CONFIG =========
DIRECTORIO_BASE = os.path.dirname(os.path.abspath(__file__))
# MONEDA_A_FILTRAR = "ARS"  # "ARS", "USD", "EXT" o None

#  path_json = os.path.join(DIRECTORIO_BASE, f"cauciones{sufijo}_{FECHA_HORA}.json")
JSON_PATH = os.path.join(DIRECTORIO_BASE, "cauciones_ARS_2026-01-29_11-18-07.json")
MIN_OP = 20
MIN_VOLUME = 1_000_000
Z_THRESHOLD = 1.0

# ========= LOAD =========
with open(JSON_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

df = pd.DataFrame(data["instrumentos"])

# ========= CLEAN =========
df["TNA"] = df["Tasa Promedio"] / 1000  # 29350 -> 29.35%
df["Monto"] = (
    df["Mto. Negoc."]
    .str.replace("$", "", regex=False)
    .str.replace(".", "", regex=False)
    .astype(float)
)

df["OP"] = df["OP"].astype(int)

df = df[
    (df["TNA"] > 0) &
    (df["OP"] >= MIN_OP) &
    (df["Monto"] >= MIN_VOLUME)
].copy()

# ========= DATES =========
today = datetime.fromisoformat(data["metadata"]["fecha"])
df["Vencimiento"] = pd.to_datetime(df["Vencimiento"], format="%d/%m/%Y")
df["dias"] = (df["Vencimiento"] - today).dt.days

df = df[df["dias"] > 0]

# ========= BUCKETS =========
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

# ========= STATS =========
stats = (
    df.groupby("bucket")["TNA"]
    .agg(["mean", "std"]) 
    .reset_index()
)

df = df.merge(stats, on="bucket", how="left")

df["z_score"] = (df["TNA"] - df["mean"]) / df["std"]

# ========= SCORE =========
df["rend_diario"] = df["TNA"] / 365

df["liquidez_norm"] = df["Monto"] / df["Monto"].max()

df["score"] = (
    df["rend_diario"]
    * df["liquidez_norm"]
    * (1 / df["dias"])
)

# ========= OPPORTUNITIES =========
oportunidades = df[
    (df["z_score"] >= Z_THRESHOLD)
].sort_values("score", ascending=False)

# ========= OUTPUT =========
cols = [
    "Vencimiento", "dias", "TNA", "z_score",
    "Monto", "OP", "bucket", "score"
]

print("\n📌 OPORTUNIDADES DETECTADAS\n")
# print(oportunidades[cols].to_string(index=False))

print(
    oportunidades[cols].to_string(
        index=False,
        formatters={
            "Monto": "{:,.0f}".format,
            "score": "{:.6f}".format
        }
    )
)
