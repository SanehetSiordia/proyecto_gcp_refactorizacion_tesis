"""Los dos sobres de un documento: antes y después de anonimizar.

La **regla de tipos** del plan (sección 5.3): un objeto con el NSS en claro (``RawDocumento``)
es de un tipo distinto al que acepta ``Repository`` (``DocumentoAnonimizado``). mypy rechaza
guardar un ``RawDocumento``, así que persistir datos sin anonimizar es un error de tipos.
"""

from pydantic import Field

from ehr_pipeline.domain.base import ModeloDominio
from ehr_pipeline.domain.contenido import Contenido
from ehr_pipeline.domain.identificadores import DocId, Nss, PatientId
from ehr_pipeline.domain.tipos import DocType


class RawDocumento[C: Contenido](ModeloDominio):
    """Documento recién parseado. **Solo existe en memoria**: nunca se serializa ni se guarda."""

    doc_id: DocId
    nss: Nss
    contenido: C
    parser_version: str = Field(min_length=1)

    @property
    def doc_type(self) -> DocType:
        return self.contenido.doc_type


class DocumentoAnonimizado[C: Contenido](ModeloDominio):
    """Documento listo para salir del proceso.

    Tiene el seudónimo en lugar del NSS, las fechas ya desplazadas y el texto libre
    enmascarado. El desplazamiento de fechas no se guarda aquí: es secreto por paciente.
    """

    doc_id: DocId
    patient_id: PatientId
    contenido: C
    parser_version: str = Field(min_length=1)
    anonimizacion_version: str = Field(min_length=1)

    @property
    def doc_type(self) -> DocType:
        return self.contenido.doc_type
