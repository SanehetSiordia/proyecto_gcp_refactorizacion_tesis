"""Datos de prueba inventados: ningún valor corresponde a una persona real."""

from datetime import date

import pytest

from ehr_pipeline.domain import NotaIngreso, Seccion

NSS_FALSO = "01234567890"
DOC_ID = "a" * 64
PATIENT_ID = "b" * 64


@pytest.fixture
def nota_ingreso() -> NotaIngreso:
    return NotaIngreso(
        fecha_doc=date(2020, 1, 15),
        especialidad="medicina interna",
        secciones=(
            Seccion(nombre="motivo", texto="disnea de dos días"),
            Seccion(nombre="plan", texto="angiotac de tórax"),
        ),
    )
