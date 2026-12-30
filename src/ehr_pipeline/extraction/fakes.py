"""Extractor para pruebas: trata el "PDF" como texto UTF-8."""


class TextoPlanoExtractor:
    version = "texto-plano-1"

    def extraer(self, contenido: bytes) -> str:
        return contenido.decode("utf-8")
