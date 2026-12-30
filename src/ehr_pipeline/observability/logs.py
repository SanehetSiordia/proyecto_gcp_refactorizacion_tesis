"""Logs en JSON de una línea, como los espera Cloud Logging, con dos defensas:

1. **Lista blanca de campos.** Solo los campos de ``CAMPOS_PERMITIDOS`` pasan del ``extra=``
   al log. Cualquier otro se descarta, aunque alguien escriba ``extra={"nss": ...}``.
2. **Redacción.** El mensaje y la traza de las excepciones se limpian de patrones de NSS,
   CURP y correo antes de escribirse.

La redacción es una red de seguridad, no un permiso: el código no debe registrar texto clínico.
"""

import json
import logging
import re
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any, Final

CAMPOS_PERMITIDOS: Final = frozenset(
    {
        "run_id",
        "doc_id",
        "etapa",
        "doc_type",
        "resultado",
        "duracion_ms",
        "conteo",
        "version_parser",
    }
)

_PATRONES: Final = (
    (re.compile(r"\b[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d\b", re.IGNORECASE), "[CURP]"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[CORREO]"),
    (re.compile(r"(?<!\d)\d{10,11}(?!\d)"), "[NSS]"),
)

_contexto: ContextVar[dict[str, Any] | None] = ContextVar("ehr_contexto_log", default=None)


def redactar(texto: str) -> str:
    """Reemplaza NSS (10 u 11 dígitos), CURP y correos por marcadores."""
    for patron, marcador in _PATRONES:
        texto = patron.sub(marcador, texto)
    return texto


def _solo_permitidos(campos: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in campos.items() if k in CAMPOS_PERMITIDOS}


@contextmanager
def en_contexto(**campos: Any) -> Iterator[None]:
    """Agrega campos (``run_id``, ``doc_id``...) a todos los logs dentro del bloque.

    Usa ``contextvars``: cada petición o tarea concurrente tiene su propio contexto.
    """
    desconocidos = set(campos) - CAMPOS_PERMITIDOS
    if desconocidos:
        raise ValueError(f"Campos de log no permitidos: {sorted(desconocidos)}")
    token = _contexto.set({**(_contexto.get() or {}), **campos})
    try:
        yield
    finally:
        _contexto.reset(token)


class FormateadorJson(logging.Formatter):
    """Una línea JSON por registro, con ``severity`` y ``message`` para Cloud Logging."""

    _ATRIBUTOS_ESTANDAR: Final = frozenset(
        set(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {"message", "asctime"}
    )

    def format(self, record: logging.LogRecord) -> str:
        extras = {k: v for k, v in vars(record).items() if k not in self._ATRIBUTOS_ESTANDAR}
        salida: dict[str, Any] = {
            "severity": record.levelname,
            "message": redactar(record.getMessage()),
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "logger": record.name,
            **_solo_permitidos(_contexto.get() or {}),
            **_solo_permitidos(extras),
        }
        if record.exc_info:
            salida["exception"] = redactar(self.formatException(record.exc_info))
        return json.dumps(salida, ensure_ascii=False, default=str)


def configurar_logging(nivel: str = "INFO") -> None:
    """Deja un solo handler a stdout con ``FormateadorJson`` en el logger raíz.

    Se puede llamar más de una vez: reemplaza los handlers, no los acumula.
    """
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(FormateadorJson())
    raiz = logging.getLogger()
    raiz.handlers[:] = [handler]
    raiz.setLevel(nivel)
