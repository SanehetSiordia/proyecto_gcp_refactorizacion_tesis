import pytest

from ehr_pipeline.domain import Chunk, DocType, UsoPermitido

from .conftest import DOC_ID, PATIENT_ID


def _chunk(doc_type: DocType) -> Chunk:
    return Chunk(
        patient_id=PATIENT_ID, doc_id=DOC_ID, doc_type=doc_type, seccion="plan", indice=0, texto="x"
    )


def test_chunk_id_es_estable() -> None:
    assert _chunk(DocType.INGRESO).chunk_id == f"{DOC_ID}:plan:0"


@pytest.mark.parametrize(
    ("doc_type", "uso"),
    [
        (DocType.INGRESO, UsoPermitido.MODELADO),
        (DocType.INTERCONSULTA, UsoPermitido.MODELADO),
        (DocType.EGRESO, UsoPermitido.SOLO_ETIQUETA),
    ],
)
def test_egreso_solo_sirve_para_la_etiqueta(doc_type: DocType, uso: UsoPermitido) -> None:
    assert _chunk(doc_type).uso_permitido is uso
