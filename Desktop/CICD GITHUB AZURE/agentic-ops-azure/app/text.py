"""Utilidades de texto: normalizar y 'stemming' de pobre (prefijo de 5 letras)."""
import re
import unicodedata

STOPWORDS = set("""
a al algo como con cual cuales cuando cuanto cuanta de del desde donde el ella en entre es esta este
esto hay la las lo los me mi mis muy no o para pero por puedo que se si sin sobre su sus te tiene un
una uno y ya son ser debo hace hacer cual cuales quien
""".split())


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFD", text.casefold())
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def stems(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9:/]+", normalize(text))
    return [w[:5] for w in words if w not in STOPWORDS and len(w) >= 2]
