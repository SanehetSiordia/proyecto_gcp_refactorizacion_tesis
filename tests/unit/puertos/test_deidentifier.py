"""El ``Deidentifier`` con los fakes: ningún dato identificable sobrevive a la anonimización.

Todos los valores son inventados.
"""

from datetime import date, datetime, timedelta

import pytest

from ehr_pipeline.domain import (
    DocumentoAnonimizado,
    Laboratorio,
    LabResultadoCrudo,
    NotaEgreso,
    NotaIngreso,
    RawDocumento,
    Seccion,
)
from ehr_pipeline.privacy import Deidentifier, HmacPseudonymizer, RegexTextMasker
from ehr_pipeline.privacy.deidentifier import _mapear

NSS_FALSO = "01234567890"
OTRO_NSS = "09876543210"
DOC_ID = "c" * 64
LLAVE = b"k" * 32


@pytest.fixture
def enmascarador() -> RegexTextMasker:
    return RegexTextMasker()


@pytest.fixture
def deidentifier(enmascarador: RegexTextMasker) -> Deidentifier:
    return Deidentifier(HmacPseudonymizer(LLAVE), enmascarador)


def _raw[C: NotaIngreso | NotaEgreso | Laboratorio](
    contenido: C, nss: str = NSS_FALSO
) -> RawDocumento[C]:
    return RawDocumento[C](doc_id=DOC_ID, nss=nss, contenido=contenido, parser_version="p-1")


def _ingreso() -> NotaIngreso:
    return NotaIngreso(
        fecha_doc=date(2020, 3, 10),
        especialidad="medicina interna",
        diagnostico_inicial=f"probable tep, afiliación {NSS_FALSO}",
        secciones=(
            Seccion(nombre="motivo", texto=f"paciente con nss {NSS_FALSO} y disnea"),
            Seccion(nombre="plan", texto="contactar a familiar@example.com"),
        ),
    )


def test_resultado_es_anonimizado_y_sin_nss(deidentifier: Deidentifier) -> None:
    anonimo = deidentifier.anonimizar(_raw(_ingreso()))
    assert isinstance(anonimo, DocumentoAnonimizado)
    volcado = anonimo.model_dump_json()
    assert NSS_FALSO not in volcado
    assert "example.com" not in volcado
    assert anonimo.contenido.seccion("motivo") == "paciente con nss [NSS] y disnea"
    assert anonimo.contenido.diagnostico_inicial == "probable tep, afiliación [NSS]"


def test_textos_estructurados_no_se_tocan(deidentifier: Deidentifier) -> None:
    anonimo = deidentifier.anonimizar(_raw(_ingreso()))
    assert [s.nombre for s in anonimo.contenido.secciones] == ["motivo", "plan"]


def test_una_sola_llamada_al_enmascarador(
    deidentifier: Deidentifier, enmascarador: RegexTextMasker
) -> None:
    deidentifier.anonimizar(_raw(_ingreso()))
    assert enmascarador.llamadas == 1


def test_seudonimo_estable_y_distinto_por_paciente(deidentifier: Deidentifier) -> None:
    a = deidentifier.anonimizar(_raw(_ingreso())).patient_id
    assert a == deidentifier.anonimizar(_raw(_ingreso())).patient_id
    assert a != deidentifier.anonimizar(_raw(_ingreso(), nss=OTRO_NSS)).patient_id
    otra_llave = Deidentifier(HmacPseudonymizer(b"z" * 32), RegexTextMasker())
    assert a != otra_llave.anonimizar(_raw(_ingreso())).patient_id


def test_fechas_desplazadas_conservan_intervalos(deidentifier: Deidentifier) -> None:
    egreso = NotaEgreso(
        fecha_doc=date(2020, 3, 20), fecha_ingreso=date(2020, 3, 10), codigos_cie10=("I269",)
    )
    anonimo = deidentifier.anonimizar(_raw(egreso)).contenido
    assert anonimo.fecha_doc != egreso.fecha_doc
    assert (anonimo.fecha_doc - anonimo.fecha_ingreso).days == 10
    assert 1 <= (egreso.fecha_doc - anonimo.fecha_doc).days <= 365
    assert anonimo.codigos_cie10 == ("I269",)


def test_mismo_desplazamiento_en_todos_los_documentos_del_paciente(
    deidentifier: Deidentifier,
) -> None:
    ingreso = deidentifier.anonimizar(_raw(_ingreso())).contenido
    lab = deidentifier.anonimizar(
        _raw(Laboratorio(fecha_doc=date(2020, 3, 12), folio_orden="000123"))
    ).contenido
    assert (lab.fecha_doc - ingreso.fecha_doc).days == 2


def test_folio_se_reemplaza_por_hash_y_resultados_se_conservan(
    deidentifier: Deidentifier, enmascarador: RegexTextMasker
) -> None:
    lab = Laboratorio(
        fecha_doc=date(2020, 3, 12),
        folio_orden="000123",
        servicio_solicita="urgencias",
        resultados=(
            LabResultadoCrudo(panel="hematologia", determinacion="hb", resultado="34.8 / 28.8"),
        ),
    )
    anonimo = deidentifier.anonimizar(_raw(lab)).contenido
    assert anonimo.folio_orden != "000123"
    assert len(anonimo.folio_orden) == 64
    assert anonimo.resultados == lab.resultados
    assert anonimo.servicio_solicita == "urgencias"


def test_version_combina_ambos_puertos(deidentifier: Deidentifier) -> None:
    anonimo = deidentifier.anonimizar(_raw(_ingreso()))
    assert anonimo.anonimizacion_version == "hmac-local-1+regex-1"


def test_llave_corta_falla_y_no_aparece_en_repr() -> None:
    with pytest.raises(ValueError, match="32 bytes"):
        HmacPseudonymizer(b"corta")
    assert "kkkk" not in repr(HmacPseudonymizer(LLAVE))


@pytest.mark.parametrize("valor", [datetime(2020, 1, 1), {"texto"}, b"bytes"])
def test_tipos_no_previstos_fallan_en_lugar_de_pasar_sin_anonimizar(valor: object) -> None:
    # Si un modelo nuevo trae un tipo que el Deidentifier no conoce, debe fallar, no dejarlo pasar.
    with pytest.raises(TypeError):
        _mapear(valor, timedelta(days=1), str, str)
