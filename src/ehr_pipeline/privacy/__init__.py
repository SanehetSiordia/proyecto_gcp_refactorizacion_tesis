"""Anonimización: el único camino por el que los datos salen del proceso."""

from ehr_pipeline.privacy.base import Pseudonymizer, TextMasker
from ehr_pipeline.privacy.deidentifier import Deidentifier
from ehr_pipeline.privacy.fakes import HmacPseudonymizer, RegexTextMasker

__all__ = ["Deidentifier", "HmacPseudonymizer", "Pseudonymizer", "RegexTextMasker", "TextMasker"]
