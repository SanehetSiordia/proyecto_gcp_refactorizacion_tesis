"""Implementaciones en memoria, para pruebas y para el ambiente ``local``."""

from collections.abc import Mapping, Sequence
from typing import Any

from ehr_pipeline.domain import (
    Chunk,
    Contenido,
    DocId,
    DocumentoAnonimizado,
    Etiqueta,
    ResultadoIngesta,
)
from ehr_pipeline.persistence.base import ReferenciaBlob


class InMemoryBlobReader:
    def __init__(self, blobs: Mapping[str, bytes] | None = None) -> None:
        self._blobs = dict(blobs or {})

    def agregar(self, ref: ReferenciaBlob, contenido: bytes) -> None:
        self._blobs[ref.uri] = contenido

    def leer(self, ref: ReferenciaBlob) -> bytes:
        try:
            return self._blobs[ref.uri]
        except KeyError:
            raise FileNotFoundError(ref.uri) from None


class InMemoryIngestionLedger:
    def __init__(self) -> None:
        self.estados: dict[DocId, ResultadoIngesta | None] = {}

    def reservar(self, doc_id: DocId) -> bool:
        if doc_id in self.estados:
            return False
        self.estados[doc_id] = None
        return True

    def cerrar(self, doc_id: DocId, resultado: ResultadoIngesta) -> None:
        if doc_id not in self.estados:
            raise KeyError(f"documento no reservado: {doc_id}")
        self.estados[doc_id] = resultado


class InMemoryRepository:
    def __init__(self) -> None:
        self.documentos: dict[DocId, DocumentoAnonimizado[Any]] = {}
        self.chunks: dict[str, Chunk] = {}
        self.etiquetas: dict[str, Etiqueta] = {}

    def guardar_documento[C: Contenido](self, doc: DocumentoAnonimizado[C]) -> None:
        if not isinstance(doc, DocumentoAnonimizado):
            # Defensa en tiempo de ejecución, por si alguien ignora a mypy.
            raise TypeError("solo se guardan documentos anonimizados")
        self.documentos[doc.doc_id] = doc

    def guardar_chunks(self, chunks: Sequence[Chunk]) -> None:
        self.chunks.update({c.chunk_id: c for c in chunks})

    def guardar_etiqueta(self, etiqueta: Etiqueta) -> None:
        self.etiquetas[etiqueta.patient_id] = etiqueta
