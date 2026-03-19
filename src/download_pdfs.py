import sys
import pandas as pd
import requests
import os
import time
from pathlib import Path
from tqdm import tqdm

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
os.chdir(_ROOT)

INPUT_CSV = "dataset/matriz_extraccion_Fase2.csv"
PDF_DIR = "dataset/pdfs_descargados"
EMAIL = "lucascandiasolis@gmail.com"

if not os.path.exists(PDF_DIR):
    os.makedirs(PDF_DIR)

def get_doi_from_url(url_or_doi):
    """Limpia la columna para extraer solo el DOI limpio."""
    if pd.isna(url_or_doi) or not url_or_doi:
        return None
    url_or_doi = str(url_or_doi).strip()
    if url_or_doi == "nan":
        return None
    if "doi.org/" in url_or_doi:
        doi = url_or_doi.split("doi.org/")[1]
    elif url_or_doi.startswith("10."):
        doi = url_or_doi
    else:
        return None
    return doi.split("?")[0].rstrip("/")  # quitar query params y trailing slash

def download_pdf(doi, titulo, index):
    """Consulta Unpaywall y descarga el PDF si está disponible"""
    url_api = f"https://api.unpaywall.org/v2/{doi}?email={EMAIL}"
    
    try:
        response = requests.get(url_api, timeout=10)
        if response.status_code == 200:
            data = response.json()
            # Verificar si es Open Access y tiene link de PDF
            if data.get('is_oa') and data.get('best_oa_location'):
                pdf_url = data['best_oa_location'].get('url_for_pdf')
                
                if pdf_url:
                    # Descargar el archivo
                    pdf_response = requests.get(pdf_url, timeout=15)
                    if pdf_response.headers.get('content-type') == 'application/pdf' or pdf_response.content.startswith(b'%PDF'):
                        # Guardar con un nombre limpio: "12_Titulo_del_paper.pdf"
                        clean_title = "".join([c for c in titulo if c.isalpha() or c.isdigit() or c==' ']).rstrip()
                        filename = f"{index}_{clean_title[:50]}.pdf"
                        filepath = os.path.join(PDF_DIR, filename)
                        
                        with open(filepath, 'wb') as f:
                            f.write(pdf_response.content)
                        return True
    except Exception as e:
        pass

def main():
    df = pd.read_csv(INPUT_CSV, encoding="utf-8-sig")
    print(f"Buscando PDFs Open Access para {len(df)} papers...")
    
    descargados = 0
    
    for index, row in tqdm(df.iterrows(), total=df.shape[0]):
        doi = get_doi_from_url(row['URL_o_DOI'])
        titulo = row['D1_Titulo']
        
        if doi:
            exito = download_pdf(doi, titulo, index)
            if exito:
                descargados += 1
        
        # Respetar el límite de la API (100.000 requests/día, max 1 por segundo recomendado)
        time.sleep(1)
        
    print(f"\n¡Proceso terminado! Se descargaron {descargados} PDFs en la carpeta '{PDF_DIR}'")

if __name__ == "__main__":
    main()