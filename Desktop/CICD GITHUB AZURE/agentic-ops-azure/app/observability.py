"""Agregación local de trazas JSONL de la sesión. No es un backend de producción."""
from __future__ import annotations
import json
from pathlib import Path
from statistics import median
from math import ceil

def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    seq = sorted(values)
    return round(seq[max(0, ceil(len(seq) * p) - 1)], 1)

def summarize(path: Path) -> dict:
    if not path.exists():
        return {'requests': 0, 'p50_ms': 0, 'p95_ms': 0, 'calls': 0, 'blocked': 0, 'providers': {}}
    rows = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    values = [float(x['latency_ms']) for x in rows if isinstance(x.get('latency_ms'), (int, float))]
    providers = {}
    for r in rows:
        p = r.get('provider', 'unknown')
        providers[p] = providers.get(p, 0) + 1
    return {'requests': len(rows), 'p50_ms': percentile(values, .5), 'p95_ms': percentile(values, .95),
            'calls': sum(len(r.get('tool_calls') or []) for r in rows),
            'blocked': sum(bool(r.get('blocked')) for r in rows), 'providers': providers}
