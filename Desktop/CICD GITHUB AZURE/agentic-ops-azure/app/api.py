"""API didáctica: rutas protegidas por controles básicos. No apta para público real sin auth, rate limits, etc."""
import time
import uuid
from datetime import datetime, timezone
from fastapi import FastAPI, Request, HTTPException
from app.dashboard import snapshot
from app.tracing import log_trace
from pydantic import BaseModel, Field
from app import cloud, config
from app.agent import run_agent
from app.safety import check_input, redact_object

app = FastAPI(title='AgenticOps | Andina Distribución', version=cloud.app_version())


@app.middleware('http')
async def cloud_trace_context(request: Request, call_next):
    # ACA puede propagar traceparent (W3C); se conserva X-Cloud-Trace-Context por compatibilidad.
    cloud.set_trace_header(request.headers.get('x-cloud-trace-context'),
                           request.headers.get('traceparent'))
    return await call_next(request)


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)

@app.get('/health')
def health():
    return {'status': 'ok', 'version': app.version, 'provider': config.provider(),
            'platform': cloud.platform(), 'revision': cloud.revision() or 'local'}


@app.get("/metrics/summary")
def metrics_summary():
    return snapshot()


@app.post('/chat')
@app.post('/chat/seguro', include_in_schema=False)
def chat(req: ChatRequest):
    started = time.perf_counter()
    def record(**fields):
        log_trace(dict(timestamp=datetime.now(timezone.utc).isoformat(), channel="api",
                       trace_id=uuid.uuid4().hex, provider=config.provider(), model=config.model(),
                       latency_ms=round((time.perf_counter()-started)*1000, 1), **fields))
    decision = check_input(req.question)
    if not decision.allowed:
        record(blocked=True, reason_code=decision.code)
        return {'blocked': True, 'reason_code': decision.code,
                'explanation': decision.explanation, 'answer': None, 'trace_id': None}
    try:
        result = run_agent(req.question, channel='api')
    except Exception:
        record(error=True)
        raise HTTPException(status_code=502, detail='Error al ejecutar el agente') from None
    return {'blocked': False, 'reason_code': 'accepted', **redact_object(result)}
