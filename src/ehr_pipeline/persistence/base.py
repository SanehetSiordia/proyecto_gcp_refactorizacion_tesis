"""Puertos de persistencia. Los adaptadores de GCS y BigQuery llegan en los pasos 5 y 6.

``Repository`` solo acepta ``DocumentoAnonimizado``: es la otra mitad de la regla de tipos.
"""

from collections.abc import Sequence
from typing import Annotated, Protocol

from pydantic import Field

from ehr_pipeline.domain import (
    Chunk,
    Contenido,
    DocId,
    DocumentoAnonimizado,
    Etiqueta,
    ResultadoIngesta,
)
from ehr_pipeline.domain.base import ModeloDominio


class ReferenciaBlob(ModeloDominio):
    """Un objeto de GCS, como llega en la notificación de Pub/Sub.

    La generación identifica una versión concreta: el bucket tiene versionado.
    """

    bucket: Annotated[str, Field(min_length=3)]
    nombre: Annotated[str, Field(min_length=1)]
    generacion: int | None = None

    @property
    def uri(self) -> str:
        return f"gs://{self.bucket}/{self.nombre}"


class BlobReader(Protocol):
    def leer(self, ref: ReferenciaBlob) -> bytes: ...


class IngestionLedger(Protocol):
    """Registro de ingesta en ``ehr_ops``: hace idempotente el pipeline por sha256.

    Pub/Sub entrega *al menos una vez*: el mismo PDF puede llegar dos veces.
    """

    def reservar(self, doc_id: DocId) -> bool:
        """``True`` si el documento es nuevo y queda reservado; ``False`` si ya se procesó."""
        ...

    def cerrar(self, doc_id: DocId, resultado: ResultadoIngesta) -> None: ...


class Repository(Protocol):
    """Escribe en ``ehr_stg``. La escritura por ``doc_id`` es idempotente (MERGE)."""

    def guardar_documento[C: Contenido](self, doc: DocumentoAnonimizado[C]) -> None: ...

    def guardar_chunks(self, chunks: Sequence[Chunk]) -> None: ...

    def guardar_etiqueta(self, etiqueta: Etiqueta) -> None: ...
