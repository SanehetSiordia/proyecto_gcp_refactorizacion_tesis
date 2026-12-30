"""Base de todos los modelos del dominio: inmutables, sin campos extra y validados.

``hide_input_in_errors``: sin esto, un ``ValidationError`` incluye el valor recibido
(``input_value='...'``), y un NSS mal formado terminaría en una traza o un log.
"""

from pydantic import BaseModel, ConfigDict


class ModeloDominio(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
        validate_default=True,
        hide_input_in_errors=True,
    )
