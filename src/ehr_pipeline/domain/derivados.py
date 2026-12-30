"""Lo que se deriva de documentos ya anonimizados: la etiqueta y los fragmentos de texto."""

from typing import Annotated

from pydantic import Field

from ehr_pipeline.domain.base import ModeloDominio
from ehr_pipeline.domain.contenido import CodigoCie10
from ehr_pipeline.domain.identificadores import DocId, PatientId
from ehr_pipeline.domain.tipos import DocType, Label, UsoPermitido


class Etiqueta(ModeloDominio):
    patient_id: PatientId
    label: Label
    codigos_cie10: tuple[CodigoCie10, ...]
    catalogo_cie10_version: str = Field(min_length=1)


class Chunk(ModeloDominio):
    """Fragmento de texto anonimizado de una sección. El embedding se calcula en SQL."""

    patient_id: PatientId
    doc_id: DocId
    doc_type: DocType
    seccion: Annotated[str, Field(min_length=1)]
    indice: Annotated[int, Field(ge=0)]
    texto: Annotated[str, Field(min_length=1)]

    @property
    def chunk_id(self) -> str:
        return f"{self.doc_id}:{self.seccion}:{self.indice}"

    @property
    def uso_permitido(self) -> UsoPermitido:
        """El egreso contiene el diagnóstico: solo sirve para la etiqueta (hallazgo H3)."""
        if self.doc_type is DocType.EGRESO:
            return UsoPermitido.SOLO_ETIQUETA
        return UsoPermitido.MODELADO
