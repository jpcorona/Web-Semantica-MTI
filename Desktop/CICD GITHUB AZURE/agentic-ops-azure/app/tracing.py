"""Archivo JSONL local con redacción por defecto ANTES de la escritura.
No equivale a un sistema completo de prevención de filtraciones: es un primer control.

En Cloud Run el disco es efímero (vive en memoria y desaparece con la instancia):
por eso, con LOG_TO_STDOUT=1, también se emite un resumen sin texto a Cloud Logging.
"""
import json
from app.cloud import emit_structured
from app.config import traces_path
from app.datadog import emit_agent_event
from app.safety import redact_object

def log_trace(event: dict) -> None:
    path = traces_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    sanitized = redact_object(event)
    with path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(sanitized, ensure_ascii=False) + '\n')
    emit_structured(sanitized)
    emit_agent_event(sanitized)
