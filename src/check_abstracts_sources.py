#!/usr/bin/env python3
"""
Verifica si los MAYBE (sin abstract en CSV) realmente no tienen abstract en los RIS
o si no estamos leyendo algún campo (ej. N2/notes_abstract).
Reporte por fuente (.ris).
"""
import os
import sys
import pandas as pd
from pathlib import Path
import rispy

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
os.chdir(_ROOT)

INPUT_DIR = "dataset"
CSV_PATH = "dataset/papers_screened.csv"


def _extract_year(value):
    import re
    if not value:
        return ""
    s = str(value).strip()
    m = re.match(r"(\d{4})", s)
    return m.group(1) if m else s


def _normalize_title(s):
    if not s or not isinstance(s, str):
        return ""
    return " ".join(str(s).lower().strip().split())


def get_abstract_from_raw(raw):
    """Obtener texto de abstract desde la entrada rispy: AB o N2 (notes_abstract)."""
    # rispy: AB -> abstract, N2 -> notes_abstract
    ab = raw.get("abstract") or raw.get("notes_abstract") or ""
    if isinstance(ab, list):
        ab = ab[0] if ab else ""
    return str(ab).strip() if ab else ""


def main():
    df = pd.read_csv(CSV_PATH)
    maybes = df[df["AI_Decision"] == "MAYBE"]
    keys_sin_abstract_csv = set(maybes["key"].astype(str).tolist())

    print("=" * 60)
    print("1. CONFIRMACIÓN DESDE EL CSV")
    print("=" * 60)
    print(f"Total MAYBE en CSV: {len(maybes)}")
    print(f"Esos MAYBE tienen abstract NaN: {maybes['abstract'].isna().sum()}")
    print()

    base = Path(INPUT_DIR)
    ris_files = sorted(p for p in base.rglob("*.ris") if "papers_screened" not in p.name)

    # Por archivo RIS: total, con abstract (en RIS), sin abstract (en RIS)
    stats = []
    # Para cruce: key -> (tiene_abstract_en_ris, fuente, raw_keys_con_datos)
    key_en_ris = {}

    for path in ris_files:
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                with open(path, "r", encoding=encoding) as f:
                    raw_entries = rispy.load(f)
                break
            except Exception:
                continue
        else:
            continue

        con_abstract = 0
        sin_abstract = 0
        fuente = str(path.relative_to(base)) if path.is_relative_to(base) else path.name

        for raw in raw_entries:
            title = raw.get("primary_title") or raw.get("title") or ""
            if isinstance(title, list):
                title = title[0] if title else ""
            title = str(title).strip() if title else ""

            year = raw.get("year") or raw.get("publication_year") or ""
            if isinstance(year, list):
                year = year[0] if year else ""
            year = _extract_year(year) if year else ""

            doi = raw.get("doi") or ""
            if isinstance(doi, list):
                doi = doi[0] if doi else ""
            doi = str(doi).strip() if doi else ""

            key = doi if doi else f"{_normalize_title(title)}|{year}" or ""

            abstract_text = get_abstract_from_raw(raw)
            # Solo registrar la primera aparición del key (como hace el screener con dedup)
            if key and key not in key_en_ris:
                if abstract_text and len(abstract_text) >= 20:
                    key_en_ris[key] = (True, fuente, None)
                else:
                    keys_con_valor = [k for k, v in raw.items() if v and k not in ("authors", "first_authors", "keywords", "urls")]
                    key_en_ris[key] = (False, fuente, keys_con_valor)

            if abstract_text and len(abstract_text) >= 20:
                con_abstract += 1
            else:
                sin_abstract += 1

        stats.append((fuente, len(raw_entries), con_abstract, sin_abstract))

    print("=" * 60)
    print("2. REPORTE POR FUENTE (archivo .ris)")
    print("=" * 60)
    print(f"{'Fuente':<55} {'Total':>6} {'Con AB':>8} {'Sin AB':>8}")
    print("-" * 60)
    for fuente, total, con, sin in stats:
        print(f"{fuente:<55} {total:>6} {con:>8} {sin:>8}")
    print("-" * 60)
    print(f"{'TOTAL (puede haber duplicados entre archivos)':<55} {sum(s[1] for s in stats):>6} {sum(s[2] for s in stats):>8} {sum(s[3] for s in stats):>8}")
    print()

    # Cruce: de los 838 keys que en CSV tienen MAYBE (abstract NaN), ¿en el RIS tenían abstract?
    print("=" * 60)
    print("3. RECONFIRMACIÓN: ¿Falta en RIS o no lo leímos?")
    print("=" * 60)

    en_ris_con_abstract = 0
    en_ris_sin_abstract = 0
    no_encontrado = 0
    muestras_sin_abstract_raw = []

    for k in keys_sin_abstract_csv:
        key = str(k).strip()
        if key == "nan" or not key:
            no_encontrado += 1
            continue
        if key not in key_en_ris:
            no_encontrado += 1
            continue
        tiene, fuente, raw_keys = key_en_ris[key]
        if tiene:
            en_ris_con_abstract += 1
        else:
            en_ris_sin_abstract += 1
            if raw_keys and len(muestras_sin_abstract_raw) < 5:
                muestras_sin_abstract_raw.append((key[:60], fuente, raw_keys))

    no_encontrado = len(keys_sin_abstract_csv) - en_ris_con_abstract - en_ris_sin_abstract

    print(f"De los {len(keys_sin_abstract_csv)} MAYBE (abstract NaN en CSV):")
    print(f"  - En RIS SÍ tenían abstract (AB/N2 >= 20 chars): {en_ris_con_abstract}  -> no deberían ser MAYBE, posible bug de extracción.")
    print(f"  - En RIS NO tenían abstract (o < 20 chars):      {en_ris_sin_abstract}  -> realmente sin abstract.")
    print(f"  - Key no encontrado en recorrido (dedup):         {no_encontrado}")
    print()

    if muestras_sin_abstract_raw:
        print("Muestra de 5 entradas RIS sin abstract: claves del dict que sí tienen valor (por si usan otro tag):")
        for key, fuente, raw_keys in muestras_sin_abstract_raw:
            print(f"  key={key[:50]}... fuente={fuente}")
            print(f"    keys con valor: {raw_keys}")
    print()

    # Desglose por fuente de los 838 MAYBE
    from collections import Counter
    fuentes_maybe = Counter()
    for k in keys_sin_abstract_csv:
        key = str(k).strip()
        if key and key != "nan" and key in key_en_ris:
            _, fuente, _ = key_en_ris[key]
            fuentes_maybe[fuente] += 1
    print("Desglose de los 838 MAYBE por archivo .ris de origen (primera aparición en dedup):")
    for fu, cnt in fuentes_maybe.most_common():
        print(f"  {fu}: {cnt}")
    print()

    if en_ris_con_abstract > 0:
        print(">>> Conclusión: Hay entradas que SÍ tenían abstract en el RIS pero quedaron MAYBE. Revisar extracción (¿usar también notes_abstract/N2?).")
    else:
        print(">>> Conclusión: Los MAYBE corresponden a referencias que realmente NO traen abstract (o < 20 caracteres) en los archivos RIS.")


if __name__ == "__main__":
    main()
