"""Base de todos los modelos del dominio: inmutables, sin campos extra y validados.

``hide_input_in_errors``: sin esto, un ``ValidationError`` incluye el valor recibido
(``input_value='...'``), y un NSS mal formado terminaría en una traza o un log.

Clasificación de campos para anonimizar (la usa ``privacy.Deidentifier``):

* Por omisión, **todo campo de texto se enmascara**. Así, un campo nuevo queda protegido
  aunque nadie se acuerde de él.
* ``campos_estructurados``: textos que no son libres (nombres de sección, códigos CIE-10,
  valores de laboratorio) y se conservan tal cual.
* ``campos_identificador``: identificadores del hospital que se reemplazan por su hash.
"""

from typing import ClassVar

from pydantic import BaseModel, ConfigDict


class ModeloDominio(BaseModel):
    campos_estructurados: ClassVar[frozenset[str]] = frozenset()
    campos_identificador: ClassVar[frozenset[str]] = frozenset()

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
        validate_default=True,
        hide_input_in_errors=True,
    )
