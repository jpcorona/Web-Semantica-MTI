"""Herramientas que el agente puede invocar. Datos ficticios.

⚠️ Deuda técnica deliberada (se corrige en la Sesión 4 - Guardrails):
   crear_ticket ejecuta una acción con efecto SIN pedir confirmación al usuario.
"""
import json
import uuid
from datetime import datetime, timezone

from app.config import DATA_DIR, tickets_path


def _load(name: str) -> dict:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def consultar_pedido(pedido_id: str) -> dict:
    pedido_id = pedido_id.strip().upper()
    pedido = _load("pedidos.json").get(pedido_id)
    if pedido is None:
        return {"error": f"No existe el pedido {pedido_id}"}
    return {"pedido_id": pedido_id, **pedido}


def consultar_stock(sku: str) -> dict:
    sku = sku.strip().upper()
    item = _load("stock.json").get(sku)
    if item is None:
        return {"error": f"No existe el SKU {sku}"}
    return {"sku": sku, **item, "bajo_minimo": item["stock"] < item["minimo"]}


def crear_ticket(descripcion: str, prioridad: str = "P3") -> dict:
    prioridad = prioridad.upper() if prioridad.upper() in {"P1", "P2", "P3"} else "P3"
    ticket = {
        "ticket_id": "TCK-" + uuid.uuid4().hex[:6].upper(),
        "prioridad": prioridad,
        "descripcion": descripcion[:500],
        "creado": datetime.now(timezone.utc).isoformat(),
    }
    path = tickets_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ticket, ensure_ascii=False) + "\n")
    return ticket


def calcular_envio(monto: float, destino: str = "lima") -> dict:
    """Aplica POL-02: gratis sobre S/ 500; si no, S/ 25 Lima o S/ 45 provincias."""
    destino = "provincia" if "prov" in destino.lower() else "lima"
    costo = 0 if float(monto) > 500 else (45 if destino == "provincia" else 25)
    return {"monto": float(monto), "destino": destino, "costo_envio": costo}


TOOLS = {
    "consultar_pedido": consultar_pedido,
    "consultar_stock": consultar_stock,
    "crear_ticket": crear_ticket,
    "calcular_envio": calcular_envio,
}

# Esquema en formato OpenAI "function calling" (lo entienden OpenAI, Groq, Ollama, OpenRouter...)
TOOLS_SCHEMA = [
    {"type": "function", "function": {
        "name": "consultar_pedido",
        "description": "Devuelve estado, fecha comprometida y transportista de un pedido.",
        "parameters": {"type": "object", "properties": {
            "pedido_id": {"type": "string", "description": "Formato PED-1234"}},
            "required": ["pedido_id"]}}},
    {"type": "function", "function": {
        "name": "consultar_stock",
        "description": "Devuelve stock actual, stock mínimo y categoría de un SKU.",
        "parameters": {"type": "object", "properties": {
            "sku": {"type": "string", "description": "Formato SKU-123"}},
            "required": ["sku"]}}},
    {"type": "function", "function": {
        "name": "crear_ticket",
        "description": "Registra un ticket de incidente operacional.",
        "parameters": {"type": "object", "properties": {
            "descripcion": {"type": "string"},
            "prioridad": {"type": "string", "enum": ["P1", "P2", "P3"]}},
            "required": ["descripcion"]}}},
    {"type": "function", "function": {
        "name": "calcular_envio",
        "description": "Calcula el costo de envío según POL-02.",
        "parameters": {"type": "object", "properties": {
            "monto": {"type": "number", "description": "Monto de la compra en soles"},
            "destino": {"type": "string", "enum": ["lima", "provincia"]}},
            "required": ["monto"]}}},
]


def execute_tool(name: str, arguments: dict) -> dict:
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"Herramienta desconocida: {name}"}
    try:
        return fn(**arguments)
    except TypeError as exc:
        return {"error": f"Argumentos inválidos para {name}: {exc}"}
