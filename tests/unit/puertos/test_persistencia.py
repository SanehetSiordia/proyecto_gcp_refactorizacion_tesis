from datetime import date

import pytest

from ehr_pipeline.domain import (
    Chunk,
    DocType,
    DocumentoAnonimizado,
    Etiqueta,
    Label,
    NotaIngreso,
    RawDocumento,
    ResultadoIngesta,
)
from ehr_pipeline.extraction import PdfTextExtractor, TextoPlanoExtractor
from ehr_pipeline.persistence import (
    BlobReader,
    IngestionLedger,
    InMemoryBlobReader,
    InMemoryIngestionLedger,
    InMemoryRepository,
    ReferenciaBlob,
    Repository,
)

DOC_ID = "d" * 64
PATIENT_ID = "e" * 64
REF = ReferenciaBlob(bucket="bucket-de-prueba", nombre="ingreso/doc.pdf", generacion=1)


def _anonimo() -> DocumentoAnonimizado[NotaIngreso]:
    return DocumentoAnonimizado[NotaIngreso](
        doc_id=DOC_ID,
        patient_id=PATIENT_ID,
        contenido=NotaIngreso(fecha_doc=date(2020, 1, 1)),
        parser_version="p-1",
        anonimizacion_version="a-1",
    )


def test_los_fakes_cumplen_los_puertos() -> None:
    # Si un fake deja de cumplir su puerto, mypy falla en estas asignaciones.
    extractor: PdfTextExtractor = TextoPlanoExtractor()
    lector: BlobReader = InMemoryBlobReader()
    registro: IngestionLedger = InMemoryIngestionLedger()
    repositorio: Repository = InMemoryRepository()
    assert all((extractor, lector, registro, repositorio))


def test_referencia_blob_arma_la_uri() -> None:
    assert REF.uri == "gs://bucket-de-prueba/ingreso/doc.pdf"


def test_blob_reader_y_extractor() -> None:
    lector = InMemoryBlobReader()
    lector.agregar(REF, b"nota de ingreso")
    assert TextoPlanoExtractor().extraer(lector.leer(REF)) == "nota de ingreso"
    with pytest.raises(FileNotFoundError):
        lector.leer(ReferenciaBlob(bucket="bucket-de-prueba", nombre="no-existe.pdf"))


def test_ledger_hace_idempotente_la_ingesta() -> None:
    registro = InMemoryIngestionLedger()
    assert registro.reservar(DOC_ID)
    assert not registro.reservar(DOC_ID)
    registro.cerrar(DOC_ID, ResultadoIngesta.OK)
    assert registro.estados[DOC_ID] is ResultadoIngesta.OK
    with pytest.raises(KeyError):
        registro.cerrar("f" * 64, ResultadoIngesta.OK)


def test_repositorio_reemplaza_por_llave() -> None:
    repo = InMemoryRepository()
    repo.guardar_documento(_anonimo())
    repo.guardar_documento(_anonimo())
    chunk = Chunk(
        patient_id=PATIENT_ID,
        doc_id=DOC_ID,
        doc_type=DocType.INGRESO,
        seccion="plan",
        indice=0,
        texto="x",
    )
    repo.guardar_chunks([chunk, chunk])
    repo.guardar_etiqueta(
        Etiqueta(
            patient_id=PATIENT_ID,
            label=Label.TEP,
            codigos_cie10=("I269",),
            catalogo_cie10_version="1",
        )
    )
    assert (len(repo.documentos), len(repo.chunks), len(repo.etiquetas)) == (1, 1, 1)


def test_repositorio_rechaza_raw_en_tiempo_de_ejecucion() -> None:
    raw = RawDocumento[NotaIngreso](
        doc_id=DOC_ID,
        nss="01234567890",
        contenido=NotaIngreso(fecha_doc=date(2020, 1, 1)),
        parser_version="p",
    )
    with pytest.raises(TypeError, match="anonimizados"):
        InMemoryRepository().guardar_documento(raw)  # type: ignore[arg-type]
