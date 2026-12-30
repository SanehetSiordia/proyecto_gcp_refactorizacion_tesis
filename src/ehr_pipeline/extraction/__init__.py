"""Extracción del texto de los PDF."""

from ehr_pipeline.extraction.base import PdfTextExtractor
from ehr_pipeline.extraction.fakes import TextoPlanoExtractor

__all__ = ["PdfTextExtractor", "TextoPlanoExtractor"]
