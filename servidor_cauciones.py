import os
import json
import sqlite3
from datetime import datetime, time, timedelta
from typing import Optional, List, Dict, Any

import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from apscheduler.schedulers.background import BackgroundScheduler

# ========= CONFIG =========
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cauciones.db")
MONEDA_DEFAULT = "ARS"
MIN_OP = 20
MIN_VOLUME = 1_000_000
Z_THRESHOLD = 1.0
HORARIO_INICIO = "10:00"
HORARIO_FIN = "15:00"
INTERVALO_SCRAPING = 5  # minutos

TEMPLATE_DASHBOARD = """
<!doctype html>
<html lang="es">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Cauciones - Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
  </head>
  <body class="p-3">
    <div class="container">
      <div class="d-flex justify-content-between align-items-center mb-3">
        <h1>Cauciones - Dashboard</h1>
        <div>
          <span id="estado" class="badge bg-secondary">Cargando...</span>
          <small class="text-muted ms-2" id="ultima">--</small>
        </div>
      </div>

      <div class="row mb-3" id="cards">
        <!-- cards inserted by JS -->
      </div>

      <h3>Última Captura</h3>
      <div class="table-responsive">
        <table class="table table-sm table-striped" id="tabla-ultima">
          <thead><tr><th>Especie</th><th>Vencimiento</th><th>TNA</th><th>Monto</th><th>OP</th><th>z_score</th></tr></thead>
          <tbody></tbody>
        </table>
      </div>

      <h3>Oportunidades Detectadas</h3>
      <div class="table-responsive">
        <table class="table table-sm table-bordered" id="tabla-oport">
          <thead><tr><th>Especie</th><th>Vencimiento</th><th>TNA</th><th>z_score</th><th>score</th></tr></thead>
          <tbody></tbody>
        </table>
      </div>

      <canvas id="chart" height="100"></canvas>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script>
      async function fetchData(){
        const [ultima, oport, stats] = await Promise.all([
          fetch('/api/ultima-captura').then(r=>r.json()),
          fetch('/api/oportunidades').then(r=>r.json()),
          fetch('/api/estadisticas').then(r=>r.json()),
        ]);

        document.getElementById('ultima').textContent = 'Última: ' + (ultima.metadata?.fecha || '--');
        document.getElementById('estado').textContent = ultima.estado || 'CERRADO';

        const tabla = document.querySelector('#tabla-ultima tbody'); tabla.innerHTML='';
        (ultima.instrumentos||[]).forEach(it => {
          const tr = document.createElement('tr');
          tr.innerHTML = `<td>${it.Especie||it.Especie}</td><td>${it.Vencimiento||''}</td><td>${it.TNA||''}</td><td>${it.Monto||''}</td><td>${it.OP||''}</td><td>${(it.z_score||'').toFixed? (it.z_score||0).toFixed(2): (it.z_score||'')}</td>`;
          if(it.z_score && it.z_score>=1) tr.classList.add('table-success');
          if(it.z_score && it.z_score<=-1) tr.classList.add('table-danger');
          tabla.appendChild(tr);
        });

        const to = document.querySelector('#tabla-oport tbody'); to.innerHTML='';
        (oport||[]).forEach(it=>{
          const tr = document.createElement('tr');
          tr.innerHTML = `<td>${it.Especie}</td><td>${it.Vencimiento}</td><td>${it.TNA}</td><td>${it.z_score?.toFixed(2)||''}</td><td>${it.score?.toFixed(6)||''}</td>`;
          to.appendChild(tr);
        });

        const cards = document.getElementById('cards');
        cards.innerHTML = `
          <div class="col-md-4"><div class="card p-2"><strong>Mejor TNA:</strong> ${stats.mejor_tna||'--'}</div></div>
          <div class="col-md-4"><div class="card p-2"><strong>Volumen total:</strong> ${stats.volumen_total||'--'}</div></div>
          <div class="col-md-4"><div class="card p-2"><strong>Especies activas:</strong> ${stats.cantidad_especies||'--'}</div></div>
        `;

        // chart: show TNA per especie (top 6)
        const ctx = document.getElementById('chart').getContext('2d');
        const labels = (ultima.instrumentos||[]).slice(0,6).map(i=>i.Especie);
        const data = (ultima.instrumentos||[]).slice(0,6).map(i=>i.TNA||0);
        if(window._chart) window._chart.destroy();
        window._chart = new Chart(ctx, {type:'bar', data:{labels, datasets:[{label:'TNA', data}]}});
      }

      fetchData();
      setInterval(fetchData, 60_000);
    </script>
  </body>
</html>
"""


def init_db(path: str = DB_PATH):
    conn = sqlite3.connect(path)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS capturas (
            id INTEGER PRIMARY KEY,
            timestamp TEXT,
            fecha_hora TEXT,
            moneda TEXT,
            total_registros INTEGER
        )
        """
    )
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS instrumentos (
            id INTEGER PRIMARY KEY,
            captura_id INTEGER,
            especie TEXT,
            vencimiento TEXT,
            tna REAL,
            monto REAL,
            op INTEGER,
            precio REAL,
            moneda TEXT,
            FOREIGN KEY(captura_id) REFERENCES capturas(id)
        )
        """
    )
    conn.commit()
    conn.close()


def limpiar_numeros(texto):
    if pd.isna(texto) or str(texto).strip() in ["-", ""]:
        return 0.0
    limpio = str(texto).replace('$', '').replace('%', '').replace('.', '').replace(',', '.').strip()
    try:
        return float(limpio)
    except Exception:
        return 0.0


def scrapear_cauciones(moneda: Optional[str] = None, headless: bool = True) -> Dict[str, Any]:
    """Scrapea la página y devuelve un dict con metadata e instrumentos"""
    chrome_options = Options()
    if headless:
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
        df = pd.read_html(html_segmento, flavor='lxml')[0]

        df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
        df.columns = [c.strip() for c in df.columns]

        col_moneda = [c for c in df.columns if 'Moneda' in c or 'Liquida' in c]
        if col_moneda:
            col_moneda = col_moneda[0]
        else:
            col_moneda = None

        if moneda and col_moneda:
            df = df[df[col_moneda].str.contains(moneda, na=False, case=False)]

        # Normalize
        df.columns = [c.replace('\n', ' ').strip() for c in df.columns]

        # Try to map columns
        def find_col(part):
            for c in df.columns:
                if part.lower() in c.lower():
                    return c
            return None

        col_especie = find_col('Especie') or find_col('Código') or df.columns[0]
        col_venc = find_col('Venc') or find_col('Vencimiento')
        col_tna = find_col('Tasa') or find_col('TNA') or find_col('Tasa Promedio')
        col_monto = find_col('Monto') or find_col('Mto') or find_col('Mto. Negoc')
        col_op = find_col('OP') or find_col('Oper')
        col_precio = find_col('Último') or find_col('Precio')

        instrumentos = []
        for _, row in df.iterrows():
            try:
                especie = row[col_especie]
                venc = row[col_venc] if col_venc else ''
                tna_raw = row[col_tna] if col_tna else 0
                tna = limpiar_numeros(tna_raw)
                # If tna looks like 29350 -> convert to percent 29.35
                if tna and tna > 1000:
                    tna = tna / 1000.0
                monto = limpiar_numeros(row[col_monto]) if col_monto else 0.0
                op = int(limpiar_numeros(row[col_op])) if col_op and row[col_op] not in [None, ''] else 0
                precio = limpiar_numeros(row[col_precio]) if col_precio else 0.0
                moneda_row = row[col_moneda] if col_moneda else moneda or MONEDA_DEFAULT

                instrumentos.append({
                    'Especie': str(especie),
                    'Vencimiento': str(venc),
                    'TNA': float(tna) if tna is not None else 0.0,
                    'Monto': float(monto) if monto is not None else 0.0,
                    'OP': int(op),
                    'Precio': float(precio) if precio is not None else 0.0,
                    'Moneda': moneda_row
                })
            except Exception:
                continue

        resultado = {
            'metadata': {
                'fecha': datetime.now().isoformat(),
                'moneda_filtrada': moneda or 'TODAS'
            },
            'instrumentos': instrumentos
        }

        return resultado

    finally:
        driver.quit()


def guardar_en_db(data: Dict[str, Any], db_path: str = DB_PATH) -> int:
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    ts = data['metadata'].get('fecha', datetime.now().isoformat())
    fecha_hora = ts
    moneda = data['metadata'].get('moneda_filtrada', MONEDA_DEFAULT)
    total = len(data.get('instrumentos', []))
    c.execute('INSERT INTO capturas (timestamp, fecha_hora, moneda, total_registros) VALUES (?,?,?,?)',
              (ts, fecha_hora, moneda, total))
    captura_id = c.lastrowid
    for it in data.get('instrumentos', []):
        c.execute('INSERT INTO instrumentos (captura_id, especie, vencimiento, tna, monto, op, precio, moneda) VALUES (?,?,?,?,?,?,?,?)',
                  (captura_id, it.get('Especie'), it.get('Vencimiento'), it.get('TNA'), it.get('Monto'), it.get('OP'), it.get('Precio'), it.get('Moneda')))
    conn.commit()
    conn.close()
    return captura_id


def obtener_ultima_captura(db_path: str = DB_PATH) -> Dict[str, Any]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM capturas ORDER BY timestamp DESC LIMIT 1')
    fila = c.fetchone()
    if not fila:
        conn.close()
        raise FileNotFoundError('No hay capturas en la base de datos')
    captura = dict(fila)
    c.execute('SELECT * FROM instrumentos WHERE captura_id=?', (captura['id'],))
    instrumentos = [dict(r) for r in c.fetchall()]
    conn.close()
    return {'metadata': captura, 'instrumentos': instrumentos}


def analizar_ultima_captura(min_op: int = MIN_OP, min_volume: int = MIN_VOLUME, z_threshold: float = Z_THRESHOLD) -> Dict[str, Any]:
    data = obtener_ultima_captura()
    df = pd.DataFrame(data['instrumentos'])
    if df.empty:
        return {'oportunidades': [], 'todos': [], 'metadata': data['metadata']}

    # parse dates
    try:
        today = datetime.fromisoformat(data['metadata']['timestamp'])
    except Exception:
        today = datetime.now()

    df['Vencimiento'] = pd.to_datetime(df['vencimiento'] if 'vencimiento' in df.columns else df.get('Vencimiento', ''), dayfirst=True, errors='coerce')
    df['dias'] = (df['Vencimiento'] - today).dt.days
    df = df[df['dias'] > 0]

    def bucket(d):
        if d <= 3:
            return '1-3'
        elif d <= 7:
            return '4-7'
        elif d <= 14:
            return '8-14'
        elif d <= 30:
            return '15-30'
        else:
            return '30+'

    df['bucket'] = df['dias'].apply(bucket)

    stats = df.groupby('bucket')['tna'].agg(['mean', 'std']).reset_index()
    df = df.merge(stats, on='bucket', how='left')
    df['z_score'] = (df['tna'] - df['mean']) / df['std'].replace({0: None})

    df['rend_diario'] = df['tna'] / 365
    max_monto = df['monto'].max() if df['monto'].max() > 0 else 1
    df['liquidez_norm'] = df['monto'] / max_monto
    df['score'] = df['rend_diario'] * df['liquidez_norm'] * (1 / df['dias'])

    df_filtered = df[(df['op'] >= min_op) & (df['monto'] >= min_volume)]

    oportunidades = df_filtered[df_filtered['z_score'] >= z_threshold].sort_values('score', ascending=False)

    # Format output
    todos = df.to_dict(orient='records')
    oport = oportunidades.to_dict(orient='records')
    return {'oportunidades': oport, 'todos': todos, 'metadata': data['metadata']}


def en_horario_actual() -> bool:
    now = datetime.now()
    if now.weekday() >= 5:
        return False
    inicio = datetime.combine(now.date(), time.fromisoformat(HORARIO_INICIO))
    fin = datetime.combine(now.date(), time.fromisoformat(HORARIO_FIN))
    return inicio <= now <= fin


app = FastAPI()


@app.on_event('startup')
def startup_event():
    init_db()
    scheduler = BackgroundScheduler()

    def job_scrap():
        if en_horario_actual():
            try:
                data = scrapear_cauciones(MONEDA_DEFAULT)
                guardar_en_db(data)
                print(f"[{datetime.now().isoformat()}] Captura guardada: {len(data.get('instrumentos',[]))} instrumentos")
            except Exception as e:
                print('Error en scraping:', e)
        else:
            print('Fuera de horario de mercado, omitiendo scraping')

    scheduler.add_job(job_scrap, 'interval', minutes=INTERVALO_SCRAPING, id='scrap_job')
    scheduler.start()

    # run immediate capture if in horario
    if en_horario_actual():
        try:
            data = scrapear_cauciones(MONEDA_DEFAULT)
            guardar_en_db(data)
            print('Captura inicial realizada en startup')
        except Exception as e:
            print('Error en captura inicial:', e)


@app.get('/', response_class=HTMLResponse)
def dashboard():
    return HTMLResponse(TEMPLATE_DASHBOARD)


@app.get('/api/ultima-captura')
def api_ultima_captura():
    try:
        data = obtener_ultima_captura()
    except FileNotFoundError:
        return JSONResponse({'message': 'No data'}, status_code=404)
    # add z_score for display using analyze function
    try:
        anal = analizar_ultima_captura()
        todos = anal['todos']
        # map z_score into instruments
        zs = {t.get('especie') or t.get('Especie'): t.get('z_score') for t in todos}
        for it in data['instrumentos']:
            key = it.get('especie') or it.get('Especie')
            it['z_score'] = zs.get(key) or 0.0
    except Exception:
        pass
    # market state
    estado = 'ABIERTO' if en_horario_actual() else 'CERRADO'
    return {'metadata': data['metadata'], 'instrumentos': data['instrumentos'], 'estado': estado}


@app.get('/api/oportunidades')
def api_oportunidades():
    res = analizar_ultima_captura()
    return JSONResponse(res['oportunidades'])


@app.get('/api/historico/{especie}')
def api_historico(especie: str):
    since = datetime.now() - timedelta(hours=24)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('''SELECT c.timestamp, i.tna FROM instrumentos i JOIN capturas c ON i.captura_id=c.id
                 WHERE i.especie=? AND c.timestamp>=? ORDER BY c.timestamp''', (especie, since.isoformat()))
    rows = c.fetchall()
    conn.close()
    data = [{'timestamp': r['timestamp'], 'tna': r['tna']} for r in rows]
    return JSONResponse(data)


@app.get('/api/estadisticas')
def api_estadisticas():
    today = datetime.now().date()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    # captures from today
    start = datetime.combine(today, time.min).isoformat()
    end = datetime.combine(today, time.max).isoformat()
    c.execute('SELECT i.tna, i.monto, i.especie FROM instrumentos i JOIN capturas c ON i.captura_id=c.id WHERE c.timestamp BETWEEN ? AND ?', (start, end))
    rows = c.fetchall()
    conn.close()
    if not rows:
        return JSONResponse({'mejor_tna': None, 'peor_tna': None, 'volumen_total': 0, 'cantidad_especies': 0})
    tnas = [r['tna'] for r in rows]
    montos = [r['monto'] for r in rows]
    especies = set(r['especie'] for r in rows)
    return JSONResponse({'mejor_tna': max(tnas), 'peor_tna': min(tnas), 'volumen_total': sum(montos), 'cantidad_especies': len(especies)})


if __name__ == '__main__':
    import uvicorn
    uvicorn.run('servidor_cauciones:app', host='0.0.0.0', port=8000, reload=False)
