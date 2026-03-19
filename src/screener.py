import sys
import pandas as pd
import json
import os
import re
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv
from tqdm import tqdm
import rispy

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
os.chdir(_ROOT)
from prompts import SYSTEM_PROMPT

# Cargar configuración
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Configuración de archivos
INPUT_DIR = "dataset"
OUTPUT_CSV = "dataset/papers_screened.csv"
OUTPUT_RIS = "dataset/papers_screened.ris"


def _normalize_title(s):
    """Normalizar título para deduplicación: strip, lower, colapsar espacios."""
    if not s or not isinstance(s, str):
        return ""
    return " ".join(str(s).lower().strip().split())


def _extract_year(value):
    """Extraer año de PY o Y1 (ej. '2014//' -> '2014')."""
    if not value:
        return ""
    s = str(value).strip()
    match = re.match(r"(\d{4})", s)
    return match.group(1) if match else s


def load_ris_from_dataset():
    """
    Descubre todos los .ris en dataset/ (y subcarpetas), los carga con rispy
    y devuelve una lista de dicts normalizados con key, title, abstract, year,
    doi, authors, journal y _ris_entry (entrada original para export RIS).
    """
    base = Path(INPUT_DIR)
    if not base.exists():
        return []

    ris_files = list(base.rglob("*.ris"))
    all_entries = []
    key_counter = 0

    for path in sorted(ris_files):
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                with open(path, "r", encoding=encoding) as f:
                    raw_entries = rispy.load(f)
                break
            except (UnicodeDecodeError, Exception):
                continue
        else:
            continue

        for raw in raw_entries:
            key_counter += 1
            title = (
                raw.get("primary_title")
                or raw.get("title")
                or ""
            )
            if isinstance(title, list):
                title = title[0] if title else ""
            title = str(title).strip() if title else ""

            abstract = raw.get("abstract") or ""
            if isinstance(abstract, list):
                abstract = abstract[0] if abstract else ""
            abstract = str(abstract).strip() if abstract else ""

            year = raw.get("year") or raw.get("publication_year") or ""
            if isinstance(year, list):
                year = year[0] if year else ""
            year = _extract_year(year) if year else ""

            doi = raw.get("doi") or ""
            if isinstance(doi, list):
                doi = doi[0] if doi else ""
            doi = str(doi).strip() if doi else ""

            authors = raw.get("authors") or raw.get("first_authors") or []
            if not isinstance(authors, list):
                authors = [authors] if authors else []
            authors_str = "; ".join(str(a).strip() for a in authors if a)

            journal = (
                raw.get("journal_name")
                or raw.get("alternate_title2")
                or raw.get("secondary_title")
                or ""
            )
            if isinstance(journal, list):
                journal = journal[0] if journal else ""
            journal = str(journal).strip() if journal else ""

            # key único: preferir doi, si no title+year, si no índice
            key = doi if doi else f"{_normalize_title(title)}|{year}" or str(key_counter)
            if not doi and (not title and not year):
                key = str(key_counter)

            all_entries.append({
                "key": key,
                "title": title,
                "abstract": abstract,
                "year": year,
                "doi": doi,
                "authors": authors_str,
                "journal": journal,
                "_ris_entry": raw,
            })

    return all_entries


def deduplicate_entries(entries):
    """
    Deduplicar por DOI primero, luego por (title_normalized, year).
    Mantiene la primera aparición de cada duplicado.
    """
    seen_doi = set()
    seen_title_year = set()
    out = []
    for e in entries:
        if e["doi"]:
            if e["doi"] in seen_doi:
                continue
            seen_doi.add(e["doi"])
        else:
            norm = (_normalize_title(e["title"]), e["year"])
            if norm in seen_title_year:
                continue
            seen_title_year.add(norm)
        out.append(e)
    return out


def analyze_paper(title, abstract, year):
    """Envía el paper a la IA para evaluación."""

    user_content = f"""
    Title: {title}
    Year: {year}
    Abstract: {abstract}
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            temperature=0.0,
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        return {
            "decision": "ERROR",
            "reason": str(e),
            "confidence": "LOW",
            "extraction_preview": {},
        }


def main():
    # 1. Cargar todos los RIS desde dataset/
    print("Cargando archivos .ris...")
    entries = load_ris_from_dataset()
    if not entries:
        print(f"No se encontraron archivos .ris en {INPUT_DIR}/")
        return

    entries = deduplicate_entries(entries)
    print(f"Cargados {len(entries)} papers (tras deduplicar).")

    # 2. Ya procesados (reanudar)
    processed_keys = set()
    if os.path.exists(OUTPUT_CSV):
        try:
            df_done = pd.read_csv(OUTPUT_CSV)
            processed_keys = set(df_done["key"].astype(str).tolist())
            print(f"Ya se procesaron {len(processed_keys)} papers anteriormente.")
        except Exception:
            pass

    # 3. Iterar, screenear, guardar CSV incremental
    results = []
    for entry in tqdm(entries, desc="Analizando Papers"):
        if str(entry["key"]) in processed_keys:
            continue

        title = entry["title"]
        abstract = entry["abstract"]
        year = entry["year"]

        if len(abstract) < 20:
            analysis = {
                "decision": "MAYBE",
                "reason": "No abstract available",
                "confidence": "LOW",
                "extraction_preview": {},
            }
        else:
            analysis = analyze_paper(title, abstract, year)

        entry["AI_Decision"] = analysis.get("decision")
        entry["AI_Reason"] = analysis.get("reason")
        entry["AI_Confidence"] = analysis.get("confidence")
        preview = analysis.get("extraction_preview") or {}
        entry["AI_Tech"] = preview.get("technique")
        entry["AI_Rep"] = preview.get("representation")

        results.append(entry)

        # Guardado incremental cada 10 papers
        if len(results) >= 10:
            _append_results_to_csv(results)
            results = []

    if results:
        _append_results_to_csv(results)

    # 4. Exportar RIS solo con INCLUDE y MAYBE (desde el CSV completo)
    _write_ris_include_maybe()

    print("¡Proceso completado!")
    print(f"  CSV (completo): {OUTPUT_CSV}")
    print(f"  RIS (solo INCLUDE/MAYBE): {OUTPUT_RIS}")


def _row_for_csv(entry):
    """Una fila para el CSV, sin _ris_entry."""
    return {
        "key": entry["key"],
        "title": entry["title"],
        "abstract": entry["abstract"],
        "year": entry["year"],
        "doi": entry["doi"],
        "authors": entry["authors"],
        "journal": entry["journal"],
        "AI_Decision": entry.get("AI_Decision"),
        "AI_Reason": entry.get("AI_Reason"),
        "AI_Confidence": entry.get("AI_Confidence"),
        "AI_Tech": entry.get("AI_Tech"),
        "AI_Rep": entry.get("AI_Rep"),
    }


def _append_results_to_csv(results):
    """Escribe/append las filas al CSV (solo columnas útiles, sin _ris_entry)."""
    rows = [_row_for_csv(r) for r in results]
    df = pd.DataFrame(rows)
    file_exists = os.path.exists(OUTPUT_CSV)
    mode = "a" if file_exists else "w"
    header = not file_exists
    df.to_csv(OUTPUT_CSV, mode=mode, header=header, index=False)


def _write_ris_include_maybe():
    """
    Escribe OUTPUT_RIS con solo registros INCLUDE y MAYBE.
    Lee del CSV generado para tener todas las decisiones y reusa _ris_entry
    de la lista en memoria; como al reanudar no tenemos en memoria los ya
    procesados, leemos el CSV y reconstruimos qué entries son INCLUDE/MAYBE.
    Para generar el RIS necesitamos las entradas RIS originales: las tenemos
    solo para las que procesamos en esta ejecución. Para los ya procesados
    antes, no tenemos el _ris_entry. Por tanto: en esta ejecución guardamos
    en memoria todos los entries que SÍ procesamos (con _ris_entry y
    AI_Decision). Para los que ya estaban en el CSV, no tenemos _ris_entry.
    Conclusión: debemos guardar en el CSV suficiente info para no depender
    de _ris_entry para los ya procesados. Pero el plan dice escribir RIS
    con rispy desde el dict original. Entonces la única forma es tener en
    memoria o en disco las entradas RIS originales. La forma más simple:
    al cargar los RIS, guardamos cada entry con _ris_entry. Cuando
    reanudamos, cargamos el CSV y vemos qué keys tienen INCLUDE/MAYBE;
    pero para esos no tenemos _ris_entry si fueron procesados en una run
    anterior. Así que para reanudar correctamente y aun así poder
    exportar RIS al final, tenemos dos opciones:
    A) No reanudar por CSV para el RIS: al final de cada run, generamos
       el RIS solo con los INCLUDE/MAYBE de los entries que tenemos en
       memoria en esta run. Eso significa que el RIS se regenera solo con
       los de esta ejecución, no con todos los históricos. Malo.
    B) Al final, leer el CSV completo, y para cada fila con INCLUDE/MAYBE
       necesitamos el _ris_entry. Como no lo tenemos en CSV, debemos
       guardar en algún lado las entradas RIS de todos los papers (por key).
       Por ejemplo: al cargar RIS y dedup, tenemos N entries con _ris_entry.
       Cuando reanudamos, procesamos solo los no procesados; al final
       tenemos en memoria solo los entries que procesamos en esta run.
       Los ya procesados están en el CSV pero no tenemos su _ris_entry.
    Conclusión: para poder exportar un RIS completo (todos los INCLUDE/MAYBE
    históricos) necesitamos siempre recargar todos los RIS y cruzar por key
    con el CSV. Es decir: al final de main(), (1) leer CSV completo, (2)
    cargar de nuevo todos los RIS y dedup (misma key), (3) para cada fila
    del CSV con AI_Decision in ('INCLUDE','MAYBE'), buscar el entry por key
    en la lista recién cargada (tiene _ris_entry), y añadir ese _ris_entry
    a la lista para rispy.dump(). Así el RIS siempre refleja el CSV.
    """
    if not os.path.exists(OUTPUT_CSV):
        return

    df = pd.read_csv(OUTPUT_CSV)
    include_maybe = df[df["AI_Decision"].isin(("INCLUDE", "MAYBE"))]
    if include_maybe.empty:
        # Escribir archivo vacío o no escribir
        with open(OUTPUT_RIS, "w", encoding="utf-8") as f:
            f.write("")
        return

    # Recargar entries con _ris_entry para tener los dicts originales
    all_entries = load_ris_from_dataset()
    all_entries = deduplicate_entries(all_entries)
    by_key = {str(e["key"]): e["_ris_entry"] for e in all_entries}

    ris_entries = []
    for _, row in include_maybe.iterrows():
        key = str(row.get("key", ""))
        if key not in by_key:
            continue
        raw = by_key[key]
        # Copia para no mutar el original; opcional: añadir N1 con decisión
        raw = dict(raw)
        dec = row.get("AI_Decision", "")
        if dec:
            existing = raw.get("notes")
            if isinstance(existing, list):
                raw["notes"] = list(existing)
            elif existing:
                raw["notes"] = [str(existing)]
            else:
                raw["notes"] = []
            raw["notes"].append(f"AI_Decision: {dec}")
        ris_entries.append(raw)

    if ris_entries:
        with open(OUTPUT_RIS, "w", encoding="utf-8") as f:
            rispy.dump(ris_entries, f)


if __name__ == "__main__":
    main()
