# Carpeta `dataset/`

Contiene los datos de entrada del SMS (exportaciones de bases de datos) y los archivos generados por el pipeline.

## Carpetas de entrada (exportaciones .ris / CSV)

Coloca aquí las exportaciones de cada fuente. Los scripts buscan archivos `.ris` en cualquier subcarpeta.

| Carpeta        | Contenido típico                          |
|----------------|--------------------------------------------|
| `IEEE Xplore/` | Archivos .ris o .csv exportados de IEEE Xplore |
| `ScienceDirect/` | Archivos .ris de ScienceDirect          |
| `lensOrg/`     | Export .ris de Lens.org                   |
| `springerLink/`| Export de Springer (CSV o .ris)            |

El **screener** (`src/screener.py`) recorre todas las subcarpetas y carga todos los `.ris` que encuentre.

## Archivos generados por el pipeline

| Archivo | Generado por | Descripción |
|---------|--------------|-------------|
| `papers_screened.csv` | `src/screener.py` | Todas las referencias con decisión IA: INCLUDE, MAYBE, EXCLUDE, motivo y metadatos. |
| `papers_screened.ris` | `src/screener.py` | Solo registros INCLUDE y MAYBE; se puede importar en Rayyan u otra herramienta. |
| `papers_included_only.ris` | `export_included_ris.py` | Solo INCLUDE, sin notas de IA; entrada para la Fase 2. |
| `papers_final_decision.csv` | `apply_final_decision.py` (opcional) | Decisión final Incluir/Excluir y motivo (para reporte PRISMA). |
| `matriz_extraccion_Fase2.csv` | `src/extrator.py` | Matriz con D1–D4 (título, año, representación, algoritmo, resumen, URL/DOI). |
| `matriz_extraccion_Final.csv` | `src/pdf_data_extractor.py` | Matriz completa D1–D8 (incluye datasets, métricas, ventajas, limitaciones desde PDF). |
| `pdfs_descargados/` | `src/download_pdfs.py` o `src/renombrar_pdfs.py` | PDFs; nombre: `índice_Título_del_paper.pdf`. |

## Índice en nombres de PDF

Los PDFs se nombran `N_Titulo.pdf` donde **N** es el **índice de fila** (0-based) del CSV `matriz_extraccion_Fase2.csv`. Así `src/pdf_data_extractor.py` sabe qué fila del CSV corresponde a cada PDF.

- **`src/download_pdfs.py`** ya guarda con ese formato.
- Si los PDFs se descargan o copian con nombres arbitrarios, ejecutá **`src/renombrar_pdfs.py`** desde la raíz del proyecto: hace fuzzy matching entre el nombre del archivo y la columna `D1_Titulo` del CSV y renombra a `N_título.pdf`. Requiere `thefuzz` (incluido en `requirements.txt`).

## Codificación

Los CSV se guardan con **UTF-8 con BOM** (`utf-8-sig`) para correcta visualización en Excel y compatibilidad con caracteres especiales.
