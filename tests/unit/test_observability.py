import json
import logging
import sys

import pytest

from ehr_pipeline.observability import (
    FormateadorJson,
    configurar_logging,
    en_contexto,
    redactar,
)

# Valores inventados con el formato real; no corresponden a ninguna persona.
NSS_FALSO = "12345678901"
CURP_FALSA = "XEXX010101HNEXXXA4"


def _registro(mensaje: str, *args: object, **extra: object) -> logging.LogRecord:
    registro = logging.LogRecord("ehr.prueba", logging.INFO, __file__, 1, mensaje, args, None)
    for clave, valor in extra.items():
        setattr(registro, clave, valor)
    return registro


def _formatear(mensaje: str, *args: object, **extra: object) -> dict[str, object]:
    registro = _registro(mensaje, *args, **extra)
    salida: dict[str, object] = json.loads(FormateadorJson().format(registro))
    return salida


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        (f"nss {NSS_FALSO}", "nss [NSS]"),
        ("afiliación 1234567890", "afiliación [NSS]"),
        (f"curp {CURP_FALSA}", "curp [CURP]"),
        ("correo alguien@example.com", "correo [CORREO]"),
        ("folio 123456789", "folio 123456789"),
        ("sha256 123456789012", "sha256 123456789012"),
    ],
)
def test_redactar(texto: str, esperado: str) -> None:
    assert redactar(texto) == esperado


def test_formato_json_para_cloud_logging() -> None:
    salida = _formatear("documento %s", "procesado")
    assert salida["severity"] == "INFO"
    assert salida["message"] == "documento procesado"
    assert salida["logger"] == "ehr.prueba"
    assert "time" in salida


def test_solo_pasan_campos_permitidos() -> None:
    salida = _formatear("ok", doc_id="abc", nss=NSS_FALSO, texto="nota clínica")
    assert salida["doc_id"] == "abc"
    assert "nss" not in salida
    assert "texto" not in salida
    assert NSS_FALSO not in json.dumps(salida)


def test_mensaje_redactado() -> None:
    salida = _formatear("falló el paciente %s", NSS_FALSO)
    assert NSS_FALSO not in json.dumps(salida)


def test_excepcion_redactada() -> None:
    formateador = FormateadorJson()
    try:
        raise ValueError(f"NSS inválido {NSS_FALSO}")
    except ValueError:
        registro = _registro("error")
        registro.exc_info = sys.exc_info()
    salida = json.loads(formateador.format(registro))
    assert "ValueError" in salida["exception"]
    assert NSS_FALSO not in salida["exception"]


def test_contexto_se_agrega_y_se_restaura() -> None:
    with en_contexto(run_id="r1"):
        with en_contexto(doc_id="d1"):
            salida = _formatear("dentro")
            assert (salida["run_id"], salida["doc_id"]) == ("r1", "d1")
        assert "doc_id" not in _formatear("fuera del interno")
    assert "run_id" not in _formatear("fuera")


def test_contexto_rechaza_campos_no_permitidos() -> None:
    with pytest.raises(ValueError, match="nss"), en_contexto(nss=NSS_FALSO):
        pass


def test_configurar_logging_no_acumula_handlers(capsys: pytest.CaptureFixture[str]) -> None:
    raiz = logging.getLogger()
    handlers_previos, nivel_previo = raiz.handlers[:], raiz.level
    try:
        configurar_logging("INFO")
        configurar_logging("INFO")
        assert len(raiz.handlers) == 1
        logging.getLogger("ehr.prueba").info("hola", extra={"etapa": "prueba"})
        linea = json.loads(capsys.readouterr().out.strip())
        assert linea["etapa"] == "prueba"
    finally:
        raiz.handlers[:], raiz.level = handlers_previos, nivel_previo
