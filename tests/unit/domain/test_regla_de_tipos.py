"""La regla de tipos del plan, comprobada con mypy: guardar un ``RawDocumento`` no compila."""

from pathlib import Path

from mypy import api

CODIGO = """
from ehr_pipeline.domain import DocumentoAnonimizado, NotaIngreso, RawDocumento

def guardar(doc: DocumentoAnonimizado[NotaIngreso]) -> None: ...

def pipeline(raw: RawDocumento[NotaIngreso]) -> None:
    guardar(raw)
"""


def test_mypy_rechaza_guardar_un_raw_documento(tmp_path: Path) -> None:
    archivo = tmp_path / "intento.py"
    archivo.write_text(CODIGO, encoding="utf-8")
    salida, _, codigo = api.run(
        [str(archivo), "--strict", "--no-incremental", "--cache-dir", str(tmp_path / ".mypy")]
    )
    assert codigo == 1
    assert 'incompatible type "RawDocumento[NotaIngreso]"' in salida
