import os
import json
import pandas as pd
from io import StringIO
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- CONFIGURACIÓN ---
DIRECTORIO_BASE = os.path.dirname(os.path.abspath(__file__))
AHORA = datetime.now()
FECHA_HORA = AHORA.strftime("%Y-%m-%d_%H-%M-%S")

# CONFIGURA AQUÍ TU FILTRO: "ARS", "USD", "EXT" o None para traer todo
MONEDA_A_FILTRAR = "ARS"

def limpiar_numeros(texto):
    if pd.isna(texto) or str(texto).strip() in ["-", ""]: return 0.0
    limpio = str(texto).replace('$', '').replace('%', '').replace('.', '').replace(',', '.').strip()
    try:
        return float(limpio)
    except:
        return texto

def capturar_datos(filtro_moneda=None):
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)

    try:
        driver.get("https://www.cohen.com.ar/Bursatil/Cotizacion/Cauciones/")
        wait = WebDriverWait(driver, 25)
        container = wait.until(EC.presence_of_element_located((By.ID, "divContainerTabs")))

        html_segmento = container.get_attribute('innerHTML')
        html_io = StringIO(html_segmento)
        df = pd.read_html(html_io, flavor='lxml')[0]

        # 1. Limpieza básica
        df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
        df.columns = [c.strip() for c in df.columns]

        # 2. APLICAR FILTRO DE MONEDA (Basado en la columna 'Moneda' o 'Tipo Liquidación')
        # Según el inspector, la columna se llama "Tipo Liquidación" o "Moneda"
        col_moneda = [c for c in df.columns if 'Moneda' in c or 'Liquida' in c][0]
        
        if filtro_moneda:
            df = df[df[col_moneda].str.contains(filtro_moneda, na=False, case=False)]

        # 3. Limpiar valores numéricos
        cols_num = ['Último', 'Monto', 'Tasa', 'Máximo', 'Mínimo', 'Cierre', 'Variación']
        for col in df.columns:
            if any(n in col for n in cols_num):
                df[col] = df[col].apply(limpiar_numeros)

        # 4. Guardar archivos
        sufijo = f"_{filtro_moneda}" if filtro_moneda else "_TODO"
        path_json = os.path.join(DIRECTORIO_BASE, f"cauciones{sufijo}_{FECHA_HORA}.json")
        path_csv = os.path.join(DIRECTORIO_BASE, f"cauciones{sufijo}_{FECHA_HORA}.csv")
        
        resultado = {
            "metadata": {
                "fecha": AHORA.isoformat(),
                "moneda_filtrada": filtro_moneda if filtro_moneda else "TODAS"
            },
            "instrumentos": df.to_dict(orient="records")
        }

        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(resultado, f, indent=4, ensure_ascii=False)

        df.to_csv(path_csv, index=False, encoding='utf-8-sig')            

        print(f"[{FECHA_HORA}] Archivo generado para moneda: {filtro_moneda if filtro_moneda else 'TODAS'}")

    except Exception as e:
        print(f"[{FECHA_HORA}] ERROR: {str(e)}")
    finally:
        driver.quit()

if __name__ == "__main__":
    # Puedes cambiar "ARS" por "USD" o "EXT"
    capturar_datos(filtro_moneda=MONEDA_A_FILTRAR)
