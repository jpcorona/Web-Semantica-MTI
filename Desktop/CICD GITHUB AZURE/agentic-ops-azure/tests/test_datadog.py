from app.datadog import _log_entry, _metric_packets


def test_datadog_log_contains_only_metadata():
    entry = _log_entry({
        "trace_id": "trace-1",
        "question": "private question",
        "answer": "private answer",
        "provider": "openai",
        "model": "gpt-4.1-mini",
        "latency_ms": 12.5,
        "channel": "api",
        "sources": ["POL-01"],
        "tool_calls": [{"name": "consultar_pedido", "arguments": {"pedido_id": "PED-1001"}}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 4},
        "config": {"retriever": "hybrid"},
    })

    serialized = str(entry)
    assert "private question" not in serialized
    assert "private answer" not in serialized
    assert "PED-1001" not in serialized
    assert entry["usage"] == {"prompt_tokens": 12, "completion_tokens": 4}
    assert entry["tools"] == ["consultar_pedido"]


def test_datadog_metrics_include_token_usage_and_low_cardinality_tags(monkeypatch):
    monkeypatch.setenv("DD_ENV", "test")
    packets = _metric_packets({
        "provider": "openai",
        "model": "gpt-4.1-mini",
        "latency_ms": 12.5,
        "question": "must not become a tag",
        "config": {"retriever": "hybrid"},
        "usage": {"prompt_tokens": 12, "completion_tokens": 4},
        "tool_calls": [{"name": "consultar_stock", "arguments": {"sku": "SKU-101"}}],
    })

    names = [packet[0] for packet in packets]
    assert "agenticops.requests" in names
    assert "agenticops.request.latency_ms" in names
    assert "agenticops.llm.prompt_tokens" in names
    assert "agenticops.llm.completion_tokens" in names
    assert "agenticops.llm.estimated_cost_usd" in names
    assert "agenticops.response.tokens_per_second" in names
    assert "agenticops.tool.calls" in names
    assert all("SKU-101" not in str(packet) for packet in packets)


def test_datadog_cost_metric_omitted_for_unknown_model():
    packets = _metric_packets({
        "provider": "openai",
        "model": "custom-model",
        "latency_ms": 1000,
        "usage": {"prompt_tokens": 100, "completion_tokens": 50},
    })

    assert "agenticops.llm.estimated_cost_usd" not in [packet[0] for packet in packets]


def test_datadog_cost_metric_respects_configured_rates(monkeypatch):
    monkeypatch.setenv("LLM_INPUT_COST_USD_PER_1M_TOKENS", "2")
    monkeypatch.setenv("LLM_OUTPUT_COST_USD_PER_1M_TOKENS", "4")
    packets = _metric_packets({
        "provider": "openai",
        "model": "gpt-4.1-mini",
        "usage": {"prompt_tokens": 1000, "completion_tokens": 500},
    })

    cost = next(packet for packet in packets if packet[0] == "agenticops.llm.estimated_cost_usd")
    assert cost[1] == 0.004
