"""``Deidentifier``: convierte un ``RawDocumento`` en un ``DocumentoAnonimizado``.

Recorre el contenido campo por campo según su clasificación (``domain.base``):

* fechas → se restan los días del paciente;
* identificadores (``campos_identificador``) → hash;
* textos estructurados (``campos_estructurados``) → sin cambios;
* **cualquier otro texto → se enmascara**.

La lógica no depende de GCP: los adaptadores de KMS y DLP solo implementan los puertos.
"""

from collections.abc import Callable, Iterator
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Any

from ehr_pipeline.domain import Contenido, DocumentoAnonimizado, RawDocumento
from ehr_pipeline.domain.base import ModeloDominio
from ehr_pipeline.privacy.base import Pseudonymizer, TextMasker

type FuncionTexto = Callable[[str], str]


class Deidentifier:
    def __init__(self, seudonimizador: Pseudonymizer, enmascarador: TextMasker) -> None:
        self._seudonimizador = seudonimizador
        self._enmascarador = enmascarador

    @property
    def version(self) -> str:
        return f"{self._seudonimizador.version}+{self._enmascarador.version}"

    def anonimizar[C: Contenido](self, raw: RawDocumento[C]) -> DocumentoAnonimizado[C]:
        desplazamiento = timedelta(days=self._seudonimizador.desplazamiento_dias(raw.nss))

        # 1.ª pasada: juntar los textos libres en orden, para enmascararlos en una sola llamada.
        textos: list[str] = []
        _transformar(raw.contenido, desplazamiento, self._recolectar(textos), _hash_nulo)
        enmascarados: Iterator[str] = iter(self._enmascarador.enmascarar(textos))

        # 2.ª pasada: reconstruir el contenido con los textos enmascarados en el mismo orden.
        contenido = _transformar(
            raw.contenido,
            desplazamiento,
            lambda _: next(enmascarados),
            self._seudonimizador.hash_identificador,
        )
        return DocumentoAnonimizado[C](
            doc_id=raw.doc_id,
            patient_id=self._seudonimizador.seudonimo(raw.nss),
            contenido=contenido,
            parser_version=raw.parser_version,
            anonimizacion_version=self.version,
        )

    @staticmethod
    def _recolectar(destino: list[str]) -> FuncionTexto:
        def recolectar(texto: str) -> str:
            destino.append(texto)
            return texto

        return recolectar


def _hash_nulo(valor: str) -> str:
    return valor


def _transformar[M: ModeloDominio](
    modelo: M, desplazamiento: timedelta, texto: FuncionTexto, hash_id: FuncionTexto
) -> M:
    valores: dict[str, Any] = {}
    for nombre in type(modelo).model_fields:
        valor = getattr(modelo, nombre)
        if nombre in modelo.campos_identificador:
            valores[nombre] = _mapear(valor, desplazamiento, hash_id, hash_id)
        elif nombre in modelo.campos_estructurados:
            valores[nombre] = valor
        else:
            valores[nombre] = _mapear(valor, desplazamiento, texto, hash_id)
    # Se construye de nuevo (no model_copy) para que corran otra vez todas las validaciones.
    return type(modelo)(**valores)


def _mapear(
    valor: Any, desplazamiento: timedelta, texto: FuncionTexto, hash_id: FuncionTexto
) -> Any:
    if valor is None or isinstance(valor, Enum | bool | int | float):
        return valor
    if isinstance(valor, datetime):
        raise TypeError("el dominio usa date, no datetime: revisa el modelo")
    if isinstance(valor, date):
        return valor - desplazamiento
    if isinstance(valor, str):
        return texto(valor)
    if isinstance(valor, ModeloDominio):
        return _transformar(valor, desplazamiento, texto, hash_id)
    if isinstance(valor, tuple):
        return tuple(_mapear(v, desplazamiento, texto, hash_id) for v in valor)
    raise TypeError(f"tipo no soportado al anonimizar: {type(valor).__name__}")
