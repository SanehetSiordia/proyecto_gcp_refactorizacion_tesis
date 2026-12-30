import os

import pytest
from pydantic import ValidationError

from ehr_pipeline.config import Ambiente, Settings


@pytest.fixture(autouse=True)
def _sin_variables_ehr(monkeypatch: pytest.MonkeyPatch) -> None:
    """Las pruebas no deben depender de lo que haya exportado en la terminal."""
    for nombre in list(os.environ):
        if nombre.upper().startswith("EHR_"):
            monkeypatch.delenv(nombre)


def test_local_por_omision_no_usa_gcp() -> None:
    s = Settings()
    assert s.ambiente is Ambiente.LOCAL
    assert not s.usa_gcp
    assert s.project_id is None
    assert s.bucket_raw is None


def test_local_con_project_id_tambien_deriva_bucket() -> None:
    assert Settings(project_id="proyecto-de-prueba").bucket_raw == "proyecto-de-prueba-ehr-raw"


def test_lee_variables_con_prefijo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EHR_AMBIENTE", "dev")
    monkeypatch.setenv("EHR_PROJECT_ID", "proyecto-de-prueba")
    s = Settings()
    assert s.ambiente is Ambiente.DEV
    assert s.usa_gcp
    assert s.bucket_raw == "proyecto-de-prueba-ehr-raw"
    assert s.dataset_stg == "ehr_stg"


def test_bucket_explicito_se_respeta() -> None:
    s = Settings(ambiente=Ambiente.PROD, project_id="proyecto-de-prueba", bucket_raw="otro")
    assert s.bucket_raw == "otro"


@pytest.mark.parametrize("ambiente", [Ambiente.DEV, Ambiente.PROD])
def test_gcp_sin_project_id_falla(ambiente: Ambiente) -> None:
    with pytest.raises(ValidationError, match="EHR_PROJECT_ID"):
        Settings(ambiente=ambiente)


@pytest.mark.parametrize("project_id", ["Mayusculas", "corto", "termina-", "1empieza-con-numero"])
def test_project_id_invalido(project_id: str) -> None:
    with pytest.raises(ValidationError):
        Settings(ambiente=Ambiente.DEV, project_id=project_id)


def test_campo_desconocido_falla() -> None:
    with pytest.raises(ValidationError):
        Settings(desconocido="x")  # type: ignore[call-arg]


def test_es_inmutable() -> None:
    s = Settings()
    with pytest.raises(ValidationError):
        s.region = "europe-west1"  # type: ignore[misc]
