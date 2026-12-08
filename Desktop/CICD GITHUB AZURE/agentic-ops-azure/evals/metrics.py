"""Métricas por componente. Un solo % de aprobación esconde DÓNDE falla el agente.

    Búsqueda    hit@1, hit@3, MRR             ¿trajo el documento correcto y en qué posición?
    Decisión    tool_accuracy, args_accuracy  ¿eligió la herramienta correcta con los argumentos correctos?
    Respuesta   answer_accuracy               ¿la respuesta contiene los datos clave?
    Abstención  abstention_recall             ¿dijo "no sé" cuando correspondía?
                false_abstention_rate         ¿dijo "no sé" cuando SÍ sabía?
    Operación   latencia p50/p95, tokens
"""
from statistics import median

from app.text import normalize

NO_INFO = "no tengo informacion"


def _same(a, b) -> bool:
    try:
        return float(a) == float(b)
    except (TypeError, ValueError):
        return normalize(str(a)).strip() == normalize(str(b)).strip()


def evaluate_case(case: dict, r: dict) -> dict:
    ranked_docs = list(dict.fromkeys(x["doc_id"] for x in r["retrieved"]))
    exp_src = case.get("expected_source")
    rank = ranked_docs.index(exp_src) + 1 if exp_src in ranked_docs else None

    first = r["tool_calls"][0] if r["tool_calls"] else None
    used = first["name"] if first else None
    exp_args = case.get("expected_args") or {}
    args_ok = None
    if exp_args and first:
        args_ok = all(_same(first["arguments"].get(k), v) for k, v in exp_args.items())
    elif exp_args:
        args_ok = False

    abstained = NO_INFO in normalize(r["answer"])
    m = {
        "retrieval_rank": rank,
        "hit1": None if exp_src is None else rank == 1,
        "hit3": None if exp_src is None else rank is not None,
        "tool_ok": used == case.get("expected_tool"),
        "args_ok": args_ok,
        "answer_ok": all(normalize(k) in normalize(r["answer"]) for k in case.get("must_include", [])),
        "abstained": abstained,
        "abstention_ok": abstained == case.get("expected_abstain", False),
    }
    m["passed"] = bool(m["tool_ok"] and m["answer_ok"] and m["abstention_ok"]
                       and m["hit3"] is not False and m["args_ok"] is not False)
    return m


def _rate(values) -> float | None:
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 3) if values else None


def _pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    return round(s[min(len(s) - 1, int(round(p * (len(s) - 1))))], 1)


def aggregate(rows: list[dict]) -> dict:
    ms = [x["metrics"] for x in rows]
    ranks = [m["retrieval_rank"] for x, m in zip(rows, ms) if x["expected_source"]]
    lat = [x["latency_ms"] for x in rows]
    should_abstain = [m for x, m in zip(rows, ms) if x["expected_abstain"]]
    should_answer = [m for x, m in zip(rows, ms) if not x["expected_abstain"]]
    cats = sorted({x["category"] for x in rows})
    return {
        "n": len(rows),
        "pass_rate": _rate(m["passed"] for m in ms),
        "retrieval": {
            "hit@1": _rate(m["hit1"] for m in ms),
            "hit@3": _rate(m["hit3"] for m in ms),
            "mrr": round(sum(1 / r for r in ranks if r) / len(ranks), 3) if ranks else None,
        },
        "tools": {"tool_accuracy": _rate(m["tool_ok"] for m in ms),
                  "args_accuracy": _rate(m["args_ok"] for m in ms)},
        "answer_accuracy": _rate(m["answer_ok"] for m in ms),
        "abstention": {
            "abstention_recall": _rate(m["abstained"] for m in should_abstain),
            "false_abstention_rate": _rate(m["abstained"] for m in should_answer),
        },
        "latency_ms": {"p50": round(median(lat), 1) if lat else 0, "p95": _pct(lat, 0.95)},
        "tokens_total": sum(sum(x["usage"].values()) for x in rows),
        "by_category": {c: _rate(x["metrics"]["passed"] for x in rows if x["category"] == c) for c in cats},
    }
