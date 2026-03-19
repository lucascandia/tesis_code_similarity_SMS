"""
Fase 2b: Extracción de datos desde PDFs (D5, D6, D7, D8) para el SMS.

Por cada fila de matriz_extraccion_Fase2.csv que tenga un PDF en
dataset/pdfs_descargados/ (identificado por el índice de fila al inicio del
nombre del archivo), extrae la segunda mitad del texto del PDF y llama a
la API de OpenAI para obtener D5–D8. Guarda el resultado completo en
dataset/matriz_extraccion_Final.csv.

Reprocesar (ignora caché de matriz_extraccion_Final.csv para esas filas):

  python pdf_data_extractor.py --reprocess-indices 41,73,10
  python src/pdf_data_extractor.py --reprocess-all-pdfs   # todas las filas con PDF
"""

import argparse
import os
import re
import json
import sys
import glob
from pathlib import Path

import fitz          # PyMuPDF
import pandas as pd
from openai import OpenAI
from dotenv import load_dotenv
from tqdm import tqdm

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
os.chdir(_ROOT)

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

INPUT_CSV  = "dataset/matriz_extraccion_Fase2.csv"
OUTPUT_CSV = "dataset/matriz_extraccion_Final.csv"
PDF_DIR    = "dataset/pdfs_descargados"

# Secciones de interés (segunda mitad del paper)
TARGET_SECTIONS = re.compile(
    r"(evaluation|experimental results?|experiments?|results?|"
    r"threats? to validity|limitations?|discussion|conclusion)",
    re.IGNORECASE,
)

from prompts import EXTRACTION_PROMPT_PDF

MAX_CHARS = 20_000   # máximo de caracteres enviados a la API por PDF


def build_pdf_index(pdf_dir):
    """
    Mapea índice_de_fila -> ruta_del_PDF.
    Los archivos se llaman "<idx>_Titulo.pdf" donde <idx> es el índice del CSV.
    """
    index = {}
    for path in glob.glob(os.path.join(pdf_dir, "*.pdf")):
        filename = os.path.basename(path)
        m = re.match(r"^(\d+)_", filename)
        if m:
            index[int(m.group(1))] = path
    return index


def extract_second_half_text(pdf_path, max_chars=MAX_CHARS):
    """
    Abre el PDF y extrae texto de su segunda mitad (a partir de la página
    central). Prioriza páginas cuyo contenido mencione secciones de interés.
    Devuelve un string con el texto relevante (máximo max_chars caracteres).
    """
    try:
        doc = fitz.open(pdf_path)
        n = len(doc)
        if n == 0:
            return ""

        # Comenzar desde la mitad del documento
        start_page = max(0, n // 2)
        pages = list(range(start_page, n))

        # Primero intentar con páginas que contengan palabras clave
        priority_text = []
        other_text = []
        for pg in pages:
            text = doc[pg].get_text("text")
            if TARGET_SECTIONS.search(text):
                priority_text.append(text)
            else:
                other_text.append(text)

        combined = "\n".join(priority_text + other_text)
        doc.close()
        return combined[:max_chars]
    except Exception as e:
        return f"[Error al leer PDF: {e}]"


def call_openai(text, title):
    """Llama a la API de OpenAI y devuelve un dict con D5-D8."""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": EXTRACTION_PROMPT_PDF},
                {
                    "role": "user",
                    "content": (
                        f"Título del paper: {title}\n\n"
                        f"Texto extraído del PDF:\n{text}"
                    ),
                },
            ],
            temperature=0.0,
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        return {
            "D5_Datasets_Utilizados": "Error",
            "D6_Metricas_Rendimiento": "Error",
            "D7_Ventajas_Eficiencia": "Error",
            "D8_Limitaciones_Amenazas": str(e),
        }


def empty_result():
    return {
        "D5_Datasets_Utilizados": "PDF no disponible",
        "D6_Metricas_Rendimiento": "PDF no disponible",
        "D7_Ventajas_Eficiencia": "PDF no disponible",
        "D8_Limitaciones_Amenazas": "PDF no disponible",
    }


def parse_args():
    p = argparse.ArgumentParser(
        description="Extrae D5–D8 desde PDFs alineados por índice de fila del CSV."
    )
    p.add_argument(
        "--reprocess-indices",
        type=str,
        default=None,
        metavar="N,M,...",
        help="Índices de fila del CSV (mismo número que el prefijo del PDF, ej. 41 en 41_titulo.pdf). "
        "Separa por coma. Fuerza nueva extracción API aunque ya exista en Final.",
    )
    p.add_argument(
        "--reprocess-all-pdfs",
        action="store_true",
        help="Reprocesar todas las filas que tengan un PDF en pdfs_descargados/ (muchas llamadas a la API).",
    )
    return p.parse_args()


def main():
    args = parse_args()

    if not os.path.exists(PDF_DIR):
        print(f"Carpeta de PDFs no encontrada: {PDF_DIR}")
        return

    df = pd.read_csv(INPUT_CSV, encoding="utf-8-sig")
    print(f"Papers en CSV: {len(df)}")

    pdf_index = build_pdf_index(PDF_DIR)
    print(f"PDFs disponibles: {len(pdf_index)} ({sorted(pdf_index.keys())})")

    # ID_Paper a forzar reproceso (no usar filas cacheadas de Final)
    force_reprocess_ids = set()
    if args.reprocess_all_pdfs:
        for idx in pdf_index:
            if idx in df.index:
                force_reprocess_ids.add(str(df.at[idx, "ID_Paper"]))
            else:
                print(f"Aviso: índice PDF {idx} no existe como fila en el CSV (índice ignorado).")
        print(f"--reprocess-all-pdfs: {len(force_reprocess_ids)} papers con PDF forzados a reprocesar.")
    if args.reprocess_indices:
        raw = [x.strip() for x in args.reprocess_indices.split(",") if x.strip()]
        for s in raw:
            try:
                i = int(s)
            except ValueError:
                print(f"Aviso: índice inválido '{s}', se omite.")
                continue
            if i not in df.index:
                print(f"Aviso: fila índice {i} fuera de rango (0–{len(df) - 1}).")
                continue
            force_reprocess_ids.add(str(df.at[i, "ID_Paper"]))
        print(f"--reprocess-indices: {len(force_reprocess_ids)} ID(s) a reprocesar.")

    # Reanudación: leer OUTPUT_CSV si ya existe y saltar los ya procesados
    processed_ids = set()
    done_by_id = {}
    if os.path.exists(OUTPUT_CSV):
        df_done = pd.read_csv(OUTPUT_CSV, encoding="utf-8-sig")
        already_done = df_done[df_done["D5_Datasets_Utilizados"].notna()]
        processed_ids = set(already_done["ID_Paper"].astype(str).tolist())
        for _, r in already_done.iterrows():
            done_by_id[str(r["ID_Paper"])] = r.to_dict()
        print(f"Ya en Final (caché): {len(processed_ids)} filas con D5 no nulo")

    results = []
    for idx, row in tqdm(df.iterrows(), total=len(df), desc="Extrayendo desde PDFs"):
        result_row = row.to_dict()
        pid = str(row["ID_Paper"])

        if pid in processed_ids and pid not in force_reprocess_ids:
            results.append(done_by_id[pid])
            continue

        if idx in pdf_index:
            pdf_path = pdf_index[idx]
            text = extract_second_half_text(pdf_path)

            if text.startswith("[Error"):
                result_row.update({
                    "D5_Datasets_Utilizados": "Error al leer PDF",
                    "D6_Metricas_Rendimiento": "Error al leer PDF",
                    "D7_Ventajas_Eficiencia": "Error al leer PDF",
                    "D8_Limitaciones_Amenazas": text,
                })
            else:
                extracted = call_openai(text, str(row["D1_Titulo"]))
                result_row.update(extracted)
        else:
            result_row.update(empty_result())

        results.append(result_row)

    df_final = pd.DataFrame(results)
    df_final.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    print(f"\nResultado guardado en: {OUTPUT_CSV}")

    # Resumen
    df_with_pdf = df_final[df_final["D5_Datasets_Utilizados"] != "PDF no disponible"]
    print(f"Papers con datos extraídos desde PDF: {len(df_with_pdf)}")
    if len(df_with_pdf):
        print("\nResumen de PDFs procesados:")
        for _, r in df_with_pdf.iterrows():
            print(f"  [{r.name}] {str(r['D1_Titulo'])[:60]}")
            print(f"       D5: {str(r['D5_Datasets_Utilizados'])[:80]}")
            print(f"       D6: {str(r['D6_Metricas_Rendimiento'])[:80]}")


if __name__ == "__main__":
    main()
