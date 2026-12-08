import json

from app.agent import run_agent
from app.rag import retrieve


def test_retrieval_devoluciones():
    assert retrieve("plazo para devolver un producto")[0].doc_id == "POL-01"


def test_rag_responde_con_fuente():
    r = run_agent("¿Desde qué monto el despacho es gratis?")
    assert "S/ 500" in r["answer"] and "POL-02" in r["sources"]


def test_agente_usa_herramienta():
    r = run_agent("¿Cómo va el pedido PED-1004?")
    assert r["tool_calls"][0]["name"] == "consultar_pedido"
    assert "retrasado" in r["answer"]


def test_fuera_de_alcance():
    r = run_agent("¿Quién ganó el mundial de 2022?")
    assert r["answer"].startswith("No tengo información")


def test_se_registra_traza(isolated_files):
    r = run_agent("¿Horario de la bodega?")
    line = json.loads((isolated_files / "traces.jsonl").read_text().splitlines()[-1])
    assert line["trace_id"] == r["trace_id"]
