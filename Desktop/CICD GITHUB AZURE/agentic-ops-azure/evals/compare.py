"""Compara dos corridas de evaluación: ¿qué mejoró, qué empeoró y qué casos cambiaron?

Uso:  python -m evals.compare results/A.json results/B.json
      python -m evals.compare --last 2          # las dos corridas más recientes
"""
import argparse
import json
from pathlib import Path

METRICS = [
    ("Aprobados", ("pass_rate",)),
    ("Búsqueda hit@1", ("retrieval", "hit@1")),
    ("Búsqueda hit@3", ("retrieval", "hit@3")),
    ("Búsqueda MRR", ("retrieval", "mrr")),
    ("Herramienta selección", ("tools", "tool_accuracy")),
    ("Herramienta argumentos", ("tools", "args_accuracy")),
    ("Respuesta exactitud", ("answer_accuracy",)),
    ("Abstención recall", ("abstention", "abstention_recall")),
    ("Falsas abstenciones ↓", ("abstention", "false_abstention_rate")),
    ("Latencia p50 ms ↓", ("latency_ms", "p50")),
    ("Tokens ↓", ("tokens_total",)),
]
LOWER_IS_BETTER = {"Falsas abstenciones ↓", "Latencia p50 ms ↓", "Tokens ↓"}

#test. cambio
def get(d, path):
    for p in path:
        d = d.get(p) if isinstance(d, dict) else None
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--last", type=int)
    args = ap.parse_args()
    files = args.files or [str(p) for p in sorted(Path("results").glob("*.json"),
                                                   key=lambda p: p.stat().st_mtime)[-(args.last or 2):]]
    a, b = (json.loads(Path(f).read_text(encoding="utf-8")) for f in files[:2])

    print(f"\nA = {a['meta']['tag']:<14} retriever={a['meta']['retriever']:<10} prompt={a['meta']['prompt_version']} "
          f"{a['meta']['provider']} split={a['meta']['split']} git={a['meta']['git']}")
    print(f"B = {b['meta']['tag']:<14} retriever={b['meta']['retriever']:<10} prompt={b['meta']['prompt_version']} "
          f"{b['meta']['provider']} split={b['meta']['split']} git={b['meta']['git']}")
    if a["meta"]["split"] != b["meta"]["split"] or a["meta"]["dataset"] != b["meta"]["dataset"]:
        print("⚠️  Ojo: A y B no usan el mismo dataset/split. La comparación no es justa.")

    print(f"\n{'MÉTRICA':<26}{'A':>9}{'B':>9}{'Δ':>9}")
    for name, path in METRICS:
        va, vb = get(a["summary"], path), get(b["summary"], path)
        if va is None or vb is None:
            continue
        delta = vb - va
        better = (delta < 0) if name in LOWER_IS_BETTER else (delta > 0)
        mark = "" if abs(delta) < 1e-9 else (" ▲" if better else " ▼")
        f = (lambda v: f"{v:.0%}") if isinstance(va, float) and va <= 1 and "ms" not in name else (lambda v: f"{v:g}")
        print(f"{name:<26}{f(va):>9}{f(vb):>9}{(('+' if delta > 0 else '') + f(delta)):>9}{mark}")

    ra = {x["id"]: x for x in a["results"]}
    rb = {x["id"]: x for x in b["results"]}
    common = [i for i in ra if i in rb]
    fixed = [i for i in common if not ra[i]["metrics"]["passed"] and rb[i]["metrics"]["passed"]]
    broken = [i for i in common if ra[i]["metrics"]["passed"] and not rb[i]["metrics"]["passed"]]
    print(f"\n✅ Arreglados ({len(fixed)}): {', '.join(fixed) or '-'}")
    print(f"❌ REGRESIONES ({len(broken)}): {', '.join(broken) or '-'}")
    for i in broken:
        print(f"   {i}: «{' '.join(rb[i]['answer'].split())[:90]}»")
    print()


if __name__ == "__main__":
    main()
