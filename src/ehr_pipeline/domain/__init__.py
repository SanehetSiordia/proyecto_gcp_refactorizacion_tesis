"""Modelos del dominio: inmutables, validados y sin dependencias de GCP."""

from ehr_pipeline.domain.contenido import (
    Contenido,
    Laboratorio,
    LabResultadoCrudo,
    Nota,
    NotaEgreso,
    NotaIngreso,
    NotaInterconsulta,
    Seccion,
    SignosVitales,
)
from ehr_pipeline.domain.derivados import Chunk, Etiqueta
from ehr_pipeline.domain.documento import DocumentoAnonimizado, RawDocumento
from ehr_pipeline.domain.identificadores import DocId, Nss, PatientId
from ehr_pipeline.domain.tipos import DocType, Label, ResultadoIngesta, UsoPermitido

__all__ = [
    "Chunk",
    "Contenido",
    "DocId",
    "DocType",
    "DocumentoAnonimizado",
    "Etiqueta",
    "LabResultadoCrudo",
    "Label",
    "Laboratorio",
    "Nota",
    "NotaEgreso",
    "NotaIngreso",
    "NotaInterconsulta",
    "Nss",
    "PatientId",
    "RawDocumento",
    "ResultadoIngesta",
    "Seccion",
    "SignosVitales",
    "UsoPermitido",
]
