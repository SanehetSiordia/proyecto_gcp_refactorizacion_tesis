"""Lectura de blobs, registro de ingesta y escritura de documentos anonimizados."""

from ehr_pipeline.persistence.base import BlobReader, IngestionLedger, ReferenciaBlob, Repository
from ehr_pipeline.persistence.fakes import (
    InMemoryBlobReader,
    InMemoryIngestionLedger,
    InMemoryRepository,
)

__all__ = [
    "BlobReader",
    "InMemoryBlobReader",
    "InMemoryIngestionLedger",
    "InMemoryRepository",
    "IngestionLedger",
    "ReferenciaBlob",
    "Repository",
]
