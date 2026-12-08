"""Barrido del umbral de abstención: ¿desde qué puntaje el agente debe decir "no sé"?

Subir el umbral → se abstiene más en lo que no sabe (bien) pero también en lo que SÍ sabe (mal).
No existe un umbral "correcto": existe un trade-off que el negocio debe decidir.

Uso:  python -m evals.threshold_sweep --retriever hybrid [--split all]
"""
import argparse
import json
import os
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="evals/datasets/golden_v2.jsonl")
    ap.add_argument("--split", default="all", choices=["dev", "test", "all"])
    ap.add_argument("--retriever", default=None)
    ap.add_argument("--steps", type=int, default=10)
    args = ap.parse_args()
    if args.retriever:
        os.environ["RETRIEVER"] = args.retriever
    from app import config
    import app.rag as rag
    from app.rag import retrieve_scored

    cases = [json.loads(l) for l in Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]
    # Solo preguntas de conocimiento: las de herramientas no dependen del umbral.
    cases = [c for c in cases if not c["expected_tool"] and (args.split == "all" or c["split"] == args.split)]
    raw = []
    saved = dict(rag.MIN_SCORE)
    rag.MIN_SCORE[config.retriever()] = -1e9   # sin umbral: puntaje crudo del mejor chunk
    for c in cases:
        r = retrieve_scored(c["question"], k=1)
        raw.append((r[0][1] if r else 0.0, c["expected_abstain"], c["id"]))
    rag.MIN_SCORE.update(saved)

    scores = sorted(s for s, _, _ in raw)
    lo, hi = scores[0], scores[-1]
    n_out = sum(a for _, a, _ in raw)
    n_in = len(raw) - n_out
    print(f"\nretriever={config.retriever()} · {n_in} preguntas que SÍ debe responder · {n_out} que debe rechazar")
    print(f"umbral actual = {saved[config.retriever()]}\n")
    print(f"{'UMBRAL':>8}  {'rechaza bien':>13}  {'rechaza mal':>12}   ")
    for i in range(args.steps + 1):
        t = lo + (hi - lo) * i / args.steps * 0.5
        good = sum(1 for s, a, _ in raw if a and s < t)
        bad = sum(1 for s, a, _ in raw if not a and s < t)
        bar = "█" * good + "░" * bad
        print(f"{t:8.2f}  {good:>6}/{n_out:<6}  {bad:>6}/{n_in:<5}  {bar}")
    print("\n█ = rechazo correcto (fuera de alcance)   ░ = falsa abstención (sabía y dijo 'no sé')\n")


if __name__ == "__main__":
    main()
