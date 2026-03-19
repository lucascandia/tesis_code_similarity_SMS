# Recomendación: criterio de descarte para el SMS (tesis)

## Situación actual

| Decisión IA | Cantidad | Origen principal |
|-------------|----------|------------------|
| **INCLUDE** | 134 | Evaluados con abstract; cumplen IC1, IC2, IC3 |
| **EXCLUDE** | 472 | Evaluados con abstract; incumplen por EC1, EC2, REGLA ESPECIAL 1, IC2, EC3 |
| **MAYBE**   | 838 | Sin abstract en el RIS (834 de Lens, 4 de ScienceDirect) |

Los MAYBE no fueron evaluados por la IA porque el abstract no estaba disponible en los archivos RIS (no es un error de extracción).

---

## Regla recomendada para un buen descarte (defendible en tesis)

### 1. INCLUDE (134) → **Incluir**

- Son los únicos que pasaron los criterios con **abstract revisado**.
- Siguen a fase de lectura de texto completo (o extracción de datos, según tu diseño).
- No hace falta descartar ninguno por decisión automática; la revisión manual posterior puede excluir algunos.

### 2. EXCLUDE (472) → **Excluir**

- Tienen **motivo documentado** (EC1, EC2, REGLA ESPECIAL 1, IC2, EC3).
- Usa en la tesis la tabla de "Motivos de exclusión en screening por título y abstract" (como abajo).

### 3. MAYBE (838) → **Excluir con motivo explícito**

Recomendación: tratarlos como **excluidos en la etapa de screening**, con el motivo:

- **"Excluidos por información insuficiente: abstract no disponible (no se pudo aplicar los criterios de inclusión/exclusión)."**

Ventajas:

- Es **reproducible**: misma regla para todos los que no tienen abstract.
- Es **honesto**: no inventas una evaluación que no tuviste.
- Es **estándar en revisiones sistemáticas**: en PRISMA es habitual "excluded – abstract not available" o "could not be assessed".
- Los 834 de Lens son en su mayoría **patentes** (TY - PAT). Tu IC3 pide "artículo científico (Paper)", así que las patentes no calificarían como papers; excluirlas por "abstract no disponible" (o, si documentas el tipo, por "patente / no artículo científico") es coherente.

Con esto evitas tener "MAYBE" en el flujo final: todo queda en **Incluidos** vs **Excluidos (con motivo)**.

---

## Cómo reportarlo en la tesis (tipo PRISMA)

Puedes describir el flujo así:

1. **Identificación**: X referencias desde las bases (IEEE, ScienceDirect, Lens, etc.).
2. **Deduplicación**: 1444 referencias únicas.
3. **Screening por título y abstract** (asistido por IA según criterios predefinidos):
   - **Incluidos**: 134 (pasan IC1, IC2, IC3 y no caen en criterios de exclusión).
   - **Excluidos con motivo** (con abstract evaluado): 472  
     (detalle: EC1, EC2, REGLA ESPECIAL 1, IC2, EC3).
   - **Excluidos por información insuficiente**: 838 (abstract no disponible; no se aplicaron criterios).
4. **Para lectura de texto completo**: 134 referencias.

En el diagrama PRISMA, los 838 aparecen como una rama "Excluidos – abstract no disponible (838)".

---

## Tabla sugerida para la tesis (motivos de exclusión en screening)

| Motivo | Cantidad | Descripción breve |
|--------|----------|--------------------|
| EC1 | 319 | Binarios/ejecutables/malware sin código fuente de alto nivel |
| EC2 | 89 | Solo texto natural (documentación/requerimientos), sin código |
| REGLA ESPECIAL 1 | 51 | Program repair/translation/generation; similitud solo como métrica |
| IC2 | 12 | Fuera del rango de años (2015–actualidad) |
| EC3 | 1 | Grey literature / poster / short paper |
| **Abstract no disponible** | **838** | No se pudo aplicar criterios (información insuficiente) |
| **Total excluidos** | **1310** | 472 + 838 |

---

## Resumen de la recomendación

- **Incluir**: solo los **134** con decisión INCLUDE.
- **Descartar**:
  - **472** con motivo EC1/EC2/REGLA ESPECIAL 1/IC2/EC3.
  - **838** con motivo "abstract no disponible – no evaluable".
- **Conjunto para siguiente fase**: **134** referencias.

Así el descarte es claro, consistente y fácil de defender ante un tribunal o revisor.
