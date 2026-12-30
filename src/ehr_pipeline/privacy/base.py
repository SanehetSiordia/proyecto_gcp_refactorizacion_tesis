"""Puertos de anonimización.

* ``Pseudonymizer``: seudónimo del NSS, hash de identificadores y desplazamiento de fechas.
  En GCP lo implementa Cloud KMS (una llave MAC), así que la llave nunca sale de KMS (paso 5).
* ``TextMasker``: enmascara texto libre. En GCP lo implementa Sensitive Data Protection (DLP).
"""

from collections.abc import Sequence
from typing import Protocol

from pydantic import SecretStr

from ehr_pipeline.domain import PatientId


class Pseudonymizer(Protocol):
    @property
    def version(self) -> str: ...

    def seudonimo(self, nss: SecretStr) -> PatientId:
        """Mismo NSS y misma llave dan siempre el mismo seudónimo."""
        ...

    def hash_identificador(self, valor: str) -> str:
        """Hash de un identificador del hospital, como el folio de una orden."""
        ...

    def desplazamiento_dias(self, nss: SecretStr) -> int:
        """Días que se restan a todas las fechas del paciente. Fijo por paciente: así se
        conservan los intervalos entre fechas, que el estudio necesita."""
        ...


class TextMasker(Protocol):
    @property
    def version(self) -> str: ...

    def enmascarar(self, textos: Sequence[str]) -> list[str]:
        """Recibe todos los textos de un documento juntos: una sola llamada a DLP por documento."""
        ...
