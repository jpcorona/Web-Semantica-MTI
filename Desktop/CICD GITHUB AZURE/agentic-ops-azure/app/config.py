"""Configuración central. Se lee en cada llamada para que los tests puedan cambiarla."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

KNOWLEDGE_DIR = ROOT / "app" / "knowledge"
DATA_DIR = ROOT / "app" / "data"


def provider() -> str:
    return os.getenv("LLM_PROVIDER", "mock").strip().lower()


def model() -> str:
    return os.getenv("LLM_MODEL", "gpt-4.1-mini")


def traces_path() -> Path:
    return Path(os.getenv("TRACES_PATH", ROOT / "traces" / "traces.jsonl"))


def tickets_path() -> Path:
    return Path(os.getenv("TICKETS_PATH", DATA_DIR / "tickets.jsonl"))


def retriever() -> str:
    """lexical (v0.1) | hybrid (sinónimos + n-gramas) | embeddings (requiere API de embeddings)."""
    return os.getenv("RETRIEVER", "lexical").strip().lower()


def prompt_version() -> str:
    return os.getenv("PROMPT_VERSION", "v1").strip().lower()


def embeddings_model() -> str:
    return os.getenv("EMBEDDINGS_MODEL", "nomic-embed-text")
