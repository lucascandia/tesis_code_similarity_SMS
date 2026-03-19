"""Prompts y criterios para el pipeline SMS (screening y extracción)."""
from prompts.criteria import SYSTEM_PROMPT
from prompts.extraction import EXTRACTION_PROMPT_ABSTRACT, EXTRACTION_PROMPT_PDF

__all__ = ["SYSTEM_PROMPT", "EXTRACTION_PROMPT_ABSTRACT", "EXTRACTION_PROMPT_PDF"]
