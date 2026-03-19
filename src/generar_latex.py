"""
Genera `tabla_resultados.tex` (longtable) desde matriz_extraccion_Final.csv.
Incluye solo filas con extracción desde PDF (D5 válido).
"""
import os
from pathlib import Path

import pandas as pd

# Configuración (rutas relativas a la raíz del proyecto)
BASE = Path(__file__).resolve().parent.parent
INPUT_CSV = BASE / "dataset/matriz_extraccion_Final.csv"
OUTPUT_TEX = BASE / "tabla_resultados.tex"

EXCLUDE_D5 = frozenset(
    {"PDF no disponible", "Error al leer PDF", "Error", "", "nan"}
)

def clean_latex(text):
    """Escapa caracteres especiales que rompen la compilación en LaTeX."""
    if pd.isna(text) or text in ['PDF no disponible', 'Error al leer PDF', 'Error']:
        return "--"
    
    text = str(text)
    # Reemplazos críticos para LaTeX
    replacements = {
        '&': r'\&', 
        '%': r'\%', 
        '$': r'\$', 
        '#': r'\#', 
        '_': r'\_', 
        '{': r'\{', 
        '}': r'\}',
        '~': r'\textasciitilde{}', 
        '^': r'\textasciicircum{}'
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = text.replace("<", r"\textless{}").replace(">", r"\textgreater{}")
    # Recortar textos muy largos para que quepan en la tabla
    if len(text) > 80:
        text = text[:77] + "..."
    return text

def main():
    os.chdir(BASE)
    df = pd.read_csv(INPUT_CSV, encoding="utf-8-sig")

    d5 = df["D5_Datasets_Utilizados"].astype(str).str.strip()
    mask = df["D5_Datasets_Utilizados"].notna() & ~d5.isin(EXCLUDE_D5)
    df_validos = df[mask].copy()
    
    print(f"Generando tabla LaTeX para {len(df_validos)} papers...")

    # Iniciar el documento LaTeX (formato longtable para tablas de varias páginas)
    latex_code = [
        r"\begin{center}",
        r"\small",
        r"\begin{longtable}{ p{0.5cm} p{2.5cm} p{2cm} p{3cm} p{3.5cm} p{2.5cm} }",
        r"\caption{Resumen de Estudios Primarios Extraídos} \label{tab:extraccion} \\",
        r"\toprule",
        r"\textbf{\#} & \textbf{Referencia} & \textbf{Año} & \textbf{Representación (D3)} & \textbf{Algoritmo (D4)} & \textbf{Métricas (D6)} \\",
        r"\midrule",
        r"\endfirsthead",
        r"\multicolumn{6}{c}%",
        r"{{\bfseries \tablename\ \thetable{} -- Continuación de la página anterior}} \\",
        r"\toprule",
        r"\textbf{\#} & \textbf{Referencia} & \textbf{Año} & \textbf{Representación (D3)} & \textbf{Algoritmo (D4)} & \textbf{Métricas (D6)} \\",
        r"\midrule",
        r"\endhead",
        r"\midrule \multicolumn{6}{r}{{Continúa en la siguiente página...}} \\",
        r"\endfoot",
        r"\bottomrule",
        r"\endlastfoot"
    ]

    # Generar filas de la tabla
    for i, row in enumerate(df_validos.iterrows(), 1):
        _, r = row
        
        # Usaremos las primeras 3 palabras del título como identificador corto si no hay un formato de cita
        titulo_corto = " ".join(str(r['D1_Titulo']).split()[:3])
        ref = clean_latex(titulo_corto) + " et al."
        
        anio = clean_latex(r['D2_Ano'])
        rep = clean_latex(r['D3_Representacion'])
        algo = clean_latex(r['D4_Algoritmo_Modelo'])
        metricas = clean_latex(r['D6_Metricas_Rendimiento'])
        
        # Limpiar palabras innecesarias para ahorrar espacio
        metricas = metricas.replace("F1-score", "F1").replace("Precision", "Prec").replace("Recall", "Rec")
        
        fila = f"{i} & {ref} & {anio} & {rep} & {algo} & {metricas} \\\\"
        latex_code.append(fila)

    latex_code.append(r"\end{longtable}")
    latex_code.append(r"\end{center}")

    # Escribir el archivo
    with open(OUTPUT_TEX, "w", encoding="utf-8") as f:
        f.write("\n".join(latex_code))

    print(f"¡Éxito! Archivo: {OUTPUT_TEX}")
    print("  Requiere en el preámbulo: \\usepackage{longtable,booktabs}")

if __name__ == "__main__":
    main()