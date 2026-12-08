from evals.metrics import aggregate, evaluate_case


def _r(answer, docs=(), tool=None, args=None):
    return {"answer": answer, "retrieved": [{"id": d + "#x", "doc_id": d, "score": 1} for d in docs],
            "tool_calls": [{"name": tool, "arguments": args or {}, "result": {}}] if tool else [],
            "latency_ms": 1.0, "usage": {}}


CASE = {"expected_tool": None, "expected_args": {}, "must_include": ["30 días"],
        "expected_source": "POL-01", "expected_abstain": False}


def test_rank_y_aprobado():
    m = evaluate_case(CASE, _r("Plazo de 30 días [POL-01]", ["POL-02", "POL-01"]))
    assert m["retrieval_rank"] == 2 and m["hit1"] is False and m["hit3"] and m["passed"]


def test_falsa_abstencion():
    m = evaluate_case(CASE, _r("No tengo información sobre eso en la base de conocimiento.", []))
    assert m["abstained"] and not m["abstention_ok"] and not m["passed"]


def test_argumentos_numericos():
    case = {**CASE, "expected_tool": "calcular_envio", "expected_args": {"monto": 300},
            "must_include": [], "expected_source": None}
    assert evaluate_case(case, _r("ok", tool="calcular_envio", args={"monto": "300"}))["args_ok"]


def test_aggregate_mrr():
    rows = []
    for docs in (["POL-01"], ["POL-02", "POL-01"]):
        r = _r("30 días", docs)
        rows.append({**CASE, "category": "rag", "latency_ms": 1.0, "usage": {},
                     "metrics": evaluate_case(CASE, r)})
    assert aggregate(rows)["retrieval"]["mrr"] == 0.75
