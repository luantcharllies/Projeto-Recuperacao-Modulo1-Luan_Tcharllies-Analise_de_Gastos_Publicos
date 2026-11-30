from pathlib import Path
import sys

from openpyxl.utils import get_column_letter
import pandas as pd
from sqlalchemy import create_engine, text

BASE_DIR = Path.cwd()
if not (BASE_DIR / "config.py").exists() and (BASE_DIR.parent / "config.py").exists():
  BASE_DIR = BASE_DIR.parent
sys.path.insert(0, str(BASE_DIR))

import config


def get_db_engine():
  db_name = getattr(
      config,
      "DB_NAME",
      config.POSTGRES_CONFIG.get("dbname", "transparencia"),
  )
  pg_cfg = config.POSTGRES_CONFIG
  return create_engine(
      f"postgresql+psycopg2://{pg_cfg['user']}:{pg_cfg['password']}"
      f"@{pg_cfg['host']}:{pg_cfg['port']}/{db_name}"
  )


SQL_QUERIES = {
    "gold_consolidado_orgao": """
        SELECT *
        FROM gold_consolidado_orgao
        ORDER BY valor_total_viagens DESC;
    """,
    "q3_viagem_lider": """
        SELECT
            id_viagem,
            nome_orgao_superior,
            destinos,
            valor_diarias,
            valor_passagens,
            valor_total
        FROM silver_viagem
        ORDER BY valor_diarias DESC
        LIMIT 1;
    """,
    "q4_tipo_pagamento": """
        SELECT
            tipo_pagamento,
            SUM(valor) AS volume_total,
            ROUND(
                (SUM(valor) * 100.0) / NULLIF(SUM(SUM(valor)) OVER (), 0),
                2
            ) AS participacao_percentual
        FROM silver_pagamento
        GROUP BY tipo_pagamento
        ORDER BY volume_total DESC;
    """,
    "q5_meio_transporte": """
        SELECT
            COALESCE(t.meio_transporte, p.meio_transporte, 'Não Informado') AS meio_transporte,
            SUM(p.valor_passagem + p.taxa_servico) AS gasto_total_passagens,
            AVG(p.valor_passagem + p.taxa_servico) AS custo_medio_passagem,
            COUNT(t.id_trecho) AS qtd_trechos,
            CASE
                WHEN COUNT(t.id_trecho) > 0 THEN SUM(p.valor_passagem + p.taxa_servico) / COUNT(t.id_trecho)
                ELSE NULL
            END AS custo_medio_por_trecho
        FROM silver_passagem p
        LEFT JOIN silver_trecho t ON t.id_viagem = p.id_viagem
        GROUP BY COALESCE(t.meio_transporte, p.meio_transporte, 'Não Informado')
        ORDER BY gasto_total_passagens DESC;
    """,
    "q6_urgencia": """
        SELECT
            COALESCE(NULLIF(TRIM(viagem_urgente), ''), 'Não Informado') AS status_urgencia,
            COUNT(*) AS qtd_viagens,
            AVG(valor_total) AS custo_medio,
            AVG(duracao_dias) AS duracao_media_dias
        FROM silver_viagem
        GROUP BY COALESCE(NULLIF(TRIM(viagem_urgente), ''), 'Não Informado')
        ORDER BY status_urgencia;
    """,
   "q7_top5_devolucao": """
        SELECT
            nome_orgao_superior,
            SUM(valor_devolucao) AS total_devolvido,
            COUNT(*) FILTER (WHERE valor_devolucao > 0) AS viagens_com_devolucao
        FROM silver_viagem
        GROUP BY nome_orgao_superior
        ORDER BY SUM(valor_devolucao) DESC
        LIMIT 5;
    """,
}

COLUNAS_BRL = {
    "custo_medio_viagem",
    "valor_total_viagens",
    "total_diarias",
    "total_passagens",
    "total_devolucao",
    "total_pagamentos_registrados",
    "valor_diarias",
    "valor_passagens",
    "valor_total",
    "volume_total",
    "gasto_total_passagens",
    "custo_medio_passagem",
    "custo_medio_por_trecho",
    "custo_medio",
    "total_devolvido",
}


def main():
  engine = get_db_engine()

  dataframes = {}
  for nome_aba, sql in SQL_QUERIES.items():
    df = pd.read_sql(text(sql), engine)
    if not df.empty:
      dataframes[nome_aba] = df

  if not dataframes:
    print("Nenhum dado retornado pelas consultas.")
    return

  caminho_excel = BASE_DIR / "relatorio_gastos_publicos_gold.xlsx"
  with pd.ExcelWriter(caminho_excel, engine="openpyxl") as writer:
    for nome_aba, df in dataframes.items():
      df_export = df.copy()
      if "id_viagem" in df_export.columns:
        df_export["id_viagem"] = (
            df_export["id_viagem"].astype(str).str.lstrip("0").replace("", "0")
        )

      aba_nome = nome_aba[:31]
      df_export.to_excel(writer, sheet_name=aba_nome, index=False)
      ws = writer.sheets[aba_nome]

      ws.freeze_panes = "A2"
      ws.auto_filter.ref = ws.dimensions

      for col_idx, col_name in enumerate(df_export.columns, start=1):
        col_letter = get_column_letter(col_idx)
        if col_name in COLUNAS_BRL:
          for row_idx in range(2, len(df_export) + 2):
            cell = ws[f"{col_letter}{row_idx}"]
            if isinstance(cell.value, (int, float)) and pd.notna(cell.value):
              cell.number_format = "R$ #,##0.00"

        max_len = max(
            len(str(col_name)),
            *(len(str(v)) for v in df_export[col_name].head(50)),
        )
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 45)

  print(f"Arquivo gerado com sucesso em: {caminho_excel}")


if __name__ == "__main__":
  main()