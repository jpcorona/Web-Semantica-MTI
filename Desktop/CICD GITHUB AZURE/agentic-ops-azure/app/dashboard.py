"""Read-only telemetry for the classroom dashboard; never returns chat text."""
import json
from collections import Counter
from app.config import traces_path
from app.observability import percentile
from app.datadog import _estimated_cost_usd


def snapshot():
    path = traces_path()
    rows = []
    if path.exists():
        with path.open(encoding='utf-8') as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(e, dict) or e.get('channel') != 'api':
                    continue
                usage = e.get('usage') or {}
                a, b = usage.get('prompt_tokens', 0), usage.get('completion_tokens', 0)
                status = 'blocked' if e.get('blocked') else 'error' if e.get('error') else 'ok'
                cost = _estimated_cost_usd(e, a, b) if status == 'ok' else None
                rows.append(dict(timestamp=e.get('timestamp'), trace_id=e.get('trace_id'),
                    status=status, provider=e.get('provider'), model=e.get('model'),
                    prompt=(e.get('config') or {}).get('prompt_version'),
                    latency_ms=e.get('latency_ms', 0), input_tokens=a, output_tokens=b,
                    cost_usd=cost, tools=len(e.get('tool_calls') or [])))
    lat = [r['latency_ms'] for r in rows if r['status']=='ok']
    known = [r['cost_usd'] for r in rows if r['cost_usd'] is not None]
    return dict(requests=len(rows), statuses=dict(Counter(r['status'] for r in rows)),
        p50_ms=percentile(lat,.5), p95_ms=percentile(lat,.95),
        tokens=sum(r['input_tokens']+r['output_tokens'] for r in rows),
        cost_usd=sum(known), cost_known=len(known), tools=sum(r['tools'] for r in rows),
        recent=rows[-200:])
