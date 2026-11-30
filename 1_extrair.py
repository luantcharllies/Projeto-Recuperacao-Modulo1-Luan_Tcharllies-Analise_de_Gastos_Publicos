import logging
import re
import unicodedata
import zipfile
from pathlib import Path

import pandas as pd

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


def normalizar_nome_coluna(nome: str) -> str:
    """Converte nomes de colunas do CSV para snake_case sem acentos."""
    sem_acento = unicodedata.normalize("NFKD", str(nome))
    sem_acento = "".join(ch for ch in sem_acento if not unicodedata.combining(ch))
    return re.sub(r"[^a-zA-Z0-9]+", "_", sem_acento.lower()).strip("_")


MAPEAMENTO_COLUNAS = {
    "raw_viagem": {
        "identificador_processo_viagem": [
            "identificador_do_processo_de_viagem",
            "identificador_processo_viagem",
            "id_viagem",
        ],
        "numero_proposta_pcdp": [
            "numero_da_proposta_pcdp",
            "numero_proposta_pcdp",
            "num_proposta",
        ],
        "situacao": ["situacao"],
        "viagem_urgente": ["viagem_urgente"],
        "justificativa_urgencia_viagem": [
            "justificativa_de_urgencia_da_viagem",
            "justificativa_urgencia_viagem",
        ],
        "codigo_orgao_superior": [
            "codigo_do_orgao_superior",
            "codigo_orgao_superior",
        ],
        "nome_orgao_superior": [
            "nome_do_orgao_superior",
            "nome_orgao_superior",
        ],
        "codigo_orgao_solicitante": [
            "codigo_do_orgao_solicitante",
            "codigo_orgao_solicitante",
        ],
        "nome_orgao_solicitante": [
            "nome_do_orgao_solicitante",
            "nome_orgao_solicitante",
        ],
        "cpf_viajante": ["cpf_viajante", "cpf"],
        "nome": ["nome", "nome_viajante"],
        "cargo": ["cargo"],
        "funcao": ["funcao"],
        "descricao_funcao": ["descricao_funcao", "descricao_da_funcao"],
        "periodo_data_inicio": [
            "periodo_data_de_inicio",
            "periodo_data_inicio",
            "data_inicio",
        ],
        "periodo_data_fim": [
            "periodo_data_de_fim",
            "periodo_data_fim",
            "data_fim",
        ],
        "destinos": ["destinos", "destino"],
        "motivo": ["motivo"],
        "valor_diarias": ["valor_diarias", "valor_de_diarias"],
        "valor_passagens": ["valor_passagens", "valor_de_passagens"],
        "valor_devolucao": ["valor_devolucao", "valor_de_devolucao"],
        "valor_outros_gastos": ["valor_outros_gastos", "outros_gastos"],
    },
    "raw_passagem": {
        "identificador_processo_viagem": [
            "identificador_do_processo_de_viagem",
            "identificador_processo_viagem",
            "id_viagem",
        ],
        "numero_proposta_pcdp": [
            "numero_da_proposta_pcdp",
            "numero_proposta_pcdp",
            "num_proposta",
        ],
        "meio_transporte": ["meio_de_transporte", "meio_transporte"],
        "pais_origem_ida": ["pais_origem_ida", "pais_de_origem_ida"],
        "uf_origem_ida": ["uf_origem_ida", "uf_de_origem_ida"],
        "cidade_origem_ida": ["cidade_origem_ida", "cidade_de_origem_ida"],
        "pais_destino_ida": ["pais_destino_ida", "pais_de_destino_ida"],
        "uf_destino_ida": ["uf_destino_ida", "uf_de_destino_ida"],
        "cidade_destino_ida": ["cidade_destino_ida", "cidade_de_destino_ida"],
        "pais_origem_volta": ["pais_origem_volta", "pais_de_origem_volta"],
        "uf_origem_volta": ["uf_origem_volta", "uf_de_origem_volta"],
        "cidade_origem_volta": ["cidade_origem_volta", "cidade_de_origem_volta"],
        "pais_destino_volta": ["pais_destino_volta", "pais_de_destino_volta"],
        "uf_destino_volta": ["uf_destino_volta", "uf_de_destino_volta"],
        "cidade_destino_volta": ["cidade_destino_volta", "cidade_de_destino_volta"],
        "valor_passagem": ["valor_passagem", "valor_da_passagem"],
        "taxa_servico": ["taxa_de_servico", "taxa_servico"],
        "data_emissao_compra": [
            "data_emissao_compra",
            "data_da_emissao_compra",
            "data_emissao",
        ],
        "hora_emissao_compra": [
            "hora_emissao_compra",
            "hora_da_emissao_compra",
            "hora_emissao",
        ],
    },
    "raw_pagamento": {
        "identificador_processo_viagem": [
            "identificador_do_processo_de_viagem",
            "identificador_processo_viagem",
            "id_viagem",
        ],
        "numero_proposta_pcdp": [
            "numero_da_proposta_pcdp",
            "numero_proposta_pcdp",
            "num_proposta",
        ],
        "codigo_orgao_superior": [
            "codigo_do_orgao_superior",
            "codigo_orgao_superior",
        ],
        "nome_orgao_superior": [
            "nome_do_orgao_superior",
            "nome_orgao_superior",
        ],
        "codigo_orgao_pagador": [
            "codigo_do_orgao_pagador",
            "codigo_orgao_pagador",
        ],
        "nome_orgao_pagador": [
            "nome_do_orgao_pagador",
            "nome_orgao_pagador",
        ],
        "codigo_unidade_gestora_pagadora": [
            "codigo_da_unidade_gestora_pagadora",
            "codigo_unidade_gestora_pagadora",
        ],
        "nome_unidade_gestora_pagadora": [
            "nome_da_unidade_gestora_pagadora",
            "nome_unidade_gestora_pagadora",
            "nome_ug_pagadora",
        ],
        "tipo_pagamento": ["tipo_de_pagamento", "tipo_pagamento"],
        "valor": ["valor"],
    },
    "raw_trecho": {
        "identificador_processo_viagem": [
            "identificador_do_processo_de_viagem",
            "identificador_processo_viagem",
            "id_viagem",
        ],
        "numero_proposta_pcdp": [
            "numero_da_proposta_pcdp",
            "numero_proposta_pcdp",
            "num_proposta",
        ],
        "sequencia_trecho": ["sequencia_do_trecho", "sequencia_trecho"],
        "origem_data": ["origem_data", "data_origem"],
        "origem_pais": ["origem_pais", "pais_origem"],
        "origem_uf": ["origem_uf", "uf_origem"],
        "origem_cidade": ["origem_cidade", "cidade_origem"],
        "destino_data": ["destino_data", "data_destino"],
        "destino_pais": ["destino_pais", "pais_destino"],
        "destino_uf": ["destino_uf", "uf_destino"],
        "destino_cidade": ["destino_cidade", "cidade_destino"],
        "meio_transporte": ["meio_de_transporte", "meio_transporte"],
        "numero_diarias": ["numero_de_diarias", "numero_diarias"],
        "missao": ["missao"],
    },
}

ARQUIVOS_PROJETO = {
    "2025_Viagem.csv": "raw_viagem",
    "2025_Pagamento.csv": "raw_pagamento",
    "2025_Passagem.csv": "raw_passagem",
    "2025_Trecho.csv": "raw_trecho",
}


def verificar_ou_extrair_dados() -> Path | None:
    """Localiza a pasta de dados e extrai o .zip se ele estiver lá."""
    data_dir = Path("Data") if Path("Data").exists() else Path("data")
    if not data_dir.exists():
        print("❌ Diretório Data/ ou data/ não encontrado.")
        return None

    zip_filename = getattr(config, "ZIP_FILENAME", "viagens_2025_6meses.zip")
    zip_path = data_dir / zip_filename

    if zip_path.exists():
        print(f"📦 Extraindo arquivos de: {zip_path}...")
        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            zip_ref.extractall(data_dir)
        print("✓ Descompressão concluída!\n")

    return data_dir


def localizar_csv(pasta_dados: Path, nome_csv: str) -> Path | None:
    """Localiza o CSV na pasta de dados ou em subpastas extraídas."""
    direto = pasta_dados / nome_csv
    if direto.exists():
        return direto

    encontrados = list(pasta_dados.rglob(nome_csv))
    return encontrados[0] if encontrados else None


def alinhar_chunk_raw(chunk: pd.DataFrame, tabela: str) -> pd.DataFrame:
    """Alinha e renomeia as colunas do chunk para a estrutura exata da tabela raw_*."""
    mapa_tabela = MAPEAMENTO_COLUNAS.get(tabela, {})
    colunas_norm = {normalizar_nome_coluna(col): col for col in chunk.columns}

    dados_alinhados = {}
    for col_destino, candidatos in mapa_tabela.items():
        col_origem = next(
            (colunas_norm[cand] for cand in candidatos if cand in colunas_norm),
            None,
        )
        if col_origem is not None:
            serie = chunk[col_origem]
            dados_alinhados[col_destino] = [
                None if pd.isna(val) or str(val) == "" else str(val)
                for val in serie
            ]
        else:
            logger.warning(
                "Coluna '%s' não encontrada no CSV para a tabela '%s'.",
                col_destino,
                tabela,
            )
            dados_alinhados[col_destino] = [None] * len(chunk)

    return pd.DataFrame(dados_alinhados, columns=list(mapa_tabela.keys()))


def carregar_csv(tabela: str, arquivo_csv: Path) -> bool:
    """Trunca a tabela Raw e carrega o CSV em blocos preservando os dados brutos."""
    conexao = conectar(NOME_BANCO)
    if conexao is None:
        print(f"❌ Não foi possível conectar ao banco {NOME_BANCO}")
        return False

    try:
        print(f"  → Limpando tabela {tabela}...")
        if not executar(conexao, f"TRUNCATE TABLE {tabela};", commit=True):
            return False

        print(f"  → Lendo {arquivo_csv}...")
        chunk_size = int(getattr(config, "CHUNK_SIZE", 50000))
        sep = getattr(config, "CSV_SEPARATOR", ";")
        encoding = getattr(config, "CSV_ENCODING", "latin-1")
        total_linhas = 0

        reader = pd.read_csv(
            arquivo_csv,
            sep=sep,
            encoding=encoding,
            dtype=str,
            keep_default_na=False,
            chunksize=chunk_size,
        )

        for chunk in reader:
            df_raw = alinhar_chunk_raw(chunk, tabela)
            if inserir_em_lote(conexao, tabela, df_raw):
                total_linhas += len(df_raw)
                print(f"    → {total_linhas} linhas inseridas...")
            else:
                return False

        print(f"✓ Tabela {tabela}: {total_linhas} linhas carregadas com sucesso\n")
        return True

    except Exception as exc:
        print(f"❌ Erro ao carregar {arquivo_csv}: {exc}")
        return False
    finally:
        conexao.close()


def main() -> None:
    print("=" * 60)
    print("FASE 1: EXTRAIR DADOS PARA A CAMADA RAW")
    print("=" * 60 + "\n")

    pasta_dados = verificar_ou_extrair_dados()
    if not pasta_dados:
        print("❌ Fase 1 falhou!")
        raise SystemExit(1)

    for csv_name, table_name in ARQUIVOS_PROJETO.items():
        csv_path = localizar_csv(pasta_dados, csv_name)
        print(f"Iniciando carga de {csv_name} para {table_name}...")

        if not csv_path or not csv_path.exists():
            print(f"❌ Arquivo não encontrado: {pasta_dados / csv_name}")
            raise SystemExit(1)

        if not carregar_csv(table_name, csv_path):
            print(f"❌ Falha ao carregar a tabela {table_name}")
            raise SystemExit(1)

    print("=" * 60)
    print("✅ Fase 1 (Ingestão Raw) concluída com sucesso!")
    print("=" * 60)


if __name__ == "__main__":
    main()