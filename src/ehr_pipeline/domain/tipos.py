"""Enumeraciones del dominio. Sus valores son los que se guardan en BigQuery."""

from enum import StrEnum


class DocType(StrEnum):
    INGRESO = "INGRESO"
    INTERCONSULTA = "INTERCONSULTA"
    EGRESO = "EGRESO"
    LABORATORIO = "LABORATORIO"
    OTRO = "OTRO"


class Label(StrEnum):
    """Etiqueta del paciente según los códigos CIE-10 de su egreso (regla de la tesis)."""

    TEP = "TEP"
    NEUMONIA = "NEUMONIA"
    CONTROL = "CONTROL"
    AMBOS = "AMBOS"
    OTRO = "OTRO"


class UsoPermitido(StrEnum):
    """Qué se puede hacer con un fragmento de texto.

    El egreso contiene el diagnóstico: usarlo como entrada del modelo filtra la respuesta
    (hallazgo H3). Por eso sus fragmentos quedan como ``SOLO_ETIQUETA``.
    """

    MODELADO = "MODELADO"
    SOLO_ETIQUETA = "SOLO_ETIQUETA"


class ResultadoIngesta(StrEnum):
    OK = "OK"
    DUPLICADO = "DUPLICADO"
    CUARENTENA = "CUARENTENA"
