#!/usr/bin/env python3
"""
Aplica la regla de descarte recomendada para el SMS:
- INCLUDE  -> Incluir (pasan a siguiente fase)
- EXCLUDE  -> Excluir (motivo ya en AI_Reason)
- MAYBE    -> Excluir por "Abstract no disponible"

Genera:
- dataset/papers_final_decision.csv (misma tabla + Decision_final, Motivo_final)
- Resumen en consola (números tipo PRISMA)
"""
import os
import sys
from pathlib import Path
import pandas as pd

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
os.chdir(_ROOT)

CSV_IN = "dataset/papers_screened.csv"
CSV_OUT = "dataset/papers_final_decision.csv"


def main():
    df = pd.read_csv(CSV_IN)

    def decision_final(row):
        if row["AI_Decision"] == "INCLUDE":
            return "Incluir"
        if row["AI_Decision"] == "EXCLUDE":
            return "Excluir"
        # MAYBE
        return "Excluir"

    def motivo_final(row):
        if row["AI_Decision"] == "INCLUDE":
            return "Pasa criterios IC1, IC2, IC3"
        if row["AI_Decision"] == "EXCLUDE":
            return row["AI_Reason"]
        # MAYBE
        return "Abstract no disponible; no se pudieron aplicar criterios"

    df["Decision_final"] = df.apply(decision_final, axis=1)
    df["Motivo_final"] = df.apply(motivo_final, axis=1)

    df.to_csv(CSV_OUT, index=False)
    print(f"Guardado: {CSV_OUT}")
    print()

    # Números tipo PRISMA
    n_include = (df["Decision_final"] == "Incluir").sum()
    n_exclude = (df["Decision_final"] == "Excluir").sum()
    n_exclude_con_motivo = (df["AI_Decision"] == "EXCLUDE").sum()
    n_exclude_sin_abstract = (df["AI_Decision"] == "MAYBE").sum()

    print("=" * 60)
    print("RESUMEN PARA EL INFORME / TESIS (screening título y abstract)")
    print("=" * 60)
    print(f"Referencias únicas tras deduplicación:     {len(df)}")
    print()
    print(f"Incluidos (siguen a siguiente fase):       {n_include}")
    print(f"Excluidos (total):                         {n_exclude}")
    print(f"  - Con motivo (EC1, EC2, REGLA 1, IC2, EC3): {n_exclude_con_motivo}")
    print(f"  - Abstract no disponible:                   {n_exclude_sin_abstract}")
    print()
    print("Tabla de motivos de exclusión (para copiar en tesis):")
    print("-" * 60)
    excl = df[df["Decision_final"] == "Excluir"]
    # Agrupar por motivo (resumir iguales)
    motivo_counts = excl["Motivo_final"].value_counts()
    for mot, cnt in motivo_counts.items():
        short = (mot[:55] + "…") if len(mot) > 55 else mot
        print(f"  {cnt:>4}  {short}")
    print("-" * 60)
    print()
    print("Tabla agregada por criterio (para tesis - solo los 472 con motivo):")
    print("-" * 60)
    excl_con_motivo = df[df["AI_Decision"] == "EXCLUDE"]
    ex_cat = excl_con_motivo["AI_Reason"].str.extract(r"^Excluido por ([^:]+)", expand=False)
    for crit, cnt in ex_cat.value_counts().items():
        print(f"  {cnt:>4}  {crit}")
    print("-" * 60)
    print()
    print("Conjunto final para lectura de texto completo (o fase siguiente):", n_include, "referencias.")


if __name__ == "__main__":
    main()
