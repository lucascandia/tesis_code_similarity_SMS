"""
Fase 2 del SMS: extracción de datos (D3_Representacion, D4_Algoritmo_Modelo, Resumen)
a partir de los papers INCLUDE. Entrada: papers_included_only.ris (solo aceptados).
"""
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

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

INPUT_RIS = "dataset/papers_included_only.ris"
OUTPUT_CSV = "dataset/matriz_extraccion_Fase2.csv"

from prompts import EXTRACTION_PROMPT_ABSTRACT

def _extract_year(value):
    if not value:
        return ""
    s = str(value).strip()
    m = re.match(r"(\d{4})", s)
    return m.group(1) if m else s


def load_papers_from_ris(path):
    """Carga el RIS y devuelve lista de dicts con key, title, abstract, year, doi, url."""
    with open(path, "r", encoding="utf-8") as f:
        entries = rispy.load(f)

    papers = []
    for i, raw in enumerate(entries):
        title = raw.get("primary_title") or raw.get("title") or ""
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

        urls = raw.get("urls") or []
        if not isinstance(urls, list):
            urls = [urls] if urls else []
        url = urls[0].strip() if urls and str(urls[0]).strip() else ""

        id_paper = doi if doi else f"{title[:50]}|{year}" if title or year else str(i)
        papers.append({
            "id": id_paper,
            "title": title,
            "abstract": abstract,
            "year": year,
            "doi": doi,
            "url": url,
        })
    return papers


def extract_data(title, abstract):
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": EXTRACTION_PROMPT_ABSTRACT},
                {"role": "user", "content": f"Título: {title}\nAbstract: {abstract}"},
            ],
            temperature=0.0,
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        return {
            "D3_Representacion": ["Error"],
            "D4_Algoritmo_Modelo": ["Error"],
            "Breve_Resumen": str(e),
        }


def _to_list(x):
    """Asegura que D3/D4 sean listas para el join."""
    if isinstance(x, list):
        return x
    if isinstance(x, str):
        return [x] if x else []
    return []


def main():
    if not os.path.exists(INPUT_RIS):
        print(f"No se encuentra {INPUT_RIS}. Ejecuta antes export_included_ris.py.")
        return

    print("Cargando papers desde RIS (solo incluidos)...")
    papers = load_papers_from_ris(INPUT_RIS)
    print(f"Se encontraron {len(papers)} papers para extraer datos.")

    processed_ids = set()
    if os.path.exists(OUTPUT_CSV):
        try:
            df_done = pd.read_csv(OUTPUT_CSV, encoding="utf-8-sig")
            processed_ids = set(df_done["ID_Paper"].astype(str).tolist())
            print(f"Ya procesados (reanudar): {len(processed_ids)}")
        except Exception:
            pass

    extracciones = []
    for paper in tqdm(papers, desc="Extrayendo D3 y D4"):
        if str(paper["id"]) in processed_ids:
            continue

        title = paper["title"]
        abstract = paper["abstract"]

        datos = extract_data(title, abstract)

        d3 = _to_list(datos.get("D3_Representacion"))
        d4 = _to_list(datos.get("D4_Algoritmo_Modelo"))
        fila = {
            "ID_Paper": paper["id"],
            "D1_Titulo": title,
            "D2_Ano": paper["year"],
            "D3_Representacion": ", ".join(d3),
            "D4_Algoritmo_Modelo": ", ".join(d4),
            "Resumen_IA": datos.get("Breve_Resumen", ""),
            "URL_o_DOI": paper["url"] or paper["doi"] or "",
        }
        extracciones.append(fila)

    if not extracciones:
        print("No hay registros nuevos que extraer.")
        if processed_ids:
            print(f"Matriz existente: {OUTPUT_CSV}")
        return

    df_new = pd.DataFrame(extracciones)
    file_exists = os.path.exists(OUTPUT_CSV)
    mode = "a" if file_exists else "w"
    header = not file_exists
    df_new.to_csv(OUTPUT_CSV, mode=mode, header=header, index=False, encoding="utf-8-sig")

    print(f"\nExtracción completada. Revisa: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
