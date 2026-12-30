from datetime import date

import pytest
from pydantic import ValidationError

from ehr_pipeline.domain import (
    Contenido,
    DocType,
    Laboratorio,
    LabResultadoCrudo,
    NotaEgreso,
    NotaIngreso,
    NotaInterconsulta,
    Seccion,
    SignosVitales,
)


@pytest.mark.parametrize(
    ("clase", "esperado"),
    [
        (NotaIngreso, DocType.INGRESO),
        (NotaInterconsulta, DocType.INTERCONSULTA),
        (NotaEgreso, DocType.EGRESO),
        (Laboratorio, DocType.LABORATORIO),
    ],
)
def test_cada_contenido_declara_su_doc_type(clase: type[Contenido], esperado: DocType) -> None:
    assert clase.doc_type is esperado


def test_nota_es_inmutable(nota_ingreso: NotaIngreso) -> None:
    with pytest.raises(ValidationError):
        nota_ingreso.especialidad = "otra"  # type: ignore[misc]
    assert isinstance(nota_ingreso.secciones, tuple)


def test_buscar_seccion(nota_ingreso: NotaIngreso) -> None:
    assert nota_ingreso.seccion("plan") == "angiotac de tórax"
    assert nota_ingreso.seccion("inexistente") is None


def test_secciones_repetidas_fallan() -> None:
    with pytest.raises(ValidationError, match="repetidas"):
        NotaIngreso(
            fecha_doc=date(2020, 1, 1),
            secciones=(Seccion(nombre="plan", texto="a"), Seccion(nombre="plan", texto="b")),
        )


def test_campo_desconocido_falla() -> None:
    with pytest.raises(ValidationError):
        NotaIngreso(fecha_doc=date(2020, 1, 1), nss="01234567890")  # type: ignore[call-arg]


def test_egreso_valida_fechas_y_codigos() -> None:
    egreso = NotaEgreso(
        fecha_doc=date(2020, 1, 20), fecha_ingreso=date(2020, 1, 15), codigos_cie10=("I269", "J189")
    )
    assert egreso.codigos_cie10 == ("I269", "J189")
    with pytest.raises(ValidationError, match="anterior"):
        NotaEgreso(fecha_doc=date(2020, 1, 1), fecha_ingreso=date(2020, 1, 15))
    with pytest.raises(ValidationError):
        NotaEgreso(
            fecha_doc=date(2020, 1, 20), fecha_ingreso=date(2020, 1, 15), codigos_cie10=("x",)
        )


def test_signos_vitales_rechazan_imposibles_y_aceptan_faltantes() -> None:
    assert SignosVitales().temperatura_c is None
    assert SignosVitales(temperatura_c=50).temperatura_c == 50  # fuera de rango: lo revisa SQL
    with pytest.raises(ValidationError):
        SignosVitales(frecuencia_cardiaca=-1)
    with pytest.raises(ValidationError):
        SignosVitales(spo2=101)


def test_laboratorio_guarda_folio_como_texto() -> None:
    lab = Laboratorio(
        fecha_doc=date(2020, 1, 16),
        folio_orden="000123",
        resultados=(
            LabResultadoCrudo(panel="hematologia", determinacion="hb", resultado="34.8 / 28.8"),
        ),
    )
    assert lab.folio_orden == "000123"
    assert lab.resultados[0].resultado == "34.8 / 28.8"
