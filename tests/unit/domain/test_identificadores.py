import pytest
from pydantic import ValidationError

from ehr_pipeline.domain import NotaIngreso, RawDocumento

from .conftest import DOC_ID, NSS_FALSO


def _raw(
    nota: NotaIngreso, nss: str = NSS_FALSO, doc_id: str = DOC_ID
) -> RawDocumento[NotaIngreso]:
    return RawDocumento[NotaIngreso](
        doc_id=doc_id, nss=nss, contenido=nota, parser_version="ingreso-1"
    )


def test_nss_conserva_ceros_a_la_izquierda(nota_ingreso: NotaIngreso) -> None:
    assert _raw(nota_ingreso).nss.get_secret_value() == NSS_FALSO


def test_nss_nunca_aparece_en_repr_ni_en_json(nota_ingreso: NotaIngreso) -> None:
    raw = _raw(nota_ingreso)
    for salida in (repr(raw), str(raw), raw.model_dump_json(), str(raw.model_dump())):
        assert NSS_FALSO not in salida


@pytest.mark.parametrize("nss", ["123", "1234567890a", "123456789012", ""])
def test_nss_invalido_falla_sin_mostrar_el_valor(nss: str, nota_ingreso: NotaIngreso) -> None:
    with pytest.raises(ValidationError) as error:
        _raw(nota_ingreso, nss=nss)
    if nss:
        assert nss not in str(error.value)


@pytest.mark.parametrize("doc_id", ["a" * 63, "A" * 64, "g" * 64])
def test_doc_id_debe_ser_sha256(doc_id: str, nota_ingreso: NotaIngreso) -> None:
    with pytest.raises(ValidationError):
        _raw(nota_ingreso, doc_id=doc_id)
