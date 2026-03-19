# SMS: Técnicas de Similitud de Código Fuente

Pipeline de **Mapeo Sistemático de Literatura (SMS)** para el tema *Code Similarity / Clone Detection*. Incluye screening asistido por IA (OpenAI), extracción de datos desde abstracts y PDFs, descarga de artículos en acceso abierto, y generación de tablas LaTeX para la tesis.

---

## Requisitos

- **Python 3.10+**
- **Clave API de OpenAI** (modelo `gpt-4o-mini` para screening y extracción)

---

## Instalación

```bash
git clone git@github.com:lucascandia/tesis_code_similarity_SMS.git
cd tesis_code_similarity_SMS

python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

Configurar la API key (el archivo `.env` no se sube al repositorio):

```bash
echo "OPENAI_API_KEY=sk-tu-clave-aqui" > .env
```

---

## Estructura del proyecto

```
tesis_code_similarity_SMS/
├── README.md
├── requirements.txt
├── .gitignore
├── .env                         # Crear localmente (OPENAI_API_KEY); no se versiona
│
├── prompts/                     # Criterios y textos para la IA (screening y extracción)
│   ├── __init__.py
│   ├── criteria.py             # IC/EC y SYSTEM_PROMPT (Fase 1)
│   └── extraction.py           # EXTRACTION_PROMPT_ABSTRACT, EXTRACTION_PROMPT_PDF (Fase 2)
│
├── src/                         # Scripts del pipeline (ejecutar desde la raíz)
│   ├── screener.py              # Fase 1: Screening por título y abstract
│   ├── export_included_ris.py   # Filtra solo INCLUDE → .ris para Fase 2
│   ├── extrator.py              # Fase 2a: Extracción D3/D4 desde abstract
│   ├── download_pdfs.py         # Descarga PDFs vía Unpaywall
│   ├── renombrar_pdfs.py        # Renombra PDFs manuales al formato índice_título.pdf
│   ├── pdf_data_extractor.py   # Fase 2b: Extracción D5–D8 desde PDF
│   ├── generar_latex.py         # Genera tabla_resultados.tex desde matriz Final
│   ├── apply_final_decision.py  # Opcional: decisión final INCLUDE/EXCLUDE para PRISMA
│   └── check_abstracts_sources.py  # Opcional: análisis de MAYBE por falta de abstract
│
├── tabla_resultados.tex         # Tabla LaTeX generada (D1–D6) para la tesis
│
├── dataset/
│   ├── README.md
│   ├── IEEE Xplore/             # Exportaciones .ris (colocar aquí)
│   ├── ScienceDirect/
│   ├── lensOrg/
│   ├── springerLink/
│   ├── papers_screened.csv      # Salida Fase 1
│   ├── papers_screened.ris
│   ├── papers_included_only.ris  # Entrada Fase 2a
│   ├── papers_final_decision.csv
│   ├── matriz_extraccion_Fase2.csv   # Salida Fase 2a (D1–D4)
│   ├── matriz_extraccion_Final.csv  # Salida Fase 2b (D1–D8)
│   └── pdfs_descargados/        # PDFs: nombre índice_título.pdf
│
└── docs/
    └── RECOMENDACION_DESCARTE.md
```

---

## Cómo replicar los resultados

Seguí estos pasos en orden. Todos los comandos se ejecutan desde la **raíz del proyecto** con el entorno virtual activado (`source venv/bin/activate`).

### Opción A: Reproducir a partir de los CSV incluidos en el repo

Si el repositorio ya trae `dataset/matriz_extraccion_Fase2.csv` y `dataset/matriz_extraccion_Final.csv`:

1. **Instalación** (una sola vez):
   ```bash
   pip install -r requirements.txt
   echo "OPENAI_API_KEY=tu-clave" > .env
   ```

2. **PDFs**: Los PDFs no se versionan por tamaño. Podés:
   - Descargarlos con el script:
     ```bash
     python src/download_pdfs.py
     ```
   - O colocar PDFs manuales en `dataset/pdfs_descargados/` y normalizar nombres:
     ```bash
     pip install 'thefuzz[speedup]'   # si no está en requirements
     python src/renombrar_pdfs.py
     ```
     El script compara el nombre de cada PDF con la columna `D1_Titulo` del CSV y renombra a `N_título.pdf` (N = índice de fila).

3. **Extracción desde PDFs** (actualiza D5–D8 en `matriz_extraccion_Final.csv`):
   ```bash
   python src/pdf_data_extractor.py
   ```
   Para forzar reproceso de todas las filas con PDF:
   ```bash
   python src/pdf_data_extractor.py --reprocess-all-pdfs
   ```

4. **Tabla LaTeX** para la tesis:
   ```bash
   python src/generar_latex.py
   ```
   Se genera `tabla_resultados.tex`. En tu documento LaTeX necesitás `\usepackage{longtable,booktabs}` y luego `\input{tabla_resultados.tex}` (o copiar el contenido).

### Opción B: Pipeline desde cero (con archivos .ris)

Si partís de exportaciones .ris de bases de datos (IEEE, ScienceDirect, Lens, Springer, etc.):

1. Colocá los `.ris` en subcarpetas de `dataset/` (por ejemplo `dataset/IEEE Xplore/`, `dataset/ScienceDirect/`).

2. Ejecutá en orden:
   ```bash
   python src/screener.py              # → papers_screened.csv, papers_screened.ris
   python src/export_included_ris.py   # → papers_included_only.ris
   python src/extrator.py              # → matriz_extraccion_Fase2.csv
   python src/download_pdfs.py         # → PDFs en pdfs_descargados/
   python src/pdf_data_extractor.py    # → matriz_extraccion_Final.csv
   python src/generar_latex.py         # → tabla_resultados.tex
   ```

3. Si agregaste PDFs a mano con nombres arbitrarios, antes del extractor ejecutá:
   ```bash
   python src/renombrar_pdfs.py
   ```

---

## Flujo de trabajo (referencia rápida)

| Paso | Script | Entrada | Salida |
|------|--------|---------|--------|
| 1 | `src/screener.py` | `dataset/**/*.ris` | `papers_screened.csv`, `papers_screened.ris` |
| 2 | `src/export_included_ris.py` | `papers_screened.ris` | `papers_included_only.ris` |
| 3 | `src/extrator.py` | `papers_included_only.ris` | `matriz_extraccion_Fase2.csv` |
| 4 | `src/download_pdfs.py` | `matriz_extraccion_Fase2.csv` | PDFs en `pdfs_descargados/` |
| 5 | `src/renombrar_pdfs.py` | PDFs sin prefijo numérico + CSV Fase2 | PDFs renombrados `N_título.pdf` |
| 6 | `src/pdf_data_extractor.py` | Fase2 + PDFs | `matriz_extraccion_Final.csv` |
| 7 | `src/generar_latex.py` | `matriz_extraccion_Final.csv` | `tabla_resultados.tex` |

Todos los scripts que generan CSV permiten **reanudar**: leen el archivo de salida y omiten filas ya procesadas. En `pdf_data_extractor.py` podés forzar reproceso con:

- `--reprocess-indices 41,73,10` (solo esas filas)
- `--reprocess-all-pdfs` (todas las filas que tengan PDF)

---

## Descripción de los scripts

- **`prompts/`**: Criterios de inclusión/exclusión (IC/EC) y texto del sistema para el screening; usado por `screener.py`. Todo lo que se envía a la IA para decisiones está aquí.
- **`src/screener.py`**: Lee todos los `.ris` en `dataset/`, deduplica por DOI/(título,año), envía título+abstract a OpenAI y obtiene INCLUDE / MAYBE / EXCLUDE. Criterios en `prompts/criteria.py`.
- **`src/export_included_ris.py`**: Deja solo registros INCLUDE en un .ris limpio (sin metadatos de IA) para la Fase 2.
- **`src/extrator.py`**: Extrae D3 (representación: texto, árbol, grafo…), D4 (algoritmo/modelo) y resumen desde el abstract vía OpenAI.
- **`src/download_pdfs.py`**: Usa Unpaywall y el DOI de cada fila para descargar PDFs en acceso abierto; los guarda como `índice_Título.pdf`.
- **`src/renombrar_pdfs.py`**: Para PDFs con nombres arbitrarios, hace fuzzy matching con `D1_Titulo` del CSV y renombra a `N_título.pdf`. Requiere `thefuzz` (`pip install thefuzz[speedup]`).
- **`src/pdf_data_extractor.py`**: Para cada fila con PDF, extrae texto de la segunda mitad del documento y pide a OpenAI D5 (datasets), D6 (métricas), D7 (ventajas), D8 (limitaciones). Actualiza `matriz_extraccion_Final.csv`.
- **`src/generar_latex.py`**: Filtra filas con extracción válida (D5 distinto de "PDF no disponible" / errores) y genera una `longtable` con Referencia, Año, D3, D4 y D6.

---

## Dependencias

En `requirements.txt`:

- `pandas`, `openai`, `python-dotenv`, `tqdm`, `rispy`, `requests`, `pymupdf`
- `thefuzz[speedup]` (opcional; recomendado para `renombrar_pdfs.py`)

---

## Scripts opcionales

- **`apply_final_decision.py`**: Genera `papers_final_decision.csv` con decisión final (Incluir/Excluir) y motivo para el diagrama PRISMA.
- **`check_abstracts_sources.py`**: Indica en qué archivos .ris faltan abstracts para los papers MAYBE.

---

## Documentación adicional

- **`dataset/README.md`**: Descripción de carpetas y archivos generados en `dataset/`.
- **`docs/RECOMENDACION_DESCARTE.md`**: Criterio para tratar MAYBE como excluidos y reporte tipo PRISMA.

---

## Uso académico

Proyecto de uso académico (tesis). Si lo publicás, considerá añadir una licencia (p. ej. MIT o CC-BY) para reutilización explícita.
