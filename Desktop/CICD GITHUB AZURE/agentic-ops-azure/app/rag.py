"""Recuperación (la 'R' de RAG) con estrategias intercambiables, para poder MEDIRLAS.

    RETRIEVER=lexical     v0.1: términos compartidos ponderados por IDF
    RETRIEVER=hybrid      lexical + expansión con sinónimos del dominio + n-gramas de caracteres
    RETRIEVER=embeddings  similitud semántica con un modelo de embeddings (OpenAI-compatible / Ollama)
"""
import hashlib
import json
import math
import os
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

from app import config
from app.config import DATA_DIR, KNOWLEDGE_DIR, ROOT
from app.text import normalize, stems


@dataclass(frozen=True)
class Chunk:
    id: str        # p. ej. "POL-01#plazo"
    doc_id: str    # p. ej. "POL-01"
    title: str
    text: str


# Umbral mínimo por estrategia: por debajo, el agente debe abstenerse.
MIN_SCORE = {"lexical": 1.5, "hybrid": 1.5, "embeddings": 0.55}


@lru_cache(maxsize=1)
def load_chunks() -> tuple[Chunk, ...]:
    chunks = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
        doc_id = path.stem.split("_")[0]
        section, lines = None, []
        for line in path.read_text(encoding="utf-8").splitlines() + ["## __fin__"]:
            if line.startswith("## "):
                if section and lines:
                    slug = section.lower().replace(" ", "-")
                    chunks.append(Chunk(f"{doc_id}#{slug}", doc_id, section, " ".join(lines).strip()))
                section, lines = line[3:].strip(), []
            elif not line.startswith("# ") and line.strip():
                lines.append(line.strip())
    return tuple(chunks)


def _full(c: Chunk) -> str:
    return c.title + " " + c.text


# ---------- 1) Léxica (v0.1) ----------
@lru_cache(maxsize=1)
def _idf() -> dict[str, float]:
    chunks = load_chunks()
    df: dict[str, int] = {}
    for c in chunks:
        for s in set(stems(_full(c))):
            df[s] = df.get(s, 0) + 1
    n = len(chunks)
    return {s: math.log(1 + n / d) for s, d in df.items()}


def score(query: str, text: str) -> float:
    """Puntaje léxico: suma del IDF de los términos compartidos."""
    idf = _idf()
    q, t = set(stems(query)), set(stems(text))
    return sum(idf.get(s, 0.0) for s in q & t)


# ---------- 2) Híbrida ----------
@lru_cache(maxsize=1)
def _synonyms() -> dict[str, list[str]]:
    raw = json.loads((DATA_DIR / "sinonimos.json").read_text(encoding="utf-8"))
    return {normalize(k): v for k, v in raw.items() if not k.startswith("_")}


def expand(query: str) -> str:
    """Agrega a la consulta las palabras del glosario (query expansion)."""
    words = re.findall(r"[a-z0-9]+", normalize(query))
    extra = [syn for w in words for syn in _synonyms().get(w, [])]
    return query + (" " + " ".join(extra) if extra else "")


def _ngrams(text: str, n: int = 3) -> Counter:
    words = [w for w in re.findall(r"[a-z0-9]+", normalize(text)) if len(w) > 3]
    return Counter(g for w in words for g in (f" {w} "[i:i + n] for i in range(len(w) + 3 - n)))


def ngram_cosine(a: str, b: str) -> float:
    va, vb = _ngrams(a), _ngrams(b)
    dot = sum(va[g] * vb[g] for g in va.keys() & vb.keys())
    na, nb = math.sqrt(sum(v * v for v in va.values())), math.sqrt(sum(v * v for v in vb.values()))
    return dot / (na * nb) if na and nb else 0.0


def hybrid_score(query: str, text: str) -> float:
    """Léxico sobre la consulta expandida + similitud de n-gramas (tolera typos y variaciones)."""
    return score(expand(query), text) + 3.0 * ngram_cosine(query, text)


# ---------- 3) Embeddings ----------
_CACHE_DIR = ROOT / ".cache"


def _embed(texts: list[str]) -> list[list[float]]:
    from openai import OpenAI
    client = OpenAI(base_url=os.getenv("EMBEDDINGS_BASE_URL") or os.getenv("OPENAI_BASE_URL") or None,
                    api_key=os.getenv("OPENAI_API_KEY") or "ollama")
    resp = client.embeddings.create(model=config.embeddings_model(), input=texts)
    return [d.embedding for d in resp.data]


@lru_cache(maxsize=4)
def _chunk_vectors(model: str) -> list[list[float]]:
    """Embeddings de los chunks, cacheados en disco (no recalcular en cada corrida = ahorro de costo)."""
    chunks = load_chunks()
    key = hashlib.sha1((model + "".join(_full(c) for c in chunks)).encode()).hexdigest()[:12]
    path = _CACHE_DIR / f"emb_{model.replace(':', '_').replace('/', '_')}_{key}.json"
    if path.exists():
        return json.loads(path.read_text())
    vectors = _embed([_full(c) for c in chunks])
    _CACHE_DIR.mkdir(exist_ok=True)
    path.write_text(json.dumps(vectors))
    return vectors


def _cos(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)) or 1)


# ---------- API pública ----------
def similarity(query: str, text: str, strategy: str | None = None) -> float:
    """Similitud para comparar consulta vs. una oración (la usa el generador simulado)."""
    strategy = strategy or config.retriever()
    return score(query, text) if strategy == "lexical" else hybrid_score(query, text)


def retrieve_scored(query: str, k: int = 3, strategy: str | None = None) -> list[tuple[Chunk, float]]:
    strategy = strategy or config.retriever()
    chunks = load_chunks()
    if strategy == "lexical":
        scored = [(c, score(query, _full(c))) for c in chunks]
    elif strategy == "hybrid":
        scored = [(c, hybrid_score(query, _full(c))) for c in chunks]
    elif strategy == "embeddings":
        qv = _embed([query])[0]
        scored = [(c, _cos(qv, v)) for c, v in zip(chunks, _chunk_vectors(config.embeddings_model()))]
    else:
        raise ValueError(f"RETRIEVER desconocido: {strategy}")
    ranked = sorted(scored, key=lambda x: x[1], reverse=True)[:k]
    return [(c, round(s, 3)) for c, s in ranked if s >= MIN_SCORE[strategy]]


def retrieve(query: str, k: int = 3, strategy: str | None = None) -> list[Chunk]:
    return [c for c, _ in retrieve_scored(query, k, strategy)]
