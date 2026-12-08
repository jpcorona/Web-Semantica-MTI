import json
import pandas as pd
import streamlit as st

st.set_page_config(page_title='LLMOps | Evaluación', layout='wide')
st.title('Evaluación · Calidad del agente')
st.caption('Carga los reportes JSON generados por evals.run_eval. No se mezclan con tráfico real.')
files = st.file_uploader('Reportes de evaluación', type=['json'], accept_multiple_files=True)
rows=[]
for f in files:
    try:
        report=json.load(f); m=report['meta']; s=report['summary']
        rows.append({'Experimento':m['tag'], 'Proveedor':m['provider'], 'Modelo':m['model'], 'Prompt':m['prompt_version'], 'Retriever':m['retriever'], 'Dataset':m['dataset'], 'Split':m['split'], 'Categoría':m.get('category'), 'Casos':s['n'], 'Aprobación':s['pass_rate'], 'Hit@3':s['retrieval']['hit@3'], 'Exactitud':s['answer_accuracy'], 'p95 ms':s['latency_ms']['p95'], 'Tokens':s['tokens_total']})
        with st.expander(f"Detalle: {m['tag']} · {f.name}"):
            st.json(s)
            st.dataframe(pd.DataFrame([{'Caso':r['id'], 'Categoría':r['category'], 'Aprobado':r['metrics']['passed']} for r in report['results']]), hide_index=True)
    except (ValueError, KeyError, TypeError):
        st.error(f'Reporte inválido: {f.name}')
if rows:
    df=pd.DataFrame(rows)
    st.dataframe(df, hide_index=True, use_container_width=True)
    st.bar_chart(df.set_index('Experimento')[['Aprobación','Hit@3','Exactitud']])
    if len(df[['Dataset','Split','Categoría']].drop_duplicates())>1:
        st.warning('Los reportes no tienen el mismo dataset, split y categoría: comparación no equivalente.')
else:
    st.info('Ejecuta python -m evals.run_eval --tag baseline y carga el JSON de results/.')
