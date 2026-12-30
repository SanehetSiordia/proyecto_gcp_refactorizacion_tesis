"""Settings del pipeline, leídos de variables de entorno con prefijo ``EHR_``.

No se lee ningún archivo ``.env``: en Cloud Run las variables vienen del servicio y en local
se exportan en la terminal. Así no hay archivos con configuración que puedan terminar en git.
"""

from enum import StrEnum
from typing import Any, Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PATRON_PROJECT_ID = r"^[a-z][a-z0-9-]{4,28}[a-z0-9]$"
PATRON_DATASET = r"^[A-Za-z_][A-Za-z0-9_]{0,1023}$"


class Ambiente(StrEnum):
    """Dónde corre el código. ``local`` usa fakes y no toca GCP."""

    LOCAL = "local"
    DEV = "dev"
    PROD = "prod"


class NivelLog(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class Settings(BaseSettings):
    """Configuración validada e inmutable.

    En ``dev`` y ``prod`` el ``project_id`` es obligatorio. Si no se indica el bucket raw,
    se deriva con el mismo nombre que crea Terraform (``<project_id>-ehr-raw``).
    """

    model_config = SettingsConfigDict(
        env_prefix="EHR_",
        frozen=True,
        extra="forbid",
        case_sensitive=False,
    )

    ambiente: Ambiente = Ambiente.LOCAL
    project_id: str | None = Field(default=None, pattern=PATRON_PROJECT_ID)
    region: str = "us-central1"
    bucket_raw: str | None = None
    dataset_ops: str = Field(default="ehr_ops", pattern=PATRON_DATASET)
    dataset_stg: str = Field(default="ehr_stg", pattern=PATRON_DATASET)
    dataset_core: str = Field(default="ehr_core", pattern=PATRON_DATASET)
    dataset_vector: str = Field(default="ehr_vector", pattern=PATRON_DATASET)
    nivel_log: NivelLog = NivelLog.INFO

    @model_validator(mode="before")
    @classmethod
    def _derivar_bucket_raw(cls, datos: Any) -> Any:
        if isinstance(datos, dict) and datos.get("project_id") and not datos.get("bucket_raw"):
            return {**datos, "bucket_raw": f"{datos['project_id']}-ehr-raw"}
        return datos

    @model_validator(mode="after")
    def _exigir_proyecto_en_gcp(self) -> Self:
        if self.ambiente is not Ambiente.LOCAL and self.project_id is None:
            raise ValueError(f"EHR_PROJECT_ID es obligatorio en el ambiente {self.ambiente}")
        return self

    @property
    def usa_gcp(self) -> bool:
        return self.ambiente is not Ambiente.LOCAL
