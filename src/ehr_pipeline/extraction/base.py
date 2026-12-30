"""Puerto de extracción de texto.

Los adaptadores reales (pdfminer, pdfplumber) llegan en el paso 4.
"""

from typing import Protocol


class PdfTextExtractor(Protocol):
    """Obtiene el texto de un PDF que ya está en memoria. Nunca escribe a disco."""

    @property
    def version(self) -> str: ...

    def extraer(self, contenido: bytes) -> str: ...
