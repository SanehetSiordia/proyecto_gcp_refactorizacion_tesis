"""Implementaciones locales de los puertos de anonimización.

``HmacPseudonymizer`` usa HMAC-SHA256 con una llave en memoria. Sirve para pruebas y para el
ambiente ``local`` con datos sintéticos. **No es para datos reales**: en GCP la llave vive en KMS.
"""

import hashlib
import hmac
from collections.abc import Sequence

from pydantic import SecretStr

from ehr_pipeline.domain import PatientId
from ehr_pipeline.observability import redactar

DIAS_MAXIMOS_DESPLAZAMIENTO = 365


class HmacPseudonymizer:
    version = "hmac-local-1"

    def __init__(self, llave: bytes) -> None:
        if len(llave) < 32:
            raise ValueError("la llave debe tener al menos 32 bytes")
        self.__llave = llave

    def __repr__(self) -> str:
        return f"{type(self).__name__}(llave=***)"

    def _mac(self, contexto: str, valor: str) -> bytes:
        # El contexto separa usos: el mismo valor da MAC distintos para cada propósito.
        return hmac.new(self.__llave, f"{contexto}\x00{valor}".encode(), hashlib.sha256).digest()

    def seudonimo(self, nss: SecretStr) -> PatientId:
        return self._mac("paciente", nss.get_secret_value()).hex()

    def hash_identificador(self, valor: str) -> str:
        return self._mac("identificador", valor).hex()

    def desplazamiento_dias(self, nss: SecretStr) -> int:
        numero = int.from_bytes(self._mac("fechas", nss.get_secret_value())[:4], "big")
        return 1 + numero % DIAS_MAXIMOS_DESPLAZAMIENTO


class RegexTextMasker:
    """Enmascara con las mismas expresiones que los logs (NSS, CURP, correo).

    DLP detecta además nombres, direcciones y teléfonos; este fake no.
    """

    version = "regex-1"

    def __init__(self) -> None:
        self.llamadas = 0

    def enmascarar(self, textos: Sequence[str]) -> list[str]:
        self.llamadas += 1
        return [redactar(t) for t in textos]
