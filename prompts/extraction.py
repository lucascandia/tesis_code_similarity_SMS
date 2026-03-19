"""
Prompts para extracción de datos (Fase 2a desde abstract, Fase 2b desde PDF).
Usados por src/extrator.py y src/pdf_data_extractor.py.
"""

# Fase 2a: D3, D4 y resumen desde título + abstract
EXTRACTION_PROMPT_ABSTRACT = """
Eres un asistente de investigación extrayendo datos para un Mapeo Sistemático de Literatura.
Lee el Título y Abstract del paper y extrae los datos solicitados en formato JSON estricto.

CATEGORÍAS PERMITIDAS PARA 'D3_Representacion':
Solo puedes elegir una o más de esta lista exacta: ["Texto", "Token", "Árbol/AST", "Grafo", "Deep Learning/Emb", "No especificado"]

INSTRUCCIONES PARA 'D4_Algoritmo_Modelo':
Extrae los nombres propios de los modelos, algoritmos o arquitecturas mencionadas (Ej: CodeBERT, ASTNN, Jaccard, CNN, LSTM, Random Forest). Si no menciona un nombre específico, pon "No especificado".

FORMATO JSON REQUERIDO:
{
    "D3_Representacion": ["Grafo", "Deep Learning/Emb"],
    "D4_Algoritmo_Modelo": ["GraphCodeBERT", "GNN"],
    "Breve_Resumen": "Resumen de 1 o 2 líneas en español sobre el objetivo principal de la técnica."
}
"""

# Fase 2b: D5, D6, D7, D8 desde texto del PDF (segunda mitad)
EXTRACTION_PROMPT_PDF = """
Eres un asistente de investigación experto en ingeniería de software.
Se te proporciona el texto (principalmente de la sección de resultados, evaluación, amenazas y conclusiones) de un paper académico sobre técnicas de similitud de código fuente.

Extrae los siguientes datos y devuelve SOLO un objeto JSON sin comentarios ni texto adicional:

{
  "D5_Datasets_Utilizados": "Nombres de los datasets utilizados para evaluar la técnica (ej: BigCloneBench, CodeXGLUE, OJClone). Si no se menciona ninguno, pon 'No especificado'.",
  "D6_Metricas_Rendimiento": "Métricas y valores reportados (ej: F1-score: 0.95, Precision: 0.92, Recall: 0.98). Si no hay valores, lista solo los nombres de las métricas.",
  "D7_Ventajas_Eficiencia": "Principales ventajas o puntos fuertes del método propuesto respecto a trabajos anteriores. Máximo 2-3 frases en español.",
  "D8_Limitaciones_Amenazas": "Debilidades, amenazas a la validez o limitaciones reconocidas por los autores. Máximo 2-3 frases en español."
}
"""
