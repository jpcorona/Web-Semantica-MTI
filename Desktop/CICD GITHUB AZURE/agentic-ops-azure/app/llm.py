"""El 'cerebro' del agente, intercambiable.

- MockLLM: reglas deterministas. Sin API key, sin costo, siempre igual → ideal para clase y CI.
- OpenAICompatLLM: cualquier API compatible con OpenAI (OpenAI, Groq, Ollama, OpenRouter...).

Ambos exponen el mismo método: chat(messages, tools) -> LLMResponse
El loop del agente (app/agent.py) NO sabe cuál está usando.
"""
import json
import re
import os
from dataclasses import dataclass, field

from app import config
from app.rag import similarity


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class LLMResponse:
    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    usage: dict = field(default_factory=dict)


NO_INFO = "No tengo información sobre eso en la base de conocimiento de Andina Distribución."


class MockLLM:
    name = "mock"
    model = "reglas-v1"

    def chat(self, messages: list[dict], tools: list[dict]) -> LLMResponse:
        last = messages[-1]
        if last["role"] == "tool":
            return LLMResponse(self._from_tool(messages))
        question = last["content"]
        call = self._route(question)
        if call:
            return LLMResponse(None, [call])
        return LLMResponse(self._from_context(question, messages))

    # 1) ¿Necesito una herramienta?
    def _route(self, q: str) -> ToolCall | None:
        if m := re.search(r"PED-\d{4}", q, re.I):
            return ToolCall("call_1", "consultar_pedido", {"pedido_id": m.group(0)})
        if m := re.search(r"SKU-\d{3}", q, re.I):
            return ToolCall("call_1", "consultar_stock", {"sku": m.group(0)})
        if re.search(r"\b(crea|crear|abre|abrir|registra|registrar)\b.{0,30}\b(ticket|incidente)", q, re.I):
            p = re.search(r"\bP([123])\b", q, re.I)
            return ToolCall("call_1", "crear_ticket",
                            {"descripcion": q, "prioridad": f"P{p.group(1)}" if p else "P3"})
        if m := re.search(r"(env[ií]o|despacho).{0,40}?S/\s?(\d+(?:\.\d+)?)", q, re.I):
            destino = "provincia" if re.search(r"provincia", q, re.I) else "lima"
            return ToolCall("call_1", "calcular_envio", {"monto": float(m.group(2)), "destino": destino})
        return None

    # 2) Respuesta a partir del resultado de la herramienta
    def _from_tool(self, messages: list[dict]) -> str:
        r = json.loads(messages[-1]["content"])
        if "error" in r:
            return f"No pude completar la consulta: {r['error']}."
        if "pedido_id" in r:
            return (f"El pedido {r['pedido_id']} ({r['cliente']}) está {r['estado']}. "
                    f"Fecha comprometida: {r['fecha_compromiso']}. Transportista: {r['transportista']}.")
        if "sku" in r:
            txt = f"{r['nombre']} ({r['sku']}): {r['stock']} unidades en stock, mínimo {r['minimo']}."
            if r["bajo_minimo"]:
                txt += " Está bajo el mínimo: corresponde generar alerta a Compras (OPS-02)."
            return txt
        if "costo_envio" in r:
            c = r["costo_envio"]
            return (f"Envío gratis para S/ {r['monto']:.0f} a {r['destino']} (POL-02)." if c == 0
                    else f"El envío de S/ {r['monto']:.0f} a {r['destino']} cuesta S/ {c} (POL-02).")
        if "ticket_id" in r:
            return f"Ticket {r['ticket_id']} creado con prioridad {r['prioridad']}."
        return json.dumps(r, ensure_ascii=False)

    # 3) Respuesta a partir del contexto recuperado (RAG): elige la oración más parecida
    def _from_context(self, question: str, messages: list[dict]) -> str:
        context = next((m["content"] for m in messages if m["role"] == "system"
                        and m["content"].startswith("CONTEXTO")), "")
        best, best_score, best_src = None, 0.0, None
        for line in context.splitlines():
            m = re.match(r"\[(?P<id>[^\]]+)\] (?P<text>.+)", line)
            if not m:
                continue
            for sentence in re.split(r"(?<=\.)\s+", m["text"]):
                s = similarity(question, sentence)
                if s > best_score:
                    best, best_score, best_src = sentence, s, m["id"].split("#")[0]
        if not best:
            return NO_INFO
        return f"{best} [{best_src}]"


class OpenAICompatLLM:
    name = "openai"

    def __init__(self):
        from openai import OpenAI
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("LLM_PROVIDER=openai requiere OPENAI_API_KEY (ver .env.example)")
        self.client = OpenAI(base_url=os.getenv("OPENAI_BASE_URL") or None)
        self.model = config.model()

    def chat(self, messages: list[dict], tools: list[dict]) -> LLMResponse:
        resp = self.client.chat.completions.create(
            model=self.model, messages=messages, tools=tools, temperature=0)
        msg = resp.choices[0].message
        calls = [ToolCall(tc.id, tc.function.name, json.loads(tc.function.arguments or "{}"))
                 for tc in (msg.tool_calls or [])]
        usage = {}
        if resp.usage:
            usage = {"prompt_tokens": resp.usage.prompt_tokens,
                     "completion_tokens": resp.usage.completion_tokens}
        return LLMResponse(msg.content, calls, usage)


def get_llm():
    return OpenAICompatLLM() if config.provider() == "openai" else MockLLM()
