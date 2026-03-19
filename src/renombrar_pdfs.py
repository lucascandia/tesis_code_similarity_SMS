#!/usr/bin/env python3
"""
Renombra PDFs en dataset/pdfs_descargados/ sin prefijo numérico,
alineándolos con filas de matriz_extraccion_Fase2.csv mediante fuzzy matching
sobre D1_Titulo.

Instalación recomendada:
    pip install thefuzz[speedup]

Si no instalás thefuzz, el script intentará usar difflib (más lento / distinto umbral).
"""
from __future__ import annotations

import os
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
os.chdir(_ROOT)

CSV_PATH = _ROOT / "dataset/matriz_extraccion_Fase2.csv"
PDF_DIR = _ROOT / "dataset/pdfs_descargados"
ENCODING = "utf-8-sig"
SIMILARITY_THRESHOLD = 70  # porcentaje 0-100
TITLE_SLUG_MAX_LEN = 120

# Patrón: ya mapeado al índice del CSV (mismo criterio que pdf_data_extractor.py)
ALREADY_MAPPED = re.compile(r"^\d+_")


def _normalize_for_match(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    s = re.sub(r"[^\w\s]", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def slug_from_title(title: str, max_len: int = TITLE_SLUG_MAX_LEN) -> str:
    """Nombre de archivo seguro a partir del título."""
    t = str(title).strip()
    if not t:
        return "paper"
    # Quitar caracteres problemáticos en nombres de archivo
    t = re.sub(r'[<>:"/\\|?*]', "", t)
    t = re.sub(r"\s+", "_", t)
    t = re.sub(r"_+", "_", t).strip("_")
    if not t:
        t = "paper"
    return t[:max_len]


def best_fuzzy_match(
    query: str,
    rows: list[tuple[int, str]],
) -> tuple[int | None, str | None, float]:
    """
    Devuelve (índice_fila, título_elegido, puntuación 0-100).
    """
    q = _normalize_for_match(query)
    if not q:
        return None, None, 0.0

    try:
        from thefuzz import fuzz

        best_idx: int | None = None
        best_title: str | None = None
        best_score = -1.0
        for idx, title in rows:
            t = _normalize_for_match(str(title))
            if not t:
                continue
            # token_sort_ratio suele ir mejor con títulos truncados vs nombre de archivo
            s = float(fuzz.token_sort_ratio(q, t))
            if s > best_score:
                best_score = s
                best_idx = idx
                best_title = str(title)
        return best_idx, best_title, best_score
    except ImportError:
        import difflib

        choices_norm = []
        for idx, title in rows:
            t = _normalize_for_match(str(title))
            if t:
                choices_norm.append((idx, str(title), t))
        if not choices_norm:
            return None, None, 0.0
        matches = difflib.get_close_matches(
            q,
            [c[2] for c in choices_norm],
            n=1,
            cutoff=0.0,
        )
        if not matches:
            return None, None, 0.0
        m = matches[0]
        for idx, title, tn in choices_norm:
            if tn == m:
                # Aproximar a 0-100 como ratio de igualdad de caracteres
                ratio = difflib.SequenceMatcher(None, q, m).ratio() * 100
                return idx, title, ratio
        return None, None, 0.0


def index_already_used(pdf_dir: Path, row_index: int, exclude_path: Path | None) -> bool:
    """True si ya existe algún PDF con prefijo '{row_index}_' distinto de exclude_path."""
    prefix = f"{row_index}_"
    for p in pdf_dir.glob("*.pdf"):
        if exclude_path and p.resolve() == exclude_path.resolve():
            continue
        if p.name.startswith(prefix):
            return True
    return False


def main() -> int:
    if not CSV_PATH.is_file():
        print(f"Error: no se encuentra el CSV: {CSV_PATH}", file=sys.stderr)
        return 1
    if not PDF_DIR.is_dir():
        print(f"Error: no existe la carpeta: {PDF_DIR}", file=sys.stderr)
        return 1

    df = pd.read_csv(CSV_PATH, encoding=ENCODING)
    if "D1_Titulo" not in df.columns:
        print("Error: el CSV no tiene columna D1_Titulo", file=sys.stderr)
        return 1

    rows: list[tuple[int, str]] = []
    for idx, row in df.iterrows():
        rows.append((int(idx), str(row["D1_Titulo"])))

    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    renamed = 0
    skipped_already = 0
    unresolved: list[tuple[str, str]] = []  # (archivo, motivo)

    try:
        import thefuzz  # noqa: F401
    except ImportError:
        print(
            "Aviso: thefuzz no instalado; se usa difflib (menos fiable para títulos largos).\n"
            "  pip install thefuzz[speedup]\n",
            file=sys.stderr,
        )

    for pdf_path in pdfs:
        name = pdf_path.name
        if ALREADY_MAPPED.match(name):
            skipped_already += 1
            continue

        stem = pdf_path.stem
        idx_match, title_match, score = best_fuzzy_match(stem, rows)

        if idx_match is None or score < SIMILARITY_THRESHOLD:
            unresolved.append(
                (
                    name,
                    f"similitud insuficiente (mejor: {score:.1f}%, umbral {SIMILARITY_THRESHOLD}%)"
                    if idx_match is not None
                    else "sin coincidencia útil",
                )
            )
            continue

        slug = slug_from_title(title_match or stem)
        new_name = f"{idx_match}_{slug}.pdf"
        dest = PDF_DIR / new_name

        # Mismo archivo ya con ese nombre (raro)
        if dest.resolve() == pdf_path.resolve():
            continue

        if dest.exists():
            unresolved.append(
                (name, f"destino ya existe: {new_name}"),
            )
            continue

        if index_already_used(PDF_DIR, idx_match, exclude_path=pdf_path):
            unresolved.append(
                (
                    name,
                    f"índice {idx_match} ya ocupado por otro PDF (fila CSV: {title_match[:60]}…)"
                    if title_match and len(title_match) > 60
                    else f"índice {idx_match} ya ocupado por otro PDF",
                ),
            )
            continue

        try:
            pdf_path.rename(dest)
            renamed += 1
            print(f"OK [{score:.0f}%] {name} -> {new_name}")
        except OSError as e:
            unresolved.append((name, f"error al renombrar: {e}"))

    print()
    print("=" * 60)
    print("RESUMEN")
    print("=" * 60)
    print(f"PDFs ya con formato NombreCorrecto (omitidos): {skipped_already}")
    print(f"Renombrados exitosamente: {renamed}")
    print(f"Requieren revisión manual: {len(unresolved)}")
    if unresolved:
        print()
        print("--- No resueltos / revisar manualmente ---")
        for fname, reason in unresolved:
            print(f"  • {fname}")
            print(f"    → {reason}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
