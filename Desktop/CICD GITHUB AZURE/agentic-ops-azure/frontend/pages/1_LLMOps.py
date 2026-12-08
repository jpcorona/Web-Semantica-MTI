import os
import requests
import pandas as pd
import streamlit as st

st.set_page_config(page_title='LLMOps | Centro de control', layout='wide')
API = os.getenv('API_URL', 'http://127.0.0.1:8000').rstrip('/')
st.title('LLMOps · Centro de control')
st.caption('Andina Distribución / Telemetría operacional de la API')
st.button('Actualizar métricas')
try:
    response = requests.get(f'{API}/metrics/summary', timeout=10)
    response.raise_for_status()
    data = response.json()
except (requests.RequestException, ValueError):
    st.error('No se pudo consultar la API. Ejecuta FastAPI y vuelve a actualizar.')
    st.stop()
status = data['statuses']
n = data['requests']
a,b,c,d = st.columns(4)
a.metric('Solicitudes', n)
b.metric('Latencia p95', f"{data['p95_ms']:.1f} ms")
c.metric('Tokens', f"{data['tokens']:,}")
d.metric('Costo estimado', f"US$ {data['cost_usd']:.6f}" if data['cost_known'] else 'Sin datos')
a,b,c,d = st.columns(4)
a.metric('Latencia p50', f"{data['p50_ms']:.1f} ms")
b.metric('Errores', f"{status.get('error',0)/max(n,1):.1%}")
c.metric('Bloqueos', status.get('blocked',0))
d.metric('Herramientas', data['tools'])
st.caption('Costo parcial según tarifas configuradas; mock = 0. Latencia solo de consultas exitosas. No incluye HTTP 422, embeddings ni evaluaciones offline.')
if not n:
    st.info('Haz consultas desde el asistente para generar telemetría real.')
    st.stop()
frame = pd.DataFrame(data['recent'])
frame['timestamp'] = pd.to_datetime(frame['timestamp'], errors='coerce', utc=True)
frame = frame.sort_values('timestamp')
providers = st.multiselect('Filtrar proveedor (gráficos y tabla)', frame.provider.dropna().unique().tolist(), default=frame.provider.dropna().unique().tolist())
frame = frame[frame.provider.isin(providers)]
left,right = st.columns(2)
with left:
    st.subheader('Latencia por solicitud (ms)')
    st.line_chart(frame.set_index('timestamp')['latency_ms'])
with right:
    st.subheader('Tokens de entrada y salida')
    st.bar_chart(frame.set_index('timestamp')[['input_tokens','output_tokens']])
left,right = st.columns(2)
with left:
    st.subheader('Estado de solicitudes · histórico')
    st.bar_chart(pd.DataFrame({'cantidad': status}))
with right:
    st.subheader('Costo estimado por solicitud (USD)')
    st.line_chart(frame.set_index('timestamp')['cost_usd'].astype(float))
st.subheader('Últimas 200 trazas · sin contenido de conversaciones')
st.dataframe(frame.sort_values('timestamp', ascending=False), use_container_width=True, hide_index=True)
st.download_button('Exportar CSV', frame.to_csv(index=False), 'llmops-metrics.csv','text/csv')
st.warning('Laboratorio: datos locales de una instancia; no es monitoreo distribuido ni un sistema con autenticación.')
