"""Identificadores del dominio.

* ``Nss`` es el identificador **real** del paciente. Se guarda como ``SecretStr``: su ``repr``,
  ``str`` y ``model_dump`` muestran asteriscos, así que no aparece por accidente en logs,
  trazas ni serializaciones. Solo el ``Deidentifier`` lo lee, con ``get_secret_value()``.
* ``PatientId`` es el seudónimo (HMAC-SHA256 del NSS, en hexadecimal). Es lo único que sale
  del proceso.
* ``DocId`` es el sha256 del PDF: identifica el documento y hace idempotente la ingesta.
"""

import re
from typing import Annotated, Final

from pydantic import AfterValidator, SecretStr, StringConstraints

_PATRON_NSS: Final = re.compile(r"\d{11}")
PATRON_SHA256: Final = r"^[0-9a-f]{64}$"


def _validar_nss(valor: SecretStr) -> SecretStr:
    # El mensaje de error no incluye el valor: pydantic lo mostraría en la excepción.
    if not _PATRON_NSS.fullmatch(valor.get_secret_value()):
        raise ValueError("el NSS debe tener exactamente 11 dígitos")
    return valor


Nss = Annotated[SecretStr, AfterValidator(_validar_nss)]
PatientId = Annotated[str, StringConstraints(pattern=PATRON_SHA256)]
DocId = Annotated[str, StringConstraints(pattern=PATRON_SHA256)]
