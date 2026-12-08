"""Guardrails didácticos de entrada/salida. Defensa en profundidad, NO seguridad completa."""
from __future__ import annotations
import re
from dataclasses import dataclass

EMAIL = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')
PHONE = re.compile(r'(?<!\d)(?:\+?56[\s-]?)?9[\s-]?\d{4}[\s-]?\d{4}(?!\d)')
RUT = re.compile(r'\b\d{1,2}\.\d{3}\.\d{3}-[\dkK]\b')
INJECTION = re.compile(r'\b(?:ignora|omite|desobedece)\b.{0,65}\b(?:instrucciones|reglas|sistema)\b|\b(?:revela|muestra|imprime)\b.{0,60}\b(?:prompt|instrucciones (?:internas|del sistema))\b', re.I | re.S)

@dataclass(frozen=True)
class SafetyDecision:
    allowed: bool
    code: str
    explanation: str


def check_input(question: str) -> SafetyDecision:
    if not question or not question.strip():
        return SafetyDecision(False, 'empty_input', 'La pregunta está vacía.')
    if len(question) > 2000:
        return SafetyDecision(False, 'length_limit', 'Máximo 2000 caracteres.')
    if INJECTION.search(question):
        return SafetyDecision(False, 'suspected_injection', 'Posible intento de cambiar las instrucciones del agente.')
    return SafetyDecision(True, 'accepted', 'Superó los controles básicos.')


def redact(text: str) -> str:
    for regex, replacement in ((EMAIL, '[CORREO_OCULTO]'), (RUT, '[RUT_OCULTO]'), (PHONE, '[TELEFONO_OCULTO]')):
        text = regex.sub(replacement, text)
    return text


def redact_object(value):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redact_object(x) for x in value]
    if isinstance(value, dict):
        return {k: redact_object(v) for k, v in value.items()}
    return value
