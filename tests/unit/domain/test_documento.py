from ehr_pipeline.domain import DocType, DocumentoAnonimizado, NotaIngreso, RawDocumento

from .conftest import DOC_ID, NSS_FALSO, PATIENT_ID


def test_sobres_exponen_el_doc_type_del_contenido(nota_ingreso: NotaIngreso) -> None:
    raw = RawDocumento[NotaIngreso](
        doc_id=DOC_ID, nss=NSS_FALSO, contenido=nota_ingreso, parser_version="ingreso-1"
    )
    anonimo = DocumentoAnonimizado[NotaIngreso](
        doc_id=DOC_ID,
        patient_id=PATIENT_ID,
        contenido=nota_ingreso,
        parser_version="ingreso-1",
        anonimizacion_version="dlp-1",
    )
    assert raw.doc_type is anonimo.doc_type is DocType.INGRESO


def test_documento_anonimizado_no_tiene_nss() -> None:
    assert "nss" not in DocumentoAnonimizado.model_fields
    assert "nss" in RawDocumento.model_fields
