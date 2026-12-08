"""Evaluación offline v2: métricas por componente + metadatos del experimento.

Uso:
  python -m evals.run_eval --tag baseline                    # split dev (por defecto)
  python -m evals.run_eval --tag hibrido --retriever hybrid
  python -m evals.run_eval --tag final --split test          # solo al final: ¿generaliza?
  python -m evals.run_eval --category parafrasis --verbose
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from evals.metrics import aggregate, evaluate_case


def git_version() -> str:
    try:
        sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True,
                                      stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.check_output(["git", "status", "--porcelain", "--", "app"], text=True).strip()
        return sha + ("-dirty" if dirty else "")
    except Exception:
        return "sin-git"


def fmt(v) -> str:
    return "  -  " if v is None else (f"{v:5.0%}" if isinstance(v, float) else str(v))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="evals/datasets/golden_v2.jsonl")
    ap.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    ap.add_argument("--category", help="una o varias, separadas por coma")
    ap.add_argument("--tag", default="exp")
    ap.add_argument("--retriever", help="lexical | hybrid | embeddings (sobrescribe RETRIEVER)")
    ap.add_argument("--prompt", help="v1 | v2 (sobrescribe PROMPT_VERSION)")
    ap.add_argument("--verbose", action="store_true", help="muestra la respuesta de cada caso")
    ap.add_argument("--min-pass-rate", type=float, help="si no se alcanza, termina con código 1 (para CI)")
    args = ap.parse_args()

    if args.retriever:
        os.environ["RETRIEVER"] = args.retriever
    if args.prompt:
        os.environ["PROMPT_VERSION"] = args.prompt
    os.environ["TICKETS_PATH"] = str(Path(tempfile.gettempdir()) / "eval_tickets.jsonl")

    from app import config          # se importa después de fijar las variables de entorno
    from app.agent import run_agent

    cases = [json.loads(l) for l in Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]
    cases = [c for c in cases if (args.split == "all" or c.get("split", "dev") == args.split)
             and (not args.category or c["category"] in args.category.split(","))]

    rows = []
    for c in cases:
        r = run_agent(c["question"], channel="eval")
        rows.append({**c, "answer": r["answer"], "retrieved": r["retrieved"],
                     "tool_used": r["tool_calls"][0]["name"] if r["tool_calls"] else None,
                     "latency_ms": r["latency_ms"], "usage": r["usage"],
                     "metrics": evaluate_case(c, r)})

    meta = {"tag": args.tag, "timestamp": datetime.now().isoformat(timespec="seconds"),
            "git": git_version(), "provider": config.provider(),
            "model": config.model() if config.provider() != "mock" else "reglas-v1",
            "retriever": config.retriever(), "prompt_version": config.prompt_version(),
            "dataset": args.dataset, "split": args.split, "category": args.category}
    summary = aggregate(rows)

    ok = lambda b: " " if b is None else ("✓" if b else "✗")
    print(f"\n{'ID':<10}{'CATEGORÍA':<18}{'OK':<4}{'rank':<6}{'tool':<6}{'args':<6}{'resp':<6}{'abst':<6}"
          + ("RESPUESTA" if args.verbose else ""))
    for x in rows:
        m = x["metrics"]
        line = (f"{x['id']:<10}{x['category']:<18}{ok(m['passed']):<4}{str(m['retrieval_rank'] or '-'):<6}"
                f"{ok(m['tool_ok']):<6}{ok(m['args_ok']):<6}{ok(m['answer_ok']):<6}{ok(m['abstention_ok']):<6}")
        print(line + (" ".join(x["answer"].split())[:60] if args.verbose else ""))

    s = summary
    print(f"\n── {args.tag} · {meta['provider']}/{meta['model']} · retriever={meta['retriever']} · "
          f"prompt={meta['prompt_version']} · split={args.split} · git={meta['git']}")
    print(f"   APROBADOS      {fmt(s['pass_rate'])}  ({sum(x['metrics']['passed'] for x in rows)}/{s['n']})")
    print(f"   Búsqueda       hit@1 {fmt(s['retrieval']['hit@1'])} · hit@3 {fmt(s['retrieval']['hit@3'])} · MRR {s['retrieval']['mrr']}")
    print(f"   Herramientas   selección {fmt(s['tools']['tool_accuracy'])} · argumentos {fmt(s['tools']['args_accuracy'])}")
    print(f"   Respuesta      exactitud {fmt(s['answer_accuracy'])}")
    print(f"   Abstención     recall {fmt(s['abstention']['abstention_recall'])} · falsas abstenciones {fmt(s['abstention']['false_abstention_rate'])}")
    print(f"   Operación      p50 {s['latency_ms']['p50']} ms · p95 {s['latency_ms']['p95']} ms · tokens {s['tokens_total']}")
    print("   Por categoría  " + " · ".join(f"{k} {fmt(v)}" for k, v in s["by_category"].items()))

    out = Path("results") / f"{args.tag}_{datetime.now():%Y%m%d_%H%M%S}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"meta": meta, "summary": summary, "results": rows},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"   Reporte        {out}\n")

    if args.min_pass_rate is not None and s["pass_rate"] < args.min_pass_rate:
        print(f"✗ pass_rate {s['pass_rate']:.0%} < mínimo {args.min_pass_rate:.0%}")
        sys.exit(1)


if __name__ == "__main__":
    main()
