"""El loop del agente: recuperar → pensar → (usar herramienta → observar)* → responder."""
import json
import time
import uuid
from datetime import datetime, timezone

from app import config
from app.llm import get_llm
from app.prompts import get_prompt
from app.rag import retrieve_scored
from app.tools import TOOLS_SCHEMA, execute_tool
from app.tracing import log_trace

MAX_STEPS = 4


def run_agent(question: str, channel: str = "api", llm=None) -> dict:
    started = time.perf_counter()
    trace_id = uuid.uuid4().hex
    llm = llm or get_llm()
    prompt_version, retriever = config.prompt_version(), config.retriever()

    # 1) Recuperar contexto (ordenado del más al menos relevante)
    scored = retrieve_scored(question, strategy=retriever)
    chunks = [c for c, _ in scored]
    context = "CONTEXTO:\n" + ("\n".join(f"[{c.id}] {c.text}" for c in chunks) or "(vacío)")
    messages = [
        {"role": "system", "content": get_prompt(prompt_version)},
        {"role": "system", "content": context},
        {"role": "user", "content": question},
    ]

    # 2) Loop de razonamiento + herramientas
    tool_calls, usage, answer = [], {"prompt_tokens": 0, "completion_tokens": 0}, None
    for _ in range(MAX_STEPS):
        resp = llm.chat(messages, TOOLS_SCHEMA)
        for k in usage:
            usage[k] += resp.usage.get(k, 0)
        if not resp.tool_calls:
            answer = resp.content
            break
        messages.append({"role": "assistant", "content": resp.content, "tool_calls": [
            {"id": tc.id, "type": "function",
             "function": {"name": tc.name, "arguments": json.dumps(tc.arguments, ensure_ascii=False)}}
            for tc in resp.tool_calls]})
        for tc in resp.tool_calls:
            result = execute_tool(tc.name, tc.arguments)
            tool_calls.append({"name": tc.name, "arguments": tc.arguments, "result": result})
            messages.append({"role": "tool", "tool_call_id": tc.id,
                             "content": json.dumps(result, ensure_ascii=False)})
    if answer is None:
        answer = "No pude completar la solicitud en el número máximo de pasos."

    # 3) Registrar traza y responder
    out = {
        "trace_id": trace_id,
        "answer": answer,
        "sources": list(dict.fromkeys(c.doc_id for c in chunks)),   # en orden de relevancia
        "retrieved": [{"id": c.id, "doc_id": c.doc_id, "score": s} for c, s in scored],
        "tool_calls": tool_calls,
        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
        "provider": llm.name,
        "model": llm.model,
        "config": {"retriever": retriever, "prompt_version": prompt_version},
        "usage": usage,
    }
    log_trace({"timestamp": datetime.now(timezone.utc).isoformat(), "channel": channel,
               "question": question, **out})
    return out
