"""Contenido clínico de cada tipo de documento.

Ningún modelo de este módulo tiene un campo para el NSS: el NSS vive solo en
``RawDocumento``. El texto libre sí puede contenerlo por error, y por eso el ``Deidentifier``
lo enmascara con DLP antes de que salga del proceso.

Los campos completos de cada nota los agregan los parsers del paso 4; aquí está lo que el
pipeline necesita para clasificar, etiquetar y fragmentar.
"""

from datetime import date
from typing import Annotated, ClassVar

from pydantic import Field, model_validator

from ehr_pipeline.domain.base import ModeloDominio
from ehr_pipeline.domain.tipos import DocType

Positivo = Annotated[float, Field(gt=0)]
CodigoCie10 = Annotated[str, Field(pattern=r"^[A-Z]\d{2}[0-9A-Z]?$")]


class SignosVitales(ModeloDominio):
    """Signos vitales de una nota. ``None`` significa que la nota no los trae.

    Solo se rechazan valores imposibles. Los rangos fisiológicos (temperatura de 30 a 45 °C,
    etc.) se revisan como calidad de datos en SQL, para no perder filas al parsear.
    """

    peso_kg: Positivo | None = None
    talla_cm: Positivo | None = None
    temperatura_c: Positivo | None = None
    frecuencia_respiratoria: Positivo | None = None
    frecuencia_cardiaca: Positivo | None = None
    pa_sistolica: Positivo | None = None
    pa_diastolica: Positivo | None = None
    spo2: Annotated[float, Field(ge=0, le=100)] | None = None
    glucosa_capilar: Positivo | None = None


class Seccion(ModeloDominio):
    """Sección de texto libre de una nota (motivo, interrogatorio, plan...)."""

    campos_estructurados: ClassVar[frozenset[str]] = frozenset({"nombre"})
    nombre: Annotated[str, Field(min_length=1)]
    texto: str


class Contenido(ModeloDominio):
    """Base de todo contenido de documento. Cada subclase declara su ``doc_type``."""

    doc_type: ClassVar[DocType]
    fecha_doc: date


class Nota(Contenido):
    """Nota clínica: fecha, secciones de texto libre y signos vitales.

    Las secciones son una tupla y no un ``dict`` para que la nota sea inmutable de verdad
    y conserve el orden del documento, que importa al fragmentar.
    """

    secciones: tuple[Seccion, ...] = ()
    signos: SignosVitales | None = None

    @model_validator(mode="after")
    def _secciones_unicas(self) -> "Nota":
        nombres = [s.nombre for s in self.secciones]
        if len(nombres) != len(set(nombres)):
            raise ValueError("hay secciones repetidas en la nota")
        return self

    def seccion(self, nombre: str) -> str | None:
        return next((s.texto for s in self.secciones if s.nombre == nombre), None)


class NotaIngreso(Nota):
    doc_type: ClassVar[DocType] = DocType.INGRESO
    especialidad: str | None = None
    diagnostico_inicial: str | None = None


class NotaInterconsulta(Nota):
    doc_type: ClassVar[DocType] = DocType.INTERCONSULTA
    especialidad: str | None = None


class NotaEgreso(Nota):
    doc_type: ClassVar[DocType] = DocType.EGRESO
    campos_estructurados: ClassVar[frozenset[str]] = frozenset({"codigos_cie10"})
    fecha_ingreso: date
    codigos_cie10: tuple[CodigoCie10, ...] = ()

    @model_validator(mode="after")
    def _egreso_despues_del_ingreso(self) -> "NotaEgreso":
        if self.fecha_doc < self.fecha_ingreso:
            raise ValueError("la fecha de egreso es anterior a la de ingreso")
        return self


class LabResultadoCrudo(ModeloDominio):
    """Una fila de un estudio, tal como viene en el PDF (hallazgo H5: texto sucio).

    El ``LabValueNormalizer`` del paso 6 separa número, comparador y unidad.
    """

    campos_estructurados: ClassVar[frozenset[str]] = frozenset(
        {"panel", "determinacion", "resultado", "unidad", "valor_normal"}
    )

    panel: str
    determinacion: str
    resultado: str
    unidad: str | None = None
    valor_normal: str | None = None


class Laboratorio(Contenido):
    """Orden de laboratorio con sus resultados.

    ``folio_orden`` es un identificador del hospital: el ``Deidentifier`` lo reemplaza
    por su hash. Es texto y no número, para no perder ceros a la izquierda (hallazgo H4).
    """

    doc_type: ClassVar[DocType] = DocType.LABORATORIO
    campos_identificador: ClassVar[frozenset[str]] = frozenset({"folio_orden"})
    folio_orden: Annotated[str, Field(min_length=1)]
    edad: Annotated[int, Field(ge=0, le=120)] | None = None
    servicio_solicita: str | None = None
    resultados: tuple[LabResultadoCrudo, ...] = ()
