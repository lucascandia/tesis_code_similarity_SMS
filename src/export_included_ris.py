#!/usr/bin/env python3
"""
Exporta un .ris con solo las referencias INCLUDE desde papers_screened.ris.
Elimina el tag N1 (notas de IA) y conserva solo campos bibliográficos estándar.
"""
import os
import sys
from pathlib import Path
import rispy

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
os.chdir(_ROOT)

INPUT_RIS = "dataset/papers_screened.ris"
OUTPUT_RIS = "dataset/papers_included_only.ris"

# Campos relevantes para papers (tags estándar bibliográficos). Excluye notes (N1) y custom/otros.
WHITELIST_KEYS = {
    "type_of_reference",
    "primary_title",
    "title",
    "secondary_title",
    "tertiary_title",
    "short_title",
    "authors",
    "first_authors",
    "secondary_authors",
    "tertiary_authors",
    "subsidiary_authors",
    "year",
    "publication_year",
    "abstract",
    "doi",
    "journal_name",
    "volume",
    "start_page",
    "end_page",
    "issn",
    "number",
    "publisher",
    "place_published",
    "urls",
    "alternate_title1",
    "alternate_title2",
    "alternate_title3",
    "id",
    "date",
    "language",
    "keywords",
    "edition",
    "section",
}


def is_include_entry(entry):
    """True si la entrada tiene N1 con 'AI_Decision: INCLUDE'."""
    notes = entry.get("notes")
    if not notes:
        return False
    if isinstance(notes, list):
        for n in notes:
            if "AI_Decision: INCLUDE" in str(n):
                return True
        return False
    return "AI_Decision: INCLUDE" in str(notes)


def strip_to_relevant(entry):
    """Copia solo las claves de la lista blanca; elimina notes y resto."""
    return {k: v for k, v in entry.items() if k in WHITELIST_KEYS and v is not None}


def main():
    with open(INPUT_RIS, "r", encoding="utf-8") as f:
        entries = rispy.load(f)

    included = [e for e in entries if is_include_entry(e)]
    cleaned = [strip_to_relevant(e) for e in included]

    with open(OUTPUT_RIS, "w", encoding="utf-8") as f:
        rispy.dump(cleaned, f)

    print(f"Entradas INCLUDE: {len(included)}")
    print(f"Escrito: {OUTPUT_RIS}")


if __name__ == "__main__":
    main()
