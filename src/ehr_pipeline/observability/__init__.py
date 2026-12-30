"""Logs estructurados sin datos personales."""

from ehr_pipeline.observability.logs import (
    CAMPOS_PERMITIDOS,
    FormateadorJson,
    configurar_logging,
    en_contexto,
    redactar,
)

__all__ = ["CAMPOS_PERMITIDOS", "FormateadorJson", "configurar_logging", "en_contexto", "redactar"]
