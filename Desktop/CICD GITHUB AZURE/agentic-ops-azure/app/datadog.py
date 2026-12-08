"""Best-effort Datadog log and DogStatsD export for agent metadata."""
from __future__ import annotations

import json
import logging
import math
import os
import queue
import socket
import threading
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)
_log_queue: queue.Queue[dict] = queue.Queue(maxsize=256)
_worker_lock = threading.Lock()
_worker_started = False

_DATADOG_SITES = {
    "datadoghq.com",
    "us3.datadoghq.com",
    "us5.datadoghq.com",
    "datadoghq.eu",
    "ap1.datadoghq.com",
    "ap2.datadoghq.com",
    "ddog-gov.com",
    "us1.ddog-gov.com",
    "us2.ddog-gov.com",
}
_MODEL_PRICING_USD_PER_MILLION_TOKENS = {
    "gpt-4.1-mini": (0.40, 1.60),
}


def _estimated_cost_usd(event: dict, prompt_tokens: int, completion_tokens: int) -> float | None:
    provider = event.get("provider")
    if provider == "mock":
        return 0.0
    if provider != "openai" or os.getenv("OPENAI_BASE_URL"):
        return None

    rates = _MODEL_PRICING_USD_PER_MILLION_TOKENS.get(event.get("model"))
    if rates is None:
        return None
    try:
        input_rate = float(os.getenv("LLM_INPUT_COST_USD_PER_1M_TOKENS", str(rates[0])))
        output_rate = float(os.getenv("LLM_OUTPUT_COST_USD_PER_1M_TOKENS", str(rates[1])))
    except ValueError:
        logger.error("Estimated cost metric disabled: invalid LLM token pricing")
        return None
    if not all(math.isfinite(rate) and rate >= 0 for rate in (input_rate, output_rate)):
        logger.error("Estimated cost metric disabled: invalid LLM token pricing")
        return None
    return (prompt_tokens * input_rate + completion_tokens * output_rate) / 1_000_000


def _metric_packets(event: dict) -> list[tuple[str, float, str, list[str]]]:
    config = event.get("config") or {}
    usage = event.get("usage") or {}
    tags = [
        f"env:{os.getenv('DD_ENV', 'azure')}",
        f"provider:{event.get('provider', 'unknown')}",
        f"model:{event.get('model', 'unknown')}",
        f"retriever:{config.get('retriever', 'unknown')}",
    ]
    packets: list[tuple[str, float, str, list[str]]] = [
        ("agenticops.requests", 1, "c", tags),
        ("agenticops.request.latency_ms", float(event.get("latency_ms", 0)), "d", tags),
    ]
    prompt_tokens = usage.get("prompt_tokens", 0)
    completion_tokens = usage.get("completion_tokens", 0)
    for token_type in ("prompt_tokens", "completion_tokens"):
        count = usage.get(token_type, 0)
        if isinstance(count, (int, float)) and count > 0:
            packets.append((f"agenticops.llm.{token_type}", count, "c", tags))
    latency_ms = event.get("latency_ms", 0)
    if (isinstance(completion_tokens, (int, float)) and completion_tokens > 0
            and isinstance(latency_ms, (int, float)) and latency_ms > 0):
        packets.append((
            "agenticops.response.tokens_per_second",
            completion_tokens / (latency_ms / 1000),
            "d",
            tags,
        ))
    if (isinstance(prompt_tokens, int) and prompt_tokens >= 0
            and isinstance(completion_tokens, int) and completion_tokens >= 0):
        cost = _estimated_cost_usd(event, prompt_tokens, completion_tokens)
        if cost is not None:
            packets.append(("agenticops.llm.estimated_cost_usd", cost, "d", tags))
    for tool in event.get("tool_calls") or []:
        name = tool.get("name") if isinstance(tool, dict) else None
        if name:
            packets.append(("agenticops.tool.calls", 1, "c", [*tags, f"tool:{name}"]))
    return packets


def _log_entry(event: dict) -> dict:
    usage = event.get("usage") or {}
    tools = [
        tool["name"]
        for tool in event.get("tool_calls") or []
        if isinstance(tool, dict) and isinstance(tool.get("name"), str)
    ]
    return {
        "message": f"agent_request trace_id={event.get('trace_id')}",
        "ddsource": "agenticops",
        "service": os.getenv("DD_SERVICE", "agenticops-api"),
        "ddtags": f"env:{os.getenv('DD_ENV', 'azure')},version:{os.getenv('DD_VERSION', '1.0.0')}",
        "agent_trace_id": event.get("trace_id"),
        "channel": event.get("channel"),
        "latency_ms": event.get("latency_ms"),
        "provider": event.get("provider"),
        "model": event.get("model"),
        "tools": tools,
        "sources": event.get("sources"),
        "config": event.get("config"),
        "usage": {
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
        },
    }


def _send_log(entry: dict) -> None:
    api_key = os.getenv("DD_API_KEY", "").strip()
    if not api_key:
        return
    site = os.getenv("DD_SITE", "datadoghq.com").strip().lower()
    if site not in _DATADOG_SITES:
        logger.error("Datadog log export disabled: unsupported DD_SITE")
        return
    request = urllib.request.Request(
        f"https://http-intake.logs.{site}/api/v2/logs",
        data=json.dumps([entry], ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "DD-API-KEY": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            if response.status >= 300:
                logger.warning("Datadog log export returned HTTP %s", response.status)
    except urllib.error.HTTPError as exc:
        logger.warning("Datadog log export returned HTTP %s", exc.code)
    except (urllib.error.URLError, TimeoutError, OSError):
        logger.warning("Datadog log export failed; the chat response is unaffected")


def _log_worker() -> None:
    while True:
        entry = _log_queue.get()
        try:
            _send_log(entry)
        finally:
            _log_queue.task_done()


def _queue_log(entry: dict) -> None:
    global _worker_started
    with _worker_lock:
        if not _worker_started:
            threading.Thread(target=_log_worker, name="datadog-log-export", daemon=True).start()
            _worker_started = True
    try:
        _log_queue.put_nowait(entry)
    except queue.Full:
        logger.warning("Datadog log queue is full; dropping one metadata event")


def _send_metric(packet: tuple[str, float, str, list[str]]) -> None:
    name, value, metric_type, tags = packet
    message = f"{name}:{value}|{metric_type}|#"+",".join(tags)
    try:
        host = os.getenv("DD_AGENT_HOST", "127.0.0.1")
        port = int(os.getenv("DD_DOGSTATSD_PORT", "8125"))
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
            client.sendto(message.encode("utf-8"), (host, port))
    except (OSError, ValueError):
        logger.warning("Datadog DogStatsD metric export failed")


def emit_agent_event(event: dict) -> None:
    if not os.getenv("DD_API_KEY", "").strip():
        return
    for packet in _metric_packets(event):
        _send_metric(packet)
    _queue_log(_log_entry(event))
