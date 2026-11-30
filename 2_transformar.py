import logging
import os
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
from banco import conectar, executar, inserir_em_lote

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

NOME_BANCO = getattr(
    config,
    "DB_NAME",
    config.POSTGRES_CONFIG.get("dbname", "transparencia"),
)


def limpar_texto(valor) -> str | None:
    
    if valor is None or pd.isna(valor):
        return None
    texto = str(valor).strip()
    return texto if texto != "" else None


def converter_decimal(valor, casas_decimais: int = 2, permitir_negativo: bool = False) -> Decimal:
    
    texto = limpar_texto(valor)
    if not texto:
        return Decimal("0." + "0" * casas_decimais)

    texto_limpo = texto.replace("R$", "").replace(" ", "")
    if "," in texto_limpo and "." in texto_limpo:
        texto_limpo = texto_limpo.replace(".", "").replace(",", ".")
    elif "," in texto_limpo:
        texto_limpo = texto_limpo.replace(",", ".")

    try:
        quantizador = Decimal("1." + "0" * casas_decimais) if casas_decimais > 0 else Decimal("1")
        numero = Decimal(texto_limpo).quantize(quantizador)
        if not permitir_negativo and numero < 0:
            return Decimal("0." + "0" * casas_decimais)
        return numero
    except (InvalidOperation, ValueError):
        return Decimal("0." + "0" * casas_decimais)


def converter_inteiro(valor, padrao: int | None = None) -> int | None:
    
    texto = limpar_texto(valor)
    if not texto:
        return padrao
    try:
        return int(float(texto.replace(",", ".")))
    except ValueError:
        return padrao


def converter_data(valor) -> date | None:
    
    texto = limpar_texto(valor)
    if not texto:
        return None

    formatos = ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d")
    for fmt in formatos:
        try:
            return datetime.strptime(texto[:10], fmt).date()
        except ValueError:
            continue

    parsed = pd.to_datetime(texto, dayfirst=True, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.date()


def transformar_viagens(conexao) -> set[str]:
    
    logger.info("Lendo raw_viagem...")
    df_raw = pd.read_sql(text("SELECT * FROM raw_viagem"), conexao)
    if df_raw.empty:
        logger.warning("Tabela raw_viagem está vazia.")
        return set()

    registros = []
    ids_vistos = set()

    for _, row in df_raw.iterrows():
        id_viagem = limpar_texto(row.get("identificador_processo_viagem"))
        if not id_viagem or id_viagem in ids_vistos:
            continue

        orgao_superior = limpar_texto(row.get("nome_orgao_superior"))
        if not orgao_superior:
            orgao_superior = "Órgão Não Informado"

        data_inicio = converter_data(row.get("periodo_data_inicio"))
        data_fim = converter_data(row.get("periodo_data_fim"))

        valor_diarias = converter_decimal(row.get("valor_diarias"), casas_decimais=2, permitir_negativo=False)
        valor_passagens = converter_decimal(row.get("valor_passagens"), casas_decimais=2, permitir_negativo=False)
        valor_devolucao = converter_decimal(row.get("valor_devolucao"), casas_decimais=2, permitir_negativo=False)
        valor_outros = converter_decimal(row.get("valor_outros_gastos"), casas_decimais=2, permitir_negativo=False)

        valor_total = (valor_diarias + valor_passagens + valor_outros).quantize(Decimal("0.01"))

        if data_inicio and data_fim and data_fim >= data_inicio:
            duracao_dias = (data_fim - data_inicio).days
        else:
            duracao_dias = None

        ids_vistos.add(id_viagem)
        registros.append(
            {
                "id_viagem": id_viagem[:20],
                "num_proposta": (limpar_texto(row.get("numero_proposta_pcdp")) or "")[:20] or None,
                "situacao": (limpar_texto(row.get("situacao")) or "")[:50] or None,
                "viagem_urgente": (limpar_texto(row.get("viagem_urgente")) or "")[:5] or None,
                "cod_orgao_superior": (limpar_texto(row.get("codigo_orgao_superior")) or "")[:20] or None,
                "nome_orgao_superior": orgao_superior[:255],
                "nome_viajante": (limpar_texto(row.get("nome")) or "")[:255] or None,
                "cargo": (limpar_texto(row.get("cargo")) or "")[:255] or None,
                "data_inicio": data_inicio,
                "data_fim": data_fim,
                "destinos": (limpar_texto(row.get("destinos")) or "")[:4000] or None,
                "motivo": (limpar_texto(row.get("motivo")) or "")[:4000] or None,
                "valor_diarias": valor_diarias,
                "valor_passagens": valor_passagens,
                "valor_devolucao": valor_devolucao,
                "valor_outros_gastos": valor_outros,
                "valor_total": valor_total,
                "duracao_dias": duracao_dias,
            }
        )

    df_silver = pd.DataFrame(registros)
    if not df_silver.empty:
        inserir_em_lote(conexao, "silver_viagem", df_silver)
    logger.info("silver_viagem carregada com %d registros.", len(df_silver))
    return {r["id_viagem"] for r in registros}


def transformar_passagens(conexao, ids_validos: set[str]) -> None:
    
    logger.info("Lendo raw_passagem...")
    df_raw = pd.read_sql(text("SELECT * FROM raw_passagem"), conexao)
    if df_raw.empty or not ids_validos:
        return

    registros = []
    for _, row in df_raw.iterrows():
        id_viagem = limpar_texto(row.get("identificador_processo_viagem"))
        if not id_viagem:
            continue
        id_viagem = id_viagem[:20]
        if id_viagem not in ids_validos:
            continue

        registros.append(
            {
                "id_viagem": id_viagem,
                "meio_transporte": (limpar_texto(row.get("meio_transporte")) or "")[:50] or None,
                "pais_origem_ida": (limpar_texto(row.get("pais_origem_ida")) or "")[:60] or None,
                "uf_origem_ida": (limpar_texto(row.get("uf_origem_ida")) or "")[:40] or None,
                "cidade_origem_ida": (limpar_texto(row.get("cidade_origem_ida")) or "")[:80] or None,
                "pais_destino_ida": (limpar_texto(row.get("pais_destino_ida")) or "")[:60] or None,
                "uf_destino_ida": (limpar_texto(row.get("uf_destino_ida")) or "")[:40] or None,
                "cidade_destino_ida": (limpar_texto(row.get("cidade_destino_ida")) or "")[:80] or None,
                "valor_passagem": converter_decimal(row.get("valor_passagem"), casas_decimais=2, permitir_negativo=False),
                "taxa_servico": converter_decimal(row.get("taxa_servico"), casas_decimais=2, permitir_negativo=False),
                "data_emissao": converter_data(row.get("data_emissao_compra")),
            }
        )

    df_silver = pd.DataFrame(registros)
    if not df_silver.empty:
        inserir_em_lote(conexao, "silver_passagem", df_silver)
    logger.info("silver_passagem carregada com %d registros.", len(df_silver))


def transformar_pagamentos(conexao, ids_validos: set[str]) -> None:
    
    logger.info("Lendo raw_pagamento...")
    df_raw = pd.read_sql(text("SELECT * FROM raw_pagamento"), conexao)
    if df_raw.empty or not ids_validos:
        return

    registros = []
    for _, row in df_raw.iterrows():
        id_viagem = limpar_texto(row.get("identificador_processo_viagem"))
        if not id_viagem:
            continue
        id_viagem = id_viagem[:20]
        if id_viagem not in ids_validos:
            continue

        tipo_pag = limpar_texto(row.get("tipo_pagamento")) or "Não Informado"

        registros.append(
            {
                "id_viagem": id_viagem,
                "num_proposta": (limpar_texto(row.get("numero_proposta_pcdp")) or "")[:20] or None,
                "nome_orgao_pagador": (limpar_texto(row.get("nome_orgao_pagador")) or "")[:255] or None,
                "nome_ug_pagadora": (limpar_texto(row.get("nome_unidade_gestora_pagadora")) or "")[:255] or None,
                "tipo_pagamento": tipo_pag[:50],
                "valor": converter_decimal(row.get("valor"), casas_decimais=2, permitir_negativo=False),
            }
        )

    df_silver = pd.DataFrame(registros)
    if not df_silver.empty:
        inserir_em_lote(conexao, "silver_pagamento", df_silver)
    logger.info("silver_pagamento carregada com %d registros.", len(df_silver))


def transformar_trechos(conexao, ids_validos: set[str]) -> None:
    
    logger.info("Lendo raw_trecho...")
    df_raw = pd.read_sql(text("SELECT * FROM raw_trecho"), conexao)
    if df_raw.empty or not ids_validos:
        return

    registros = []
    chaves_vistas = set()

    for _, row in df_raw.iterrows():
        id_viagem = limpar_texto(row.get("identificador_processo_viagem"))
        if not id_viagem:
            continue
        id_viagem = id_viagem[:20]
        if id_viagem not in ids_validos:
            continue

        seq = converter_inteiro(row.get("sequencia_trecho"), padrao=None)
        chave_unica = (id_viagem, seq)
        if chave_unica in chaves_vistas:
            continue
        chaves_vistas.add(chave_unica)

        registros.append(
            {
                "id_viagem": id_viagem,
                "sequencia_trecho": seq,
                "origem_data": converter_data(row.get("origem_data")),
                "origem_uf": (limpar_texto(row.get("origem_uf")) or "")[:40] or None,
                "origem_cidade": (limpar_texto(row.get("origem_cidade")) or "")[:80] or None,
                "destino_data": converter_data(row.get("destino_data")),
                "destino_uf": (limpar_texto(row.get("destino_uf")) or "")[:40] or None,
                "destino_cidade": (limpar_texto(row.get("destino_cidade")) or "")[:80] or None,
                "meio_transporte": (limpar_texto(row.get("meio_transporte")) or "")[:50] or None,
                "numero_diarias": converter_decimal(row.get("numero_diarias"), casas_decimais=2, permitir_negativo=False),
            }
        )

    df_silver = pd.DataFrame(registros)
    if not df_silver.empty:
        inserir_em_lote(conexao, "silver_trecho", df_silver)
    logger.info("silver_trecho carregada com %d registros.", len(df_silver))


def executar_transformacao() -> None:
    print("=" * 60)
    print("FASE 2: TRANSFORMAR DADOS DA RAW PARA A CAMADA SILVER")
    print("=" * 60 + "\n")

    conexao = conectar(NOME_BANCO)
    if conexao is None:
        print(f"❌ Não foi possível conectar ao banco '{NOME_BANCO}'")
        raise SystemExit(1)

    try:
        logger.info("Limpando tabelas Silver na ordem das chaves estrangeiras...")
        executar(conexao, "DELETE FROM silver_pagamento", commit=False)
        executar(conexao, "DELETE FROM silver_trecho", commit=False)
        executar(conexao, "DELETE FROM silver_passagem", commit=False)
        executar(conexao, "DELETE FROM silver_viagem", commit=False)

        ids_validos = transformar_viagens(conexao)
        transformar_passagens(conexao, ids_validos)
        transformar_pagamentos(conexao, ids_validos)
        transformar_trechos(conexao, ids_validos)

        conexao.commit()
        print("\n✅ Fase 2 (Transformação para Silver) concluída com sucesso!")
        print("=" * 60)
    except SQLAlchemyError as exc:
        logger.exception("Erro SQLAlchemy na transformação Silver: %s", exc)
        conexao.rollback()
        raise SystemExit(1)
    except Exception as exc:
        logger.exception("Erro inesperado na transformação Silver: %s", exc)
        conexao.rollback()
        raise SystemExit(1)
    finally:
        conexao.close()


if __name__ == "__main__":
    executar_transformacao()